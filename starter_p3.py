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

ENV_ID = "MiniGrid-Dynamic-Obstacles-6x6-v0"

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
    """Create the dynamic-obstacle world with an image-only observation."""
    return ImgObsWrapper(gym.make(ENV_ID))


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
    return int(obs[AHEAD_ROW, AHEAD_COL, 0])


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
    if total <= 0:
        raise ValueError("total must be positive")
    return {name: counts[name] / total
            for name in ("success", "collision", "freeze")}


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
    return abs(pos[0] - goal[0]) + abs(pos[1] - goal[1])


# =====================================================================
#  BELOW HERE IS WRITTEN FOR YOU.
# =====================================================================

def evaluate(policy, episodes=200, seed=0, label="policy"):
    """Runs the policy many times and reports how it did. Uses YOUR tasks."""
    env = task1_make_env()
    counts = {"success": 0, "collision": 0, "freeze": 0}
    lengths = []
    for ep in range(episodes):
        obs, _ = env.reset(seed=seed + ep)
        done, steps, reward, terminated = False, 0, 0.0, False
        while not done:
            action = policy(obs, env)
            obs, reward, terminated, truncated, _ = env.step(action)
            steps += 1
            done = terminated or truncated
        counts[task4_outcome(reward, terminated)] += 1
        lengths.append(steps)

    r = task5_rates(counts, episodes)
    print(f"\n  {label}   over {episodes} episodes")
    print(f"    success   {r['success']:.3f}")
    print(f"    collision {r['collision']:.3f}")
    print(f"    freeze    {r['freeze']:.3f}   <- never arrived, never crashed")
    print(f"    average length {np.mean(lengths):.1f} steps")
    return r


def full_run(episodes=200):
    print("=" * 58)
    print("  PROJECT 3 STARTER, BASELINES")
    print("=" * 58)
    evaluate(lambda o, e: e.action_space.sample(), episodes, label="RANDOM policy")
    evaluate(task3_scripted, episodes, label="YOUR SCRIPTED policy")
    print("""
  Random should fail almost every time.
  Your scripted rule should succeed almost every time, and take
  roughly 30 steps.

  Surprised? The simple rule is already SAFE. So on day two your target
  for the learned policy is not safety, it is SPEED. Beat ~30 steps.
""")


def train(steps=250_000):
    """Day two. Trains a learner. Takes roughly ten minutes."""
    from stable_baselines3 import PPO
    from stable_baselines3.common.env_util import make_vec_env
    print(f"training for {steps:,} steps, this takes about ten minutes ...")
    vec = make_vec_env(ENV_ID, n_envs=4, seed=0, wrapper_class=ImgObsWrapper)
    model = PPO("CnnPolicy", vec, n_steps=256, batch_size=256, ent_coef=0.01,
                verbose=1, seed=0)
    model.learn(total_timesteps=steps)
    model.save("ppo_starter")
    print("saved as ppo_starter.zip")
    print("\nNow evaluate it. Watch the FREEZE rate very carefully.")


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
    ap.add_argument("--task", type=int)
    ap.add_argument("--episodes", type=int, default=200)
    a = ap.parse_args()
    if a.task:
        print("\n" + HELP.get(a.task, "no such task") + "\n")
    elif a.run:
        full_run(a.episodes)
    elif a.train:
        train()
    else:
        check()
