"""Percept-sequence-to-action lookup table (Bella)."""

from typing import Dict, Tuple

Percept = Tuple[Tuple[int, int], str]
PerceptSequence = Tuple[Percept, ...]

# Standardized action names: "UP", "DOWN", "LEFT", "RIGHT", "SUCK", "NOOP"
# Default table covers a 2x2 grid traversal starting from (0, 0).
LOOKUP_TABLE: Dict[PerceptSequence, str] = {
    # Step 1: At (0, 0)
    (((0, 0), "DIRTY"),): "SUCK",
    (((0, 0), "CLEAN"),): "RIGHT",

    # Step 2: After cleaning (0, 0)
    (((0, 0), "DIRTY"), ((0, 0), "CLEAN")): "RIGHT",

    # Step 2/3: Reached (0, 1)
    (((0, 0), "CLEAN"), ((0, 1), "DIRTY")): "SUCK",
    (((0, 0), "CLEAN"), ((0, 1), "CLEAN")): "DOWN",
    (((0, 0), "DIRTY"), ((0, 0), "CLEAN"), ((0, 1), "DIRTY")): "SUCK",
    (((0, 0), "DIRTY"), ((0, 0), "CLEAN"), ((0, 1), "CLEAN")): "DOWN",

    # Step 3/4: After cleaning (0, 1)
    (((0, 0), "CLEAN"), ((0, 1), "DIRTY"), ((0, 1), "CLEAN")): "DOWN",
    (((0, 0), "DIRTY"), ((0, 0), "CLEAN"), ((0, 1), "DIRTY"), ((0, 1), "CLEAN")): "DOWN",

    # Reached (1, 1)
    (((0, 0), "CLEAN"), ((0, 1), "CLEAN"), ((1, 1), "DIRTY")): "SUCK",
    (((0, 0), "CLEAN"), ((0, 1), "CLEAN"), ((1, 1), "CLEAN")): "LEFT",
    (((0, 0), "CLEAN"), ((0, 1), "DIRTY"), ((0, 1), "CLEAN"), ((1, 1), "DIRTY")): "SUCK",
    (((0, 0), "CLEAN"), ((0, 1), "DIRTY"), ((0, 1), "CLEAN"), ((1, 1), "CLEAN")): "LEFT",
    (((0, 0), "DIRTY"), ((0, 0), "CLEAN"), ((0, 1), "CLEAN"), ((1, 1), "DIRTY")): "SUCK",
    (((0, 0), "DIRTY"), ((0, 0), "CLEAN"), ((0, 1), "CLEAN"), ((1, 1), "CLEAN")): "LEFT",
    (((0, 0), "DIRTY"), ((0, 0), "CLEAN"), ((0, 1), "DIRTY"), ((0, 1), "CLEAN"), ((1, 1), "DIRTY")): "SUCK",
    (((0, 0), "DIRTY"), ((0, 0), "CLEAN"), ((0, 1), "DIRTY"), ((0, 1), "CLEAN"), ((1, 1), "CLEAN")): "LEFT",

    # After cleaning (1, 1)
    (((0, 0), "CLEAN"), ((0, 1), "CLEAN"), ((1, 1), "DIRTY"), ((1, 1), "CLEAN")): "LEFT",
    (((0, 0), "CLEAN"), ((0, 1), "DIRTY"), ((0, 1), "CLEAN"), ((1, 1), "DIRTY"), ((1, 1), "CLEAN")): "LEFT",
    (((0, 0), "DIRTY"), ((0, 0), "CLEAN"), ((0, 1), "CLEAN"), ((1, 1), "DIRTY"), ((1, 1), "CLEAN")): "LEFT",
    (((0, 0), "DIRTY"), ((0, 0), "CLEAN"), ((0, 1), "DIRTY"), ((0, 1), "CLEAN"), ((1, 1), "DIRTY"), ((1, 1), "CLEAN")): "LEFT",

    # Reached (1, 0) - final cell
    (((0, 0), "CLEAN"), ((0, 1), "CLEAN"), ((1, 1), "CLEAN"), ((1, 0), "DIRTY")): "SUCK",
    (((0, 0), "CLEAN"), ((0, 1), "CLEAN"), ((1, 1), "CLEAN"), ((1, 0), "CLEAN")): "NOOP",
    (((0, 0), "DIRTY"), ((0, 0), "CLEAN"), ((0, 1), "DIRTY"), ((0, 1), "CLEAN"), ((1, 1), "DIRTY"), ((1, 1), "CLEAN"), ((1, 0), "DIRTY")): "SUCK",
    (((0, 0), "DIRTY"), ((0, 0), "CLEAN"), ((0, 1), "DIRTY"), ((0, 1), "CLEAN"), ((1, 1), "DIRTY"), ((1, 1), "CLEAN"), ((1, 0), "CLEAN")): "NOOP",
}
