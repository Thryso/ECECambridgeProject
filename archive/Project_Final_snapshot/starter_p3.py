"""
PROJECT 3 STARTER  -  Robot obstacle avoidance and path planning
=================================================================

THIS FILE IS FOR STUDENTS. It is your scaffolding.

Most of the code is written for you. There are SIX small gaps marked TODO.
Fill them in one at a time. After each one, run:

    python starter_p3.py --check

If you have never written Python before, read primer_0_python_and_terminal.md
first, then primer_1_machine_learning_in_practice.md.

Run order:
    python starter_p3.py --check      see what is done and what is left
    python starter_p3.py --task 4     hints and explanation for one task
    python starter_p3.py --run        measure random and scripted policies
    python starter_p3.py --train      train a learner (about 10 minutes)
"""

import argparse
import numpy as np
import gymnasium as gym
import minigrid                                    # noqa: F401  registers the worlds
from minigrid.wrappers import ImgObsWrapper
from stable_baselines3 import PPO

from model import EnhancedMinigridCNN128d, MinigridCustomCNN
from loss_ploter import LossPlotCallback

ENV_ID = "MiniGrid-Dynamic-Obstacles-6x6-v0"
# ENV_ID = "MiniGrid-FourRooms-v0"

# What the robot sees. Its 7x7 view uses these codes in channel 0:
OBJ_EMPTY, OBJ_WALL, OBJ_BALL, OBJ_GOAL = 1, 2, 6, 8
# The robot always sits at this spot in its own view, facing "up" the grid:
AHEAD_ROW, AHEAD_COL = 3, 5

# Its three possible actions:
TURN_LEFT, TURN_RIGHT, FORWARD = 0, 1, 2


# =====================================================================
#  TASK 1.  Build the world.
#  ------------------------------------------------------------------
#  gym.make(ENV_ID) creates the simulated room.
#
#  But by default it hands back its view as a DICTIONARY, which the
#  learning code cannot use. ImgObsWrapper unwraps it into a plain grid
#  of numbers. Wrapping is like putting a plug adapter on a device.
#
#  HINT:  ImgObsWrapper(gym.make(ENV_ID))
# =====================================================================
def task1_make_env():
    # TODO: create the environment and wrap it, then return it
    env = ImgObsWrapper(gym.make(ENV_ID))
    return env


# =====================================================================
#  TASK 2.  Read the cell directly in front of the robot.
#  ------------------------------------------------------------------
#  'obs' is a 7 x 7 x 3 grid of numbers. The three channels are
#  (what object it is, what colour, what state). We only care about the
#  first, channel 0.
#
#  The cell straight ahead of the robot is always at row AHEAD_ROW and
#  column AHEAD_COL, which are defined at the top of this file.
#
#  HINT:  obs[AHEAD_ROW, AHEAD_COL, 0]
# =====================================================================
def task2_cell_ahead(obs):
    # TODO: return the object code of the cell in front
    return obs[AHEAD_ROW, AHEAD_COL, 0]


# =====================================================================
#  TASK 3.  Write a simple controller.
#  ------------------------------------------------------------------
#  This is your first robot "brain". No learning, just a rule.
#
#  The rule: if the way ahead is clear, go forward. Otherwise turn.
#
#  "Clear" means the cell ahead is either EMPTY or is the GOAL. Anything
#  else, a wall or a moving ball, is not safe to drive into.
#
#  Return FORWARD if clear, otherwise TURN_LEFT.
#
#  HINT:  if ahead in (OBJ_EMPTY, OBJ_GOAL): return FORWARD
# =====================================================================
def task3_scripted(obs, env):
    ahead = task2_cell_ahead(obs)

    # TODO: return FORWARD when the way is clear, TURN_LEFT otherwise
    if ahead in (OBJ_EMPTY, OBJ_GOAL):
        return FORWARD
    return TURN_LEFT


