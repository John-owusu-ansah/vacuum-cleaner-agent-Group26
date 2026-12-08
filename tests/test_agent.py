"""Unit tests for TableDrivenAgent and LOOKUP_TABLE (Nathan + Bella)."""

import unittest
from src.agent import TableDrivenAgent
from src.lookup_table import LOOKUP_TABLE
from src.vacuum_env import VALID_ACTIONS


class TestTableDrivenAgent(unittest.TestCase):
    def test_all_table_actions_are_standardized(self) -> None:
        for seq, action in LOOKUP_TABLE.items():
            self.assertIn(action, VALID_ACTIONS, f"Non-standard action {action} for {seq}")

    def test_unknown_percept_sequence_returns_noop(self) -> None:
        agent = TableDrivenAgent(table={})
        action = agent.act(((99, 99), "CLEAN"))
        self.assertEqual(action, "NOOP")

    def test_dirty_start_triggers_suck(self) -> None:
        agent = TableDrivenAgent()
        action = agent.act(((0, 0), "DIRTY"))
        self.assertEqual(action, "SUCK")


if __name__ == "__main__":
    unittest.main()
