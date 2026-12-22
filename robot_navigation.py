"""Complete, reproducible pure-PPO robot-navigation project pipeline.

PPO selects every action that reaches MiniGrid: there is no scripted controller,
action mask, or safety shield in the training or evaluation path. Dense reward is
used only during learning; every reported score uses untouched MiniGrid rewards
on held-out seeds.
"""

from __future__ import annotations

import argparse
import heapq
import json
import math
import platform
import statistics
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Iterable, Sequence

import gymnasium as gym
import matplotlib.pyplot as plt
import minigrid  # noqa: F401 - registers MiniGrid environments
import numpy as np
import torch as th
from gymnasium import spaces
from minigrid.wrappers import ImgObsWrapper
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.torch_layers import BaseFeaturesExtractor
from stable_baselines3.common.vec_env import DummyVecEnv, VecMonitor

ENV_ID = "MiniGrid-Dynamic-Obstacles-6x6-v0"
ROOT = Path(__file__).resolve().parent
RESULTS_DIR = ROOT / "results"
FIGURES_DIR = ROOT / "figures"
MODELS_DIR = ROOT / "models"

LEFT, RIGHT, FORWARD = 0, 1, 2

# Training-only efficiency reward. These terms score outcomes and generic
# control effort; none inspect an obstacle to prescribe a replacement action.
PROGRESS_SCALE = 0.25
STEP_COST = -0.005
SUCCESS_BONUS = 2.0
FAILURE_PENALTY = -2.0


def ensure_output_dirs() -> None:
    for directory in (RESULTS_DIR, FIGURES_DIR, MODELS_DIR):
        directory.mkdir(exist_ok=True)


def make_env(render_mode: str | None = None) -> gym.Env:
    """Return the raw-reward evaluation environment with image observations."""
    return ImgObsWrapper(gym.make(ENV_ID, render_mode=render_mode))


class CompactGridExtractor(BaseFeaturesExtractor):
    """Small CNN that is valid for MiniGrid's tiny 7 x 7 observation."""

    def __init__(self, observation_space: spaces.Box, features_dim: int = 64):
        super().__init__(observation_space, features_dim)
        shape = observation_space.shape
        if len(shape) != 3:
            raise ValueError(f"expected a 3-D image observation, received {shape}")
        channels = shape[0] if shape[0] <= 4 else shape[-1]
        self.channels_last = shape[-1] == channels
        self.cnn = th.nn.Sequential(
            th.nn.Conv2d(channels, 16, kernel_size=3, padding=1),
            th.nn.ReLU(),
            th.nn.Conv2d(16, 32, kernel_size=3, padding=1),
            th.nn.ReLU(),
            th.nn.Flatten(),
        )
        sample = th.as_tensor(observation_space.sample()[None]).float()
        if self.channels_last:
            sample = sample.permute(0, 3, 1, 2)
        with th.no_grad():
            flat = self.cnn(sample / 10.0).shape[1]
        self.projection = th.nn.Sequential(th.nn.Linear(flat, features_dim), th.nn.ReLU())

    def forward(self, observations: th.Tensor) -> th.Tensor:
        x = observations.float()
        if self.channels_last:
            x = x.permute(0, 3, 1, 2)
        return self.projection(self.cnn(x / 10.0))