# =====================================================================
#  TASK 4.  Classify how one attempt ended.
#  ------------------------------------------------------------------
#  Every episode ends one of three ways, and telling them apart is the
#  whole basis of your evaluation.
#
#     reward > 0                -> "success", it reached the goal
#     terminated (and no reward) -> "collision", it hit something
#     neither                    -> "freeze", it ran out of time
#
#  'freeze' is the sneaky one. The robot never crashed, but it never
#  arrived either. It just wandered or sat still until time ran out.
#
#  HINT:  three cases, in this order: success, collision, freeze
# =====================================================================
def task4_outcome(reward, terminated):
    # TODO: return the string "success", "collision" or "freeze"
    if reward > 0:
        return "success"
    if terminated:
        return "collision"
    return "freeze"


# =====================================================================
#  TASK 5.  Turn counts into rates.
#  ------------------------------------------------------------------
#  You have counted how many episodes ended each way. Convert those
#  counts into fractions between 0 and 1, so results from 50 episodes
#  and 500 episodes can be compared.
#
#  HINT:  count / total,  for each of the three
# =====================================================================
def task5_rates(counts, total):
    # TODO: return a dict with keys success, collision, freeze as fractions
    return {
        "success": counts["success"] / total,
        "collision": counts["collision"] / total,
        "freeze": counts["freeze"] / total
    }


# =====================================================================
#  TASK 6.  How far is the robot from the goal?
#  ------------------------------------------------------------------
#  You need this on day two, to reward the robot for getting CLOSER.
#
#  Both positions are (column, row) pairs. Manhattan distance is how many
#  steps you would take moving only along the grid, never diagonally:
#  the difference in columns plus the difference in rows.
#
#  Use abs() so the answer is never negative.
#
#  HINT:  abs(a[0]-b[0]) + abs(a[1]-b[1])
# =====================================================================
def task6_distance(pos, goal):
    # TODO: return the Manhattan distance between the two positions
    return abs(pos[0] - goal[0]) + abs(pos[1] - goal[1])

class RewardShapingWrapper(gym.RewardWrapper):
    def __init__(self, env):
        super().__init__(env)
        self.last_dist = None
        self.goal_pos = None

    def _find_goal_pos(self):
        """遍历 MiniGrid 的网格寻找目标点的 (x, y) 坐标"""
        unwrapped = self.env.unwrapped
        for x in range(unwrapped.width):
            for y in range(unwrapped.height):
                cell = unwrapped.grid.get(x, y)
                if cell is not None and cell.type == "goal":
                    return (x, y)
        return None

    def reset(self, **kwargs):
        obs, info = self.env.reset(**kwargs)
        unwrapped = self.env.unwrapped
        
        # 自动扫描并锁定当前 Episode 的目标位置
        self.goal_pos = self._find_goal_pos()
        agent_pos = unwrapped.agent_pos
        
        if self.goal_pos is not None and agent_pos is not None:
            self.last_dist = task6_distance(agent_pos, self.goal_pos)
        else:
            self.last_dist = None
            
        return obs, info

    def reward(self, reward):
        # 1. Step Penalty (时间惩罚)：让原地冻结和无效游荡变昂贵
        shaped_reward = reward - 0.01

        # 2. Distance Reward (基于曼哈顿距离的位移引导)
        unwrapped = self.env.unwrapped
        agent_pos = unwrapped.agent_pos

        if self.goal_pos is not None and agent_pos is not None and self.last_dist is not None:
            current_dist = task6_distance(agent_pos, self.goal_pos)
            dist_delta = self.last_dist - current_dist
            
            # 相比上一步更靠近终点 -> 奖励 +0.05；远离终点 -> 惩罚 -0.05
            shaped_reward += dist_delta * 0.05
            self.last_dist = current_dist

        return shaped_reward

# =====================================================================
#  BELOW HERE IS WRITTEN FOR YOU.
# =====================================================================

import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import numpy as np

import matplotlib.pyplot as plt

