"""Shared data model for a Kakuro puzzle.

This is the contract every other module (layout, fill, solver, rendering,
CLI) depends on. Keeping ``Puzzle`` JSON-serializable means any future
consumer -- a native macOS/iOS UI, a debug dump -- can read a generated
puzzle without depending on how it was generated.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field


@dataclass
class Cell:
    """One cell in the grid.

    Black cells optionally hold an across clue (sum of the run starting
    immediately to their right) and/or a down clue (sum of the run
    starting immediately below them). White cells optionally hold their
    solved digit.
    """

    row: int
    col: int
    is_black: bool
    across_clue: int | None = None
    down_clue: int | None = None
    solution: int | None = None


@dataclass(frozen=True)
class Run:
    """A maximal sequence of white cells sharing one clue sum."""

    cells: tuple[tuple[int, int], ...]
    clue_sum: int

    @property
    def length(self) -> int:
        """Number of cells in the run."""
        return len(self.cells)


@dataclass
class Puzzle:
    """A fully generated Kakuro puzzle, reproducible from its seed."""

    width: int
    height: int
    difficulty: str
    seed: int
    max_run_length: int
    cells: list[Cell] = field(default_factory=list)

    def cell_at(self, row: int, col: int) -> Cell:
        """Return the cell at `(row, col)`. `cells` must be row-major."""
        return self.cells[row * self.width + col]

    def to_json(self) -> str:
        """Serialize to JSON -- the interchange format for other frontends."""
        return json.dumps(asdict(self), indent=2)

    @classmethod
    def from_json(cls, data: str) -> Puzzle:
        """Deserialize a `Puzzle` produced by `to_json`."""
        raw = json.loads(data)
        raw["cells"] = [Cell(**c) for c in raw["cells"]]
        return cls(**raw)


def runs_from_cells(cells: list[Cell], width: int, height: int) -> list[Run]:
    """Derive across and down runs from which cells are black.

    A run is a maximal horizontal or vertical sequence of white cells of
    length >= 2. Its `clue_sum` is the sum of filled `solution` values,
    or 0 if any cell in the run is still unsolved.
    """

    def cell_at(r: int, c: int) -> Cell:
        return cells[r * width + c]

    def run_from_coords(coords: tuple[tuple[int, int], ...]) -> Run:
        digits = [cell_at(r, c).solution for r, c in coords]
        clue_sum = (
            sum(d for d in digits if d is not None)
            if all(d is not None for d in digits)
            else 0
        )
        return Run(cells=coords, clue_sum=clue_sum)

    runs: list[Run] = []

    for row in range(height):
        run_start: int | None = None
        for col in range(width + 1):
            is_white = col < width and not cell_at(row, col).is_black
            if is_white and run_start is None:
                run_start = col
            elif not is_white and run_start is not None:
                if col - run_start >= 2:
                    coords = tuple((row, c) for c in range(run_start, col))
                    runs.append(run_from_coords(coords))
                run_start = None

    for col in range(width):
        run_start = None
        for row in range(height + 1):
            is_white = row < height and not cell_at(row, col).is_black
            if is_white and run_start is None:
                run_start = row
            elif not is_white and run_start is not None:
                if row - run_start >= 2:
                    coords = tuple((r, col) for r in range(run_start, row))
                    runs.append(run_from_coords(coords))
                run_start = None

    return runs