class GoalProgressReward(gym.Wrapper):
    """State/outcome reward shaping for pure PPO training only.

    The wrapper never changes the action. It rewards goal completion and
    progress, and penalises time, collisions, and timeouts. In particular, it
    contains no obstacle-triggered rule that tells PPO which action to choose.
    """

    def reset(self, **kwargs):
        obs, info = self.env.reset(**kwargs)
        return obs, info

    def step(self, action: int):
        base = self.env.unwrapped
        before = tuple(base.agent_pos)
        goal = find_goal(base)
        before_distance = manhattan(before, goal)
        obs, raw_reward, terminated, truncated, info = self.env.step(action)
        after_distance = manhattan(tuple(base.agent_pos), goal)
        progress = before_distance - after_distance

        progress_term = PROGRESS_SCALE * progress
        time_term = STEP_COST
        success_term = SUCCESS_BONUS if terminated and raw_reward > 0 else 0.0
        failure_term = 0.0
        if terminated and raw_reward <= 0:
            failure_term += FAILURE_PENALTY
        if truncated:
            failure_term += FAILURE_PENALTY
        shaped = (
            float(raw_reward)
            + progress_term
            + time_term
            + success_term
            + failure_term
        )
        info = dict(info)
        info.update(
            raw_reward=float(raw_reward),
            reward_terms={
                "progress": float(progress_term),
                "time": time_term,
                "success": success_term,
                "failure": failure_term,
            },
            proposed_action=int(action),
            executed_action=int(action),
        )
        return obs, shaped, terminated, truncated, info


def find_goal(base_env: gym.Env) -> GridPoint:
    """Locate the goal without relying on an environment-specific attribute."""
    for x in range(base_env.width):
        for y in range(base_env.height):
            cell = base_env.grid.get(x, y)
            if cell is not None and cell.type == "goal":
                return x, y
    raise RuntimeError("the environment grid contains no goal")


def training_env(seed: int) -> Callable[[], gym.Env]:
    def factory() -> gym.Env:
        env: gym.Env = GoalProgressReward(make_env())
        env.reset(seed=seed)
        return env

    return factory


POLICY_KWARGS = {
    # MiniGrid images are symbolic categorical codes, not 0-255 photographs.
    "normalize_images": False,
    "features_extractor_class": CompactGridExtractor,
    "features_extractor_kwargs": {"features_dim": 96},
    "net_arch": {"pi": [128, 64], "vf": [128, 64]},
}


class TrainingHistoryCallback(BaseCallback):
    """Capture rollout quality and PPO losses after each optimisation cycle."""

    TRAIN_KEYS = (
        "approx_kl",
        "clip_fraction",
        "entropy_loss",
        "explained_variance",
        "learning_rate",
        "loss",
        "policy_gradient_loss",
        "value_loss",
    )

    def __init__(self) -> None:
        super().__init__(verbose=0)
        self.records: list[dict] = []
        self.episode_rewards: list[float] = []
        self.episode_lengths: list[int] = []

    def _on_step(self) -> bool:
        for info in self.locals.get("infos", []):
            episode = info.get("episode")
            if episode is not None:
                self.episode_rewards.append(float(episode["r"]))
                self.episode_lengths.append(int(episode["l"]))
        return True

    def _capture(self) -> None:
        logger_values = self.model.logger.name_to_value
        has_train_values = any(f"train/{key}" in logger_values for key in self.TRAIN_KEYS)
        if not self.episode_rewards and not has_train_values:
            return
        record: dict[str, float | int | None] = {
            "timesteps": int(self.num_timesteps),
            "episodes": len(self.episode_rewards),
            "episode_reward_mean": (
                statistics.fmean(self.episode_rewards) if self.episode_rewards else None
            ),
            "episode_length_mean": (
                statistics.fmean(self.episode_lengths) if self.episode_lengths else None
            ),
        }
        for key in self.TRAIN_KEYS:
            value = logger_values.get(f"train/{key}")
            record[key] = float(value) if value is not None else None
        self.records.append(record)
        self.episode_rewards.clear()
        self.episode_lengths.clear()

    def _on_rollout_start(self) -> None:
        self._capture()

    def _on_training_end(self) -> None:
        self._capture()