def visualize_ppo_episode(model_path="ppo_starter", seed=0):
    """
    加载 PPO 模型并运行单个 Episode，利用 matplotlib 实时绘制动态障碍物和智能体轨迹。
    """
    try:
        from stable_baselines3 import PPO
        model = PPO.load(model_path)
    except FileNotFoundError:
        print(f"\n[Warning] {model_path}.zip 未找到，请先执行 --train 训练模型。")
        return

    # 初始化环境
    env = task1_make_env()
    obs, _ = env.reset(seed=seed)
    unwrapped = env.unwrapped
    
    plt.ion()  # 开启 matplotlib 的交互模式以支持动画[cite: 6]
    fig, ax = plt.subplots(figsize=(6, 6))
    
    rx, ry = [], []
    done = False
    
    while not done:
        ax.clear()
        
        # 1. 记录并更新智能体路径
        agent_pos = unwrapped.agent_pos
        if agent_pos is not None:
            rx.append(agent_pos[0])
            ry.append(agent_pos[1])
        
        ox, oy = [], [] # 静态墙壁
        bx, by = [], [] # 动态障碍物 (Ball)
        goal_pos = None
        
        # 2. 遍历底层的 MiniGrid 网格对象，获取当前帧的所有元素坐标
        for x in range(unwrapped.width):
            for y in range(unwrapped.height):
                cell = unwrapped.grid.get(x, y)
                if cell is not None:
                    if cell.type == "wall":
                        ox.append(x)
                        oy.append(y)
                    elif cell.type == "ball":
                        bx.append(x)
                        by.append(y)
                    elif cell.type == "goal":
                        goal_pos = (x, y)
                        
        # 3. 绘制静态场景[cite: 6]
        ax.plot(ox, oy, "sk", markersize=15, label="Wall")
        if goal_pos:
            ax.plot(goal_pos[0], goal_pos[1], "xb", markersize=12, label="Goal")
            
        # 4. 绘制动态障碍物 (实时更新位置)
        if bx:
            ax.plot(bx, by, "or", markersize=12, label="Dynamic Obstacle")
            
        # 5. 绘制历史轨迹与智能体当前位置[cite: 6]
        if rx and ry:
            ax.plot(rx, ry, "-r", linewidth=2, label="Path")
            ax.plot(rx[0], ry[0], "og", markersize=8, label="Start")
            ax.plot(rx[-1], ry[-1], "^b", markersize=10, label="Agent")
            
        # 6. 配置画布与坐标系
        ax.set_aspect('equal')
        # MiniGrid 的坐标系原点在左上角 (y轴向下)，因此需要翻转 Y 轴匹配视觉习惯
        ax.invert_yaxis()
        ax.set_xlim(-1, unwrapped.width)
        ax.set_ylim(unwrapped.height, -1)
        ax.grid(True)
        ax.set_title(f"PPO Navigation (Seed {seed})")
        
        # 将图例放在图表外部避免遮挡视线
        ax.legend(loc='upper left', bbox_to_anchor=(1, 1), fontsize='small')
        fig.tight_layout()
        
        # 暂停 0.2 秒以形成视觉动画帧[cite: 6]
        plt.pause(0.2)
        
        # 7. 环境推演一步
        action, _ = model.predict(obs, deterministic=True)
        obs, reward, terminated, truncated, _ = env.step(action)
        done = terminated or truncated

    plt.ioff() # 结束时关闭交互模式
    plt.show() # 阻塞程序，保持最终帧供分析

