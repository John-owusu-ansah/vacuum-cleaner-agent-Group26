"""Table-Driven Vacuum Cleaner Agent (Nathan)."""

from typing import Dict, List, Optional, Tuple
from src.lookup_table import LOOKUP_TABLE, Percept, PerceptSequence


class TableDrivenAgent:
    """Agent that selects actions solely from its percept history via a lookup table.

    Standardizes on 'NOOP' when a percept sequence is not found in the table.
    """

    def __init__(self, table: Optional[Dict[PerceptSequence, str]] = None) -> None:
        self.table: Dict[PerceptSequence, str] = table if table is not None else LOOKUP_TABLE
        self.percepts: List[Percept] = []

    def reset(self) -> None:
        """Clear stored percept history."""
        self.percepts.clear()

    def act(self, percept: Percept) -> str:
        """Append the latest percept and return the corresponding standardized action."""
        self.percepts.append(percept)
        sequence: PerceptSequence = tuple(self.percepts)
        return self.table.get(sequence, "NOOP")
