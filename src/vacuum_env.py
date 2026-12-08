"""Grid-based Vacuum Cleaner Environment (Elnathan + John)."""

from __future__ import annotations
from typing import Dict, List, Tuple, Optional
import random


VALID_ACTIONS = ("UP", "DOWN", "LEFT", "RIGHT", "SUCK", "NOOP")


class VacuumEnv:
    """2D grid environment for a table-driven vacuum cleaner agent.

    Standardized Perceptions:
        A tuple of (position, cell_status):
            position: Tuple[int, int] -> (row, col)
            cell_status: str -> "DIRTY" or "CLEAN"

    Standardized Actions:
        "UP", "DOWN", "LEFT", "RIGHT", "SUCK", "NOOP"
    """

    def __init__(
        self,
        rows: int = 2,
        cols: int = 2,
        initial_dirt: Optional[Dict[Tuple[int, int], bool]] = None,
        start_pos: Tuple[int, int] = (0, 0),
        seed: Optional[int] = None,
    ) -> None:
        self.rows = rows
        self.cols = cols
        self.rng = random.Random(seed)
        self.start_pos = start_pos
        self.agent_pos: Tuple[int, int] = start_pos
        self.steps: int = 0
        self.score: int = 0

        if initial_dirt is not None:
            self.grid: Dict[Tuple[int, int], bool] = {
                (r, c): bool(initial_dirt.get((r, c), False))
                for r in range(rows)
                for c in range(cols)
            }
        else:
            self.grid = {
                (r, c): self.rng.choice([True, False])
                for r in range(rows)
                for c in range(cols)
            }

    def get_percept(self) -> Tuple[Tuple[int, int], str]:
        """Return the current standardized percept ((row, col), 'DIRTY'|'CLEAN')."""
        status = "DIRTY" if self.grid[self.agent_pos] else "CLEAN"
        return (self.agent_pos, status)

    def is_all_clean(self) -> bool:
        """Check whether every tile on the grid is clean."""
        return not any(self.grid.values())

    def step(self, action: str) -> Tuple[Tuple[Tuple[int, int], str], int, bool]:
        """Execute one standardized action and return (percept, reward, done)."""
        if action not in VALID_ACTIONS:
            raise ValueError(f"Invalid action '{action}'. Expected one of {VALID_ACTIONS}.")

        self.steps += 1
        reward = 0
        r, c = self.agent_pos

        if action == "SUCK":
            if self.grid[self.agent_pos]:
                self.grid[self.agent_pos] = False
                reward = 10
            else:
                reward = -1
        elif action == "UP":
            if r > 0:
                self.agent_pos = (r - 1, c)
            reward = -1
        elif action == "DOWN":
            if r < self.rows - 1:
                self.agent_pos = (r + 1, c)
            reward = -1
        elif action == "LEFT":
            if c > 0:
                self.agent_pos = (r, c - 1)
            reward = -1
        elif action == "RIGHT":
            if c < self.cols - 1:
                self.agent_pos = (r, c + 1)
            reward = -1
        elif action == "NOOP":
            reward = 0

        self.score += reward
        done = self.is_all_clean()
        return self.get_percept(), reward, done

    def render(self) -> str:
        """Return an ASCII representation of the current grid."""
        lines: List[str] = []
        for r in range(self.rows):
            row_cells: List[str] = []
            for c in range(self.cols):
                is_agent = (r, c) == self.agent_pos
                is_dirty = self.grid[(r, c)]
                if is_agent and is_dirty:
                    row_cells.append("[A*]")
                elif is_agent:
                    row_cells.append("[A ]")
                elif is_dirty:
                    row_cells.append("[ *]")
                else:
                    row_cells.append("[  ]")
            lines.append(" ".join(row_cells))
        return "\n".join(lines)