def save_ppo_to_gif(model_path="ppo_starter", seed=0, output_file="ppo_navigation.gif"):
    """
    运行 PPO 模型并保存导航过程为 GIF 动画
    """
    from stable_baselines3 import PPO
    
    # 1. 加载模型与环境
    model = PPO.load(model_path)
    env = task1_make_env()
    obs, _ = env.reset(seed=seed)
    unwrapped = env.unwrapped
    
    # 2. 预先记录所有帧的数据
    frames_data = []
    done = False
    
    while not done:
        # 记录当前帧所需的关键数据
        frame = {
            "agent_pos": unwrapped.agent_pos,
            "walls": [],
            "balls": [],
            "goal": None
        }
        
        # 遍历获取当前 Grid 状态
        for x in range(unwrapped.width):
            for y in range(unwrapped.height):
                cell = unwrapped.grid.get(x, y)
                if cell:
                    if cell.type == "wall":
                        frame["walls"].append((x, y))
                    elif cell.type == "ball":
                        frame["balls"].append((x, y))
                    elif cell.type == "goal":
                        frame["goal"] = (x, y)
        
        frames_data.append(frame)
        
        action, _ = model.predict(obs, deterministic=True)
        obs, reward, terminated, truncated, _ = env.step(action)
        done = terminated or truncated
        
        # 限制帧数，防止路径过长导致文件过大
        if len(frames_data) > 300: break

    # 3. 定义绘图更新函数
    fig, ax = plt.subplots(figsize=(6, 6))
    
    def update(i):
        ax.clear()
        data = frames_data[i]
        
        # 绘制墙壁
        if data["walls"]:
            wx, wy = zip(*data["walls"])
            ax.scatter(wx, wy, c='black', marker='s', s=100)
            
        # 绘制障碍物 (Ball)
        if data["balls"]:
            bx, by = zip(*data["balls"])
            ax.scatter(bx, by, c='red', marker='o', s=100)
            
        # 绘制目标
        if data["goal"]:
            ax.scatter(data["goal"][0], data["goal"][1], c='blue', marker='x', s=150)
            
        # 绘制智能体位置
        if data["agent_pos"]:
            ax.scatter(data["agent_pos"][0], data["agent_pos"][1], c='green', marker='^', s=150, label="Agent")
        
        # 配置轴
        ax.set_xlim(-0.5, unwrapped.width - 0.5)
        ax.set_ylim(unwrapped.height - 0.5, -0.5) # 翻转Y轴
        ax.grid(True)
        ax.set_title(f"Step: {i}")

    # 4. 生成动画
    print(f"正在生成 GIF，共 {len(frames_data)} 帧...")
    ani = FuncAnimation(fig, update, frames=len(frames_data), interval=200)
    
    # 5. 保存
    ani.save(output_file, writer='pillow', fps=5)
    plt.close()
    print(f"成功！动画已保存至: {output_file}")

def evaluate(policy, episodes=200, seed=0, label="policy"):
    """Runs the policy many times and reports how it did. Uses YOUR tasks."""
    env = task1_make_env()
    counts = {"success": 0, "collision": 0, "freeze": 0}
    lengths = []
    rewards = []
    for ep in range(episodes):
        obs, _ = env.reset(seed=seed + ep)
        done, steps, reward, terminated = False, 0, 0.0, False
        ep_reward = 0.0
        while not done:
            action = policy(obs, env)
            obs, reward, terminated, truncated, _ = env.step(action)
            steps += 1
            ep_reward += reward
            done = terminated or truncated
        counts[task4_outcome(reward, terminated)] += 1
        lengths.append(steps)
        rewards.append(ep_reward)

    r = task5_rates(counts, episodes)
    print(f"\n  {label}   over {episodes} episodes")
    print(f"    success   {r['success']:.3f}")
    print(f"    collision {r['collision']:.3f}")
    print(f"    freeze    {r['freeze']:.3f}   <- never arrived, never crashed")
    print(f"    average length {np.mean(lengths):.1f} steps")
    print(f"    average reward {np.mean(rewards):.3f} steps")
    return r

def evaluate_ppo(model_path="ppo_starter", episodes=200, seed=0):
    """加载保存的 PPO 模型并进行评估"""
    # 1. 加载训练好的模型
    model = PPO.load(model_path)
    
    # 2. 包装为 evaluate 函数所需的 policy 签名: policy(obs, env)
    def ppo_policy(obs, env):
        # deterministic=True 表示使用确定性策略（不叠加随机探索）
        action, _ = model.predict(obs, deterministic=True)
        return action

    # 3. 调用内置评估工具
    return evaluate(ppo_policy, episodes, seed=seed, label="PPO TRAINED policy")

