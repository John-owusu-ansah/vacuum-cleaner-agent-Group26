"""Unit tests for VacuumEnv (Elnathan + John)."""

import unittest
from src.vacuum_env import VacuumEnv


class TestVacuumEnv(unittest.TestCase):
    def test_suck_cleans_dirty_cell(self) -> None:
        env = VacuumEnv(rows=2, cols=2, initial_dirt={(0, 0): True}, start_pos=(0, 0))
        percept, reward, done = env.step("SUCK")
        self.assertEqual(percept, ((0, 0), "CLEAN"))
        self.assertEqual(reward, 10)
        self.assertTrue(done)

    def test_noop_does_not_crash_or_move(self) -> None:
        env = VacuumEnv(rows=2, cols=2, initial_dirt={(0, 0): False}, start_pos=(0, 0))
        percept, reward, done = env.step("NOOP")
        self.assertEqual(percept, ((0, 0), "CLEAN"))
        self.assertEqual(reward, 0)
        self.assertTrue(done)

    def test_boundary_wall_keeps_position(self) -> None:
        env = VacuumEnv(rows=2, cols=2, initial_dirt={(0, 0): False}, start_pos=(0, 0))
        percept, _, _ = env.step("UP")
        self.assertEqual(percept[0], (0, 0))
        percept, _, _ = env.step("LEFT")
        self.assertEqual(percept[0], (0, 0))

    def test_invalid_action_raises(self) -> None:
        env = VacuumEnv()
        with self.assertRaises(ValueError):
            env.step("NO_OP")


if __name__ == "__main__":
    unittest.main()