def summarise_training_history(records: Sequence[dict]) -> dict:
    def present(key: str) -> list[float]:
        return [float(row[key]) for row in records if row.get(key) is not None]

    lengths = present("episode_length_mean")
    rewards = present("episode_reward_mean")
    value_losses = present("value_loss")
    policy_losses = present("policy_gradient_loss")
    entropy_losses = present("entropy_loss")
    return {
        "records": len(records),
        "first_episode_length_mean": lengths[0] if lengths else None,
        "final_episode_length_mean": lengths[-1] if lengths else None,
        "best_episode_length_mean": min(lengths) if lengths else None,
        "first_episode_reward_mean": rewards[0] if rewards else None,
        "final_episode_reward_mean": rewards[-1] if rewards else None,
        "peak_value_loss": max(value_losses) if value_losses else None,
        "final_value_loss": value_losses[-1] if value_losses else None,
        "final_policy_gradient_loss": policy_losses[-1] if policy_losses else None,
        "final_entropy_loss": entropy_losses[-1] if entropy_losses else None,
    }


def plot_training_history(records: Sequence[dict]) -> None:
    if not records:
        return
    steps = np.array([row["timesteps"] for row in records], dtype=float)

    def values(key: str) -> np.ndarray:
        return np.array([np.nan if row.get(key) is None else row[key] for row in records], dtype=float)

    fig, axes = plt.subplots(2, 2, figsize=(10, 7), constrained_layout=True)
    axes[0, 0].plot(steps, values("episode_length_mean"), color="#2563eb")
    axes[0, 0].axhline(10, color="#dc2626", linestyle="--", linewidth=1, label="10-step target")
    axes[0, 0].set(title="Training episode length", ylabel="Mean actions")
    axes[0, 0].legend()
    axes[0, 1].plot(steps, values("episode_reward_mean"), color="#16a34a")
    axes[0, 1].set(title="Shaped training return", ylabel="Mean return")
    axes[1, 0].plot(steps, values("policy_gradient_loss"), label="Policy gradient")
    axes[1, 0].plot(steps, values("entropy_loss"), label="Entropy")
    axes[1, 0].set(title="Policy optimisation losses", xlabel="Environment steps")
    axes[1, 0].legend()
    axes[1, 1].plot(steps, values("value_loss"), color="#7c3aed", label="Value loss")
    axes[1, 1].plot(steps, values("loss"), color="#f59e0b", alpha=0.8, label="Total loss")
    axes[1, 1].set(title="Critic and total loss", xlabel="Environment steps")
    axes[1, 1].legend()
    for ax in axes.flat:
        ax.grid(alpha=0.2)
    fig.suptitle("PPO optimisation and learning dynamics")
    fig.savefig(FIGURES_DIR / "training_dynamics.png", dpi=180)
    plt.close(fig)