def full_run(episodes=200):
    print("=" * 58)
    print("  PROJECT 3 STARTER, BASELINES")
    print("=" * 58)
    evaluate(lambda o, e: e.action_space.sample(), episodes, seed=1_000_000, label="RANDOM policy")
    evaluate(task3_scripted, episodes, seed=1_000_000, label="YOUR SCRIPTED policy")
    try:
        evaluate_ppo("ppo_starter", episodes, seed=1_000_000)
    except FileNotFoundError:
        print("\n[Warning] ppo_starter.zip not found. Run with --train first!")
    print("""
  Random should fail almost every time.
  Your scripted rule should succeed almost every time, and take
  roughly 30 steps.

  Surprised? The simple rule is already SAFE. So on day two your target
  for the learned policy is not safety, it is SPEED. Beat ~30 steps.
""")
    
    print("\n>>> Launching UI Visualization for PPO Model...")
    visualize_ppo_episode(model_path="ppo_starter", seed=1_000_000)
    save_ppo_to_gif(model_path="ppo_starter", seed=1_000_000, output_file="ppo_run.gif")


def train(a, steps=1_000_000):
    """Day two. Trains a learner. Takes roughly ten minutes."""
    from stable_baselines3.common.env_util import make_vec_env
    print(f"training for {steps:,} steps, this takes about ten minutes ...")
    
    # 定义包含 ImgObsWrapper 和自定义 RewardShapingWrapper 的包装链
    if a.shaped_reward:
        print("Using shaped reward")
        def make_env():
            env = gym.make(ENV_ID)
            env = ImgObsWrapper(env)
            env = RewardShapingWrapper(env)
            return env
        
        vec = make_vec_env(make_env, n_envs=8, seed=0)
    else:
        vec = make_vec_env(ENV_ID, n_envs=8, seed=0, wrapper_class=ImgObsWrapper)
    
    if a.enhanced_cnn:
        print("Using enhanced cnn 128d")
        policy_kwargs = dict(
                    features_extractor_class=EnhancedMinigridCNN128d,
                    features_extractor_kwargs=dict(features_dim=128),
                    
                    net_arch=dict(pi=[128, 128, 64], vf=[128, 128, 64])
                )
    else:
        policy_kwargs = dict(
            features_extractor_class=MinigridCustomCNN,
            features_extractor_kwargs=dict(features_dim=64),
        )
    
    model = PPO("CnnPolicy",
                vec,
                policy_kwargs=policy_kwargs,
                n_steps=256,
                batch_size=256,
                ent_coef=0.01,
                learning_rate=3e-4,
                verbose=1,
                seed=0)
    loss_callback = LossPlotCallback(save_path="figures/loss_curve.png")
    model.learn(total_timesteps=steps, callback=loss_callback)
    
    model.save("ppo_starter")
    print("saved as ppo_starter.zip")
    print("\nNow evaluate it. Watch the FREEZE rate very carefully.")

def continue_train(model_path="ppo_starter", additional_steps=500_000):
    """加载已保存的模型，并在此基础上继续训练"""
    from stable_baselines3 import PPO
    from stable_baselines3.common.env_util import make_vec_env
    
    print(f"正在加载 {model_path}.zip，准备继续训练 {additional_steps:,} 步...")

    # 1. 重新构建一模一样的训练环境（包含同样的 Wrapper）
    if a.shaped_reward:
        print("Using shaped reward")
        def make_env():
            env = gym.make(ENV_ID)
            env = ImgObsWrapper(env)
            env = RewardShapingWrapper(env)
            return env
        
        vec = make_vec_env(make_env, n_envs=8, seed=0)
    else:
        vec = make_vec_env(ENV_ID, n_envs=8, seed=0, wrapper_class=ImgObsWrapper)
    
    # 2. 加载已有模型，并强制绑定当前的向量化环境 (env=vec)
    model = PPO.load(model_path, env=vec)
    
    # 重新实例化我们在上一节写的 Loss 画图回调函数（换个保存文件名）
    loss_callback = LossPlotCallback(save_path="figures/loss_curve_continued.png")
    
    # 3. 继续训练！
    # 【关键参数】：reset_num_timesteps=False
    # 它能保证全局步数（Timesteps）继续累加，而不是从 0 开始。
    # 这对于学习率衰减（LR Schedule）的连续性至关重要。
    model.learn(
        total_timesteps=additional_steps, 
        callback=loss_callback, 
        reset_num_timesteps=False
    )
    
    # 4. 保存为新文件，或者直接覆盖原文件
    new_model_path = f"{model_path}_continued"
    model.save(new_model_path)
    print(f"\n[成功] 续训完成，模型已保存为 {new_model_path}.zip")

