import unittest

import numpy as np
from stable_baselines3 import PPO

import robot_navigation as rn
from starter_p3 import (
    OBJ_BALL,
    OBJ_EMPTY,
    OBJ_GOAL,
    FORWARD,
    TURN_LEFT,
    task1_make_env,
    task2_cell_ahead,
    task3_scripted,
    task4_outcome,
    task5_rates,
    task6_distance,
)


class StarterTests(unittest.TestCase):
    def setUp(self):
        self.obs = np.zeros((7, 7, 3), dtype=np.uint8)

    def test_environment(self):
        env = task1_make_env()
        obs, _ = env.reset(seed=0)
        self.assertEqual(obs.shape, (7, 7, 3))
        env.close()

    def test_observation_and_controller(self):
        self.obs[3, 5, 0] = OBJ_GOAL
        self.assertEqual(task2_cell_ahead(self.obs), OBJ_GOAL)
        self.obs[3, 5, 0] = OBJ_EMPTY
        self.assertEqual(task3_scripted(self.obs, None), FORWARD)
        self.obs[3, 5, 0] = OBJ_BALL
        self.assertEqual(task3_scripted(self.obs, None), TURN_LEFT)

    def test_metrics_and_distance(self):
        self.assertEqual(task4_outcome(1.0, True), "success")
        self.assertEqual(task4_outcome(0.0, True), "collision")
        self.assertEqual(task4_outcome(0.0, False), "freeze")
        self.assertEqual(task5_rates({"success": 5, "collision": 3, "freeze": 2}, 10),
                         {"success": 0.5, "collision": 0.3, "freeze": 0.2})
        self.assertEqual(task6_distance((1, 1), (4, 5)), 7)


class FullProjectTests(unittest.TestCase):
    def test_direct_ppo_action_path(self):
        self.assertTrue(rn.direct_action_self_test())

    def test_a_star(self):
        path = rn.a_star((0, 0), (4, 4), {(2, 1), (2, 2), (2, 3)}, 5)
        self.assertEqual(path[0], (0, 0))
        self.assertEqual(path[-1], (4, 4))

    def test_compact_extractor(self):
        env = rn.make_env()
        extractor = rn.CompactGridExtractor(env.observation_space)
        sample = np.stack([env.observation_space.sample()])
        output = extractor(rn.th.as_tensor(sample))
        self.assertEqual(tuple(output.shape), (1, 64))
        env.close()

    def test_saved_ppo_uses_direct_actions_and_reaches_goal(self):
        model_path = rn.MODELS_DIR / "ppo_pure.zip"
        self.assertTrue(model_path.exists())
        model = PPO.load(model_path, device="cpu")
        result = rn.evaluate("PPO (direct actions)", episodes=10, seed_start=20_000, model=model)
        self.assertEqual(result.action_overrides, 0)
        self.assertGreaterEqual(result.success_rate, 0.9)


if __name__ == "__main__":
    unittest.main()