def train_model(
    name: str,
    steps: int,
    seed: int = 0,
    resume_from: str | None = None,
) -> Path:
    ensure_output_dirs()
    th.set_num_threads(1)
    vec = VecMonitor(DummyVecEnv([training_env(seed + i) for i in range(8)]))
    if resume_from:
        model = PPO.load(MODELS_DIR / f"{resume_from}.zip", env=vec, device="auto")
        model.verbose = 0
        model.learning_rate = 1.5e-4
        model.lr_schedule = lambda _: 1.5e-4
        model.ent_coef = 0.005
    else:
        model = PPO(
            "CnnPolicy",
            vec,
            policy_kwargs=POLICY_KWARGS,
            learning_rate=3.0e-4,
            n_steps=256,
            batch_size=256,
            n_epochs=10,
            gamma=0.99,
            gae_lambda=0.95,
            ent_coef=0.01,
            verbose=0,
            seed=seed,
            device="auto",
        )
    history = TrainingHistoryCallback()
    started = time.perf_counter()
    model.learn(
        total_timesteps=steps,
        callback=history,
        progress_bar=False,
        reset_num_timesteps=resume_from is None,
    )
    path = MODELS_DIR / name
    model.save(path)
    vec.close()
    metadata = {
        "model": name,
        "algorithm": "PPO",
        "training_reward": "goal/progress/time/collision/timeout shaping",
        "reward_parameters": {
            "progress_scale": PROGRESS_SCALE,
            "step_cost": STEP_COST,
            "success_bonus": SUCCESS_BONUS,
            "failure_penalty": FAILURE_PENALTY,
        },
        "action_execution": "direct PPO action; no script, mask, or shield",
        "requested_additional_steps": steps,
        "total_timesteps": int(model.num_timesteps),
        "resume_from": resume_from,
        "seed": seed,
        "elapsed_seconds": time.perf_counter() - started,
        "evaluation_reward": "raw environment reward",
    }
    (RESULTS_DIR / f"{name}_training.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )
    history_payload = {
        "model": name,
        "resume_from": resume_from,
        "summary": summarise_training_history(history.records),
        "records": history.records,
    }
    (RESULTS_DIR / f"{name}_training_history.json").write_text(
        json.dumps(history_payload, indent=2), encoding="utf-8"
    )
    plot_training_history(history.records)
    return path.with_suffix(".zip")


@dataclass
class Evaluation:
    policy: str
    episodes: int
    seed_start: int
    successes: int
    collisions: int
    freezes: int
    success_rate: float
    collision_rate: float
    freeze_rate: float
    mean_steps: float
    mean_success_steps: float | None
    mean_raw_return: float
    action_overrides: int
    total_actions: int
    latency_mean_ms: float
    latency_p95_ms: float


def classify_outcome(reward: float, terminated: bool) -> str:
    if reward > 0:
        return "success"
    if terminated:
        return "collision"
    return "freeze"


def evaluate(
    policy_name: str,
    episodes: int = 200,
    seed_start: int = 10_000,
    model: PPO | None = None,
    random_policy: bool = False,
) -> Evaluation:
    """Evaluate direct actions on raw rewards and unseen deterministic seeds."""
    env = make_env()
    counts = {"success": 0, "collision": 0, "freeze": 0}
    lengths: list[int] = []
    success_lengths: list[int] = []
    returns: list[float] = []
    latencies: list[float] = []
    action_overrides = 0
    for episode in range(episodes):
        obs, _ = env.reset(seed=seed_start + episode)
        env.action_space.seed(seed_start + episode)
        done, steps, final_reward = False, 0, 0.0
        terminated = False
        total_return = 0.0
        while not done:
            tick = time.perf_counter_ns()
            if model is not None:
                action = int(model.predict(obs, deterministic=True)[0])
            elif random_policy:
                action = int(env.action_space.sample())
            else:
                raise ValueError("an evaluation policy must be selected")
            latencies.append((time.perf_counter_ns() - tick) / 1_000_000)
            proposed_action = action
            executed_action = action  # Deliberately no replacement function.
            action_overrides += int(executed_action != proposed_action)
            obs, final_reward, terminated, truncated, _ = env.step(executed_action)
            total_return += float(final_reward)
            steps += 1
            done = terminated or truncated
        outcome = classify_outcome(float(final_reward), terminated)
        counts[outcome] += 1
        lengths.append(steps)
        returns.append(total_return)
        if outcome == "success":
            success_lengths.append(steps)
    env.close()
    return Evaluation(
        policy=policy_name,
        episodes=episodes,
        seed_start=seed_start,
        successes=counts["success"],
        collisions=counts["collision"],
        freezes=counts["freeze"],
        success_rate=counts["success"] / episodes,
        collision_rate=counts["collision"] / episodes,
        freeze_rate=counts["freeze"] / episodes,
        mean_steps=statistics.fmean(lengths),
        mean_success_steps=statistics.fmean(success_lengths) if success_lengths else None,
        mean_raw_return=statistics.fmean(returns),
        action_overrides=action_overrides,
        total_actions=sum(lengths),
        latency_mean_ms=statistics.fmean(latencies),
        latency_p95_ms=float(np.percentile(latencies, 95)),
    )


def diagnose_saved_model(
    model_name: str = "ppo_pure",
    episodes: int = 200,
    seed_start: int = 10_000,
    save: bool = True,
) -> dict:
    """Explain route inefficiency without changing any selected action."""
    th.set_num_threads(1)
    model = PPO.load(MODELS_DIR / f"{model_name}.zip", device="cpu")
    env = make_env()
    records: list[dict] = []
    total_actions = {"left": 0, "right": 0, "forward": 0}
    for episode in range(episodes):
        seed = seed_start + episode
        obs, _ = env.reset(seed=seed)
        goal = find_goal(env.unwrapped)
        path = [tuple(map(int, env.unwrapped.agent_pos))]
        actions = {"left": 0, "right": 0, "forward": 0}
        closer_moves = farther_moves = stationary_actions = 0
        terminated = truncated = False
        final_reward = 0.0
        while not (terminated or truncated):
            before = tuple(map(int, env.unwrapped.agent_pos))
            before_distance = manhattan(before, goal)
            action = int(model.predict(obs, deterministic=True)[0])
            action_name = ("left", "right", "forward")[action]
            actions[action_name] += 1
            total_actions[action_name] += 1
            obs, final_reward, terminated, truncated, _ = env.step(action)
            after = tuple(map(int, env.unwrapped.agent_pos))
            after_distance = manhattan(after, goal)
            path.append(after)
            if after == before:
                stationary_actions += 1
            elif after_distance < before_distance:
                closer_moves += 1
            elif after_distance > before_distance:
                farther_moves += 1
        records.append(
            {
                "seed": seed,
                "outcome": classify_outcome(float(final_reward), terminated),
                "steps": sum(actions.values()),
                "left": actions["left"],
                "right": actions["right"],
                "forward": actions["forward"],
                "stationary_actions": stationary_actions,
                "closer_moves": closer_moves,
                "farther_moves": farther_moves,
                "unique_positions": len(set(path)),
                "path": path,
            }
        )
    env.close()
    steps = [row["steps"] for row in records]
    turns = [row["left"] + row["right"] for row in records]
    stationary = [row["stationary_actions"] for row in records]
    summary = {
        "model": model_name,
        "episodes": episodes,
        "seed_start": seed_start,
        "mean_steps": statistics.fmean(steps),
        "median_steps": float(np.median(steps)),
        "p90_steps": float(np.percentile(steps, 90)),
        "max_steps": max(steps),
        "episodes_at_or_below_10_steps": sum(step <= 10 for step in steps),
        "rate_at_or_below_10_steps": sum(step <= 10 for step in steps) / episodes,
        "mean_turns": statistics.fmean(turns),
        "mean_stationary_actions": statistics.fmean(stationary),
        "mean_farther_moves": statistics.fmean(row["farther_moves"] for row in records),
        "action_counts": total_actions,
        "longest_episodes": sorted(records, key=lambda row: row["steps"], reverse=True)[:10],
    }
    payload = {"summary": summary, "episodes": records}
    if save:
        (RESULTS_DIR / f"{model_name}_diagnostics.json").write_text(
            json.dumps(payload, indent=2), encoding="utf-8"
        )
    return payload


GridPoint = tuple[int, int]


def manhattan(a: GridPoint, b: GridPoint) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def neighbours(point: GridPoint) -> Iterable[GridPoint]:
    x, y = point
    yield x + 1, y
    yield x - 1, y
    yield x, y + 1
    yield x, y - 1


def a_star(start: GridPoint, goal: GridPoint, blocked: set[GridPoint], size: int) -> list[GridPoint]:
    queue: list[tuple[int, int, GridPoint]] = [(manhattan(start, goal), 0, start)]
    came_from: dict[GridPoint, GridPoint] = {}
    cost = {start: 0}
    while queue:
        _, current_cost, current = heapq.heappop(queue)
        if current == goal:
            path = [current]
            while current in came_from:
                current = came_from[current]
                path.append(current)
            return path[::-1]
        if current_cost != cost[current]:
            continue
        for nxt in neighbours(current):
            if not (0 <= nxt[0] < size and 0 <= nxt[1] < size) or nxt in blocked:
                continue
            tentative = current_cost + 1
            if tentative < cost.get(nxt, math.inf):
                cost[nxt] = tentative
                came_from[nxt] = current
                heapq.heappush(queue, (tentative + manhattan(nxt, goal), tentative, nxt))
    return []


def dynamic_window_grid(
    start: GridPoint, goal: GridPoint, blocked: set[GridPoint], size: int, max_steps: int = 100
) -> list[GridPoint]:
    """Discrete DWA analogue: score safe one-step velocity candidates."""
    path, current, visited = [start], start, {start: 1}
    for _ in range(max_steps):
        if current == goal:
            return path
        candidates = []
        for nxt in neighbours(current):
            if not (0 <= nxt[0] < size and 0 <= nxt[1] < size) or nxt in blocked:
                continue
            clearance = min((manhattan(nxt, obstacle) for obstacle in blocked), default=size)
            score = 2.0 * manhattan(nxt, goal) - 0.25 * clearance + 10.0 * visited.get(nxt, 0)
            candidates.append((score, nxt))
        if not candidates:
            break
        current = min(candidates)[1]
        visited[current] = visited.get(current, 0) + 1
        path.append(current)
    return path


def potential_field(
    start: GridPoint, goal: GridPoint, blocked: set[GridPoint], size: int, max_steps: int = 100
) -> list[GridPoint]:
    """Greedy attractive/repulsive planner, included to demonstrate local minima."""
    path, current = [start], start
    for _ in range(max_steps):
        if current == goal:
            return path
        candidates = []
        for nxt in neighbours(current):
            if not (0 <= nxt[0] < size and 0 <= nxt[1] < size) or nxt in blocked:
                continue
            attractive = manhattan(nxt, goal)
            repulsive = sum(4.0 / max(manhattan(nxt, obstacle), 0.5) ** 2 for obstacle in blocked)
            candidates.append((attractive + repulsive, nxt))
        if not candidates:
            break
        next_point = min(candidates)[1]
        if len(path) >= 2 and next_point == path[-2]:
            break
        current = next_point
        path.append(current)
    return path


def run_planners() -> dict:
    ensure_output_dirs()
    size, start, goal = 12, (6, 1), (6, 10)
    # U-shaped obstacle: attractive and repulsive forces balance at its mouth.
    blocked = {(x, 7) for x in range(3, 10)} | {(3, y) for y in range(4, 8)} | {(9, y) for y in range(4, 8)}
    planners = {
        "A*": a_star(start, goal, blocked, size),
        "DWA": dynamic_window_grid(start, goal, blocked, size),
        "Potential field": potential_field(start, goal, blocked, size),
    }
    result = {
        name: {"reached_goal": path[-1] == goal, "steps": len(path) - 1, "path": path}
        for name, path in planners.items()
    }
    plot_planners(size, start, goal, blocked, planners)
    (RESULTS_DIR / "planner_results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def plot_planners(size, start, goal, blocked, planners) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(12, 4), constrained_layout=True)
    for ax, (name, path) in zip(axes, planners.items()):
        if blocked:
            bx, by = zip(*blocked)
            ax.scatter(bx, by, marker="s", s=150, color="#374151", label="Obstacle")
        px, py = zip(*path)
        ax.plot(px, py, "o-", color="#2563eb", linewidth=2, markersize=3)
        ax.scatter(*start, color="#16a34a", s=70, label="Start", zorder=3)
        ax.scatter(*goal, color="#dc2626", marker="*", s=120, label="Goal", zorder=3)
        ax.set(title=name, xlim=(-0.5, size - 0.5), ylim=(-0.5, size - 0.5), aspect="equal")
        ax.grid(alpha=0.25)
    axes[0].legend(fontsize=8, loc="upper left")
    fig.suptitle("Classical planning on the same warehouse layout")
    fig.savefig(FIGURES_DIR / "planner_comparison.png", dpi=180)
    plt.close(fig)


def plot_policy_comparison(evaluations: Sequence[Evaluation]) -> None:
    labels = [e.policy for e in evaluations]
    x = np.arange(len(labels))
    fig, ax = plt.subplots(figsize=(10, 5), constrained_layout=True)
    bottom = np.zeros(len(labels))
    for key, color, label in (
        ("success_rate", "#16a34a", "Success"),
        ("collision_rate", "#dc2626", "Collision"),
        ("freeze_rate", "#f59e0b", "Freeze"),
    ):
        values = np.array([getattr(e, key) for e in evaluations])
        ax.bar(x, values, bottom=bottom, color=color, label=label)
        bottom += values
    ax.set(ylabel="Rate", ylim=(0, 1), title="Held-out evaluation on raw environment reward")
    ax.set_xticks(x, labels, rotation=15, ha="right")
    ax.legend(ncols=3, loc="upper center")
    ax.grid(axis="y", alpha=0.2)
    fig.savefig(FIGURES_DIR / "policy_outcomes.png", dpi=180)
    plt.close(fig)


def evaluate_all(episodes: int = 200, seed_start: int = 10_000) -> list[Evaluation]:
    ensure_output_dirs()
    # Tiny single-observation inference is far faster without BLAS thread
    # oversubscription; this does not change model outputs.
    th.set_num_threads(1)
    evaluations = [evaluate("Random", episodes, seed_start, random_policy=True)]
    path = MODELS_DIR / "ppo_pure.zip"
    if path.exists():
        model = PPO.load(path, device="cpu")
        evaluations.append(evaluate("PPO (direct actions)", episodes, seed_start, model=model))
    payload = [asdict(item) for item in evaluations]
    (RESULTS_DIR / "policy_evaluation.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    plot_policy_comparison(evaluations)
    return evaluations


def stress_evaluate(episodes: int = 1_000, seed_start: int = 30_000) -> Evaluation:
    """Run and persist a larger supplementary test on disjoint seeds."""
    ensure_output_dirs()
    th.set_num_threads(1)
    model = PPO.load(MODELS_DIR / "ppo_pure.zip", device="cpu")
    result = evaluate("PPO stress (direct actions)", episodes, seed_start, model=model)
    (RESULTS_DIR / "ppo_stress_evaluation.json").write_text(
        json.dumps(asdict(result), indent=2), encoding="utf-8"
    )
    return result


def scenario_tests(evaluations: Sequence[Evaluation]) -> list[dict]:
    """Five numerical pre-deployment acceptance tests."""
    candidate = next(e for e in evaluations if e.policy == "PPO (direct actions)")
    tests = [
        {"scenario": "Collision-free operation", "criterion": "0 collisions in 200 held-out episodes", "passed": candidate.collisions == 0 and candidate.episodes >= 200},
        {"scenario": "No aisle blocking", "criterion": "freeze rate <= 1% over 200 held-out episodes", "passed": candidate.freeze_rate <= 0.01 and candidate.episodes >= 200},
        {"scenario": "Route completion", "criterion": "success rate >= 95% over 200 held-out episodes", "passed": candidate.success_rate >= 0.95 and candidate.episodes >= 200},
        {"scenario": "Control-loop budget", "criterion": "p95 decision latency < 20 ms", "passed": candidate.latency_p95_ms < 20.0},
        {"scenario": "Pure-PPO action path", "criterion": "0 action overrides during held-out evaluation", "passed": candidate.action_overrides == 0 and candidate.total_actions > 0},
    ]
    ensure_output_dirs()
    (RESULTS_DIR / "scenario_tests.json").write_text(json.dumps(tests, indent=2), encoding="utf-8")
    return tests


def direct_action_self_test() -> bool:
    """Confirm that the training wrapper executes a PPO action unchanged."""
    env = GoalProgressReward(make_env())
    env.reset(seed=0)
    before = int(env.unwrapped.agent_dir)
    _, _, _, _, info = env.step(RIGHT)
    after = int(env.unwrapped.agent_dir)
    env.close()
    return info["proposed_action"] == info["executed_action"] == RIGHT and after == (before + 1) % 4


def project_check() -> None:
    env = make_env()
    obs, _ = env.reset(seed=0)
    assert obs.shape == (7, 7, 3)
    assert direct_action_self_test()
    assert manhattan((1, 1), (4, 5)) == 7
    planners = run_planners()
    assert planners["A*"]["reached_goal"]
    env.close()
    print("PASS: environment, direct PPO action path, distance, and planners")


def system_metadata() -> dict:
    import gymnasium
    import stable_baselines3

    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "numpy": np.__version__,
        "torch": th.__version__,
        "gymnasium": gymnasium.__version__,
        "stable_baselines3": stable_baselines3.__version__,
        "environment": ENV_ID,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check")
    baseline = sub.add_parser("baseline")
    baseline.add_argument("--episodes", type=int, default=200)
    sub.add_parser("planners")
    train = sub.add_parser("train")
    train.add_argument("--steps", type=int, default=400_000)
    train.add_argument("--seed", type=int, default=0)
    train.add_argument("--name", default="ppo_pure")
    train.add_argument("--resume-from")
    evaluation = sub.add_parser("evaluate")
    evaluation.add_argument("--episodes", type=int, default=200)
    evaluation.add_argument("--seed-start", type=int, default=10_000)
    stress = sub.add_parser("stress")
    stress.add_argument("--episodes", type=int, default=1_000)
    stress.add_argument("--seed-start", type=int, default=30_000)
    diagnose = sub.add_parser("diagnose")
    diagnose.add_argument("--model-name", default="ppo_pure")
    diagnose.add_argument("--episodes", type=int, default=200)
    diagnose.add_argument("--seed-start", type=int, default=10_000)
    all_cmd = sub.add_parser("all")
    all_cmd.add_argument("--steps", type=int, default=400_000)
    all_cmd.add_argument("--episodes", type=int, default=200)
    all_cmd.add_argument("--stress-episodes", type=int, default=1_000)
    args = parser.parse_args()

    ensure_output_dirs()
    (RESULTS_DIR / "system.json").write_text(json.dumps(system_metadata(), indent=2), encoding="utf-8")
    if args.command == "check":
        project_check()
    elif args.command == "baseline":
        data = evaluate_all(args.episodes)
        print(json.dumps([asdict(x) for x in data[:2]], indent=2))
    elif args.command == "planners":
        print(json.dumps(run_planners(), indent=2))
    elif args.command == "train":
        train_model(args.name, args.steps, args.seed, args.resume_from)
    elif args.command == "evaluate":
        data = evaluate_all(args.episodes, args.seed_start)
        print(json.dumps([asdict(x) for x in data], indent=2))
        print(json.dumps(scenario_tests(data), indent=2))
    elif args.command == "stress":
        print(json.dumps(asdict(stress_evaluate(args.episodes, args.seed_start)), indent=2))
    elif args.command == "diagnose":
        payload = diagnose_saved_model(
            args.model_name, args.episodes, args.seed_start, save=True
        )
        print(json.dumps(payload["summary"], indent=2))
    elif args.command == "all":
        project_check()
        train_model("ppo_pure", args.steps)
        data = evaluate_all(args.episodes)
        scenario_tests(data)
        stress_evaluate(args.stress_episodes)
        print("Complete. Results are in results/ and figures/.")


if __name__ == "__main__":
    main()