def check():
    R = []

    try:
        env = task1_make_env()
        obs, _ = env.reset(seed=0)
        ok = hasattr(obs, "shape") and obs.shape == (7, 7, 3)
        R.append(("1  build the environment", ok,
                  "" if ok else "reset() should give a 7x7x3 array, did you wrap it?"))
    except Exception as e:
        env = None
        R.append(("1  build the environment", False, f"{type(e).__name__}: {e}"))

    try:
        fake = np.zeros((7, 7, 3), dtype=np.uint8)
        fake[AHEAD_ROW, AHEAD_COL, 0] = OBJ_GOAL
        ok = task2_cell_ahead(fake) == OBJ_GOAL
        R.append(("2  read the cell ahead", ok,
                  "" if ok else "should return the object code from channel 0"))
    except Exception as e:
        R.append(("2  read the cell ahead", False, f"{type(e).__name__}: {e}"))

    try:
        clear = np.zeros((7, 7, 3), dtype=np.uint8)
        clear[AHEAD_ROW, AHEAD_COL, 0] = OBJ_EMPTY
        blocked = clear.copy()
        blocked[AHEAD_ROW, AHEAD_COL, 0] = OBJ_BALL
        ok = (task3_scripted(clear, None) == FORWARD
              and task3_scripted(blocked, None) != FORWARD)
        R.append(("3  the scripted controller", ok,
                  "" if ok else "must go FORWARD when clear, and NOT forward when blocked"))
    except Exception as e:
        R.append(("3  the scripted controller", False, f"{type(e).__name__}: {e}"))

    try:
        ok = (task4_outcome(0.9, True) == "success"
              and task4_outcome(0.0, True) == "collision"
              and task4_outcome(0.0, False) == "freeze")
        R.append(("4  classify the outcome", ok,
                  "" if ok else "check all three cases, in the order success, collision, freeze"))
    except Exception as e:
        R.append(("4  classify the outcome", False, f"{type(e).__name__}: {e}"))

    try:
        r = task5_rates({"success": 5, "collision": 3, "freeze": 2}, 10)
        ok = abs(r["success"] - 0.5) < 1e-9 and abs(r["collision"] - 0.3) < 1e-9 \
             and abs(r["freeze"] - 0.2) < 1e-9
        R.append(("5  convert counts to rates", ok,
                  "" if ok else f"5,3,2 out of 10 gave {r}, expected 0.5, 0.3, 0.2"))
    except Exception as e:
        R.append(("5  convert counts to rates", False, f"{type(e).__name__}: {e}"))

    try:
        v = task6_distance((1, 1), (4, 5))
        ok = abs(v - 7) < 1e-9
        R.append(("6  distance to the goal", ok,
                  "" if ok else f"from (1,1) to (4,5) gave {v}, expected 7"))
    except Exception as e:
        R.append(("6  distance to the goal", False, f"{type(e).__name__}: {e}"))

    print()
    print("=" * 62)
    print("  PROJECT 3 STARTER  -  progress check")
    print("=" * 62)
    passed = 0
    for name, ok, msg in R:
        print(f"  [{'PASS' if ok else 'TODO'}]  task {name}")
        passed += int(ok)
        if msg:
            print(f"          -> {msg}")
    print()
    print(f"  {passed} of {len(R)} tasks complete   [{'#' * passed}{'.' * (len(R) - passed)}]")
    if passed == len(R):
        print("\n  All tasks pass. Now run:  python starter_p3.py --run")
    else:
        nxt = next(i + 1 for i, r in enumerate(R) if not r[1])
        print(f"\n  Next: task {nxt}.  For help run:  python starter_p3.py --task {nxt}")
    print()


HELP = {
    1: """TASK 1, building the world.

Two things happen on one line.

  gym.make(ENV_ID)      creates the simulated room
  ImgObsWrapper(...)    wraps it so the view is a plain grid of numbers

Without the wrapper, the environment hands back a Python dictionary
containing the view plus extra items. The learning code later on cannot
read that, so we unwrap it now.

Wrappers are common in this field. Think of a plug adapter: the device
underneath is unchanged, you have just changed what it connects to.

Write:   env = ImgObsWrapper(gym.make(ENV_ID))""",

    2: """TASK 2, looking ahead.

The robot's view is a 7 x 7 grid, and each cell holds THREE numbers:
   channel 0 = what kind of object is there
   channel 1 = what colour it is
   channel 2 = what state it is in (open door, closed door, and so on)

We only care about channel 0, what kind of thing it is.

To pick one value out of a 3D array you give all three positions:
   obs[row, column, channel]

The robot always sits in the same place in its OWN view, so the cell in
front is always at AHEAD_ROW, AHEAD_COL.

Write:   return obs[AHEAD_ROW, AHEAD_COL, 0]""",

    3: """TASK 3, your first robot brain.

The rule in words: if nothing is in the way, drive forward. Otherwise
turn and look somewhere else.

'ahead' is the object code you got from task 2. Safe values are
OBJ_EMPTY (nothing there) and OBJ_GOAL (the thing we want to reach).
Anything else, a wall or a moving ball, must not be driven into.

The Python 'in' keyword checks membership in a group:

   if ahead in (OBJ_EMPTY, OBJ_GOAL):
       return FORWARD
   return TURN_LEFT

That is your whole controller. It is only three lines and, as you will
see, it is surprisingly good.""",

    4: """TASK 4, how did it end.

Three possible endings, and you must tell them apart:

   reached the goal   the reward is positive
   crashed            terminated is True but there was no reward
   ran out of time    neither of the above

Order matters. Check for success FIRST, because a successful episode is
also 'terminated'.

   if reward > 0:
       return "success"
   if terminated:
       return "collision"
   return "freeze"

FREEZE is the one people forget, and it is the most important. A robot
that never crashes and never arrives is useless, and in a real warehouse
it is the failure that makes staff ask for it to be switched off.""",

    5: """TASK 5, counts into rates.

If 5 out of 10 episodes succeeded, the success RATE is 5/10 = 0.5.

Rates let you compare a 50 episode test against a 500 episode test.
Raw counts do not.

'counts' is a dictionary, so counts["success"] gets that number.

   return {
       "success":   counts["success"]   / total,
       "collision": counts["collision"] / total,
       "freeze":    counts["freeze"]    / total,
   }""",

    6: """TASK 6, distance.

Manhattan distance is named after walking in a city with a grid of
streets: you cannot cut diagonally through buildings, so the distance is
how far across plus how far up.

From (1,1) to (4,5):
   across:  4 - 1 = 3
   up:      5 - 1 = 4
   total:   3 + 4 = 7

abs() removes any minus sign, because going three streets left is the
same distance as three streets right.

Write:   return abs(pos[0]-goal[0]) + abs(pos[1]-goal[1])

You will need this on day two, when you reward the robot for getting
closer to its goal.""",
}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--train", action="store_true")
    ap.add_argument("--shaped_reward", action="store_true")
    ap.add_argument("--enhanced_cnn", action="store_true")
    ap.add_argument("--load", action="store_true")
    ap.add_argument("--task", type=int)
    ap.add_argument("--episodes", type=int, default=200)
    
    a = ap.parse_args()
    if a.task:
        print("\n" + HELP.get(a.task, "no such task") + "\n")
    elif a.run:
        full_run(a.episodes)
    elif a.load:
        continue_train(model_path="ppo_starter", additional_steps=50_000)
    elif a.train:
        train(a)
    else:
        check()
