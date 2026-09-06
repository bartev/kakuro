"""CSP uniqueness-verification solver over a filled Kakuro layout.

Treats a solved grid's clue sums as fixed constraints and re-derives how
many digit assignments satisfy them, stopping early once `limit` distinct
solutions are found. Used by `generator.py` to reject ambiguous puzzles,
and (via `find_ambiguity`) to locate exactly which cells cause an
ambiguity so it can be repaired locally.
"""

from __future__ import annotations

from kakuro.combos import get_combos
from kakuro.models import Cell, Run, runs_from_cells

Coord = tuple[int, int]
Assignment = dict[Coord, int]


def count_solutions(
    cells: list[Cell],
    width: int,
    height: int,
    limit: int = 2,
    max_nodes: int | None = None,
) -> int:
    """Count full digit assignments consistent with the grid's clue sums.

    `cells` must already have `.solution` set on every white cell -- that
    fill is used once, up front, to derive each run's `clue_sum` via
    `runs_from_cells`. The search itself never reads `.solution` again and
    never mutates `cells`; every cell's digit is treated as unknown and
    re-derived from run combos (`kakuro.combos.get_combos`).

    Cells that belong to no run (length < 2 in both directions) are
    unconstrained and are not part of the search.

    `max_nodes` bounds the search for grids where proving uniqueness (or
    ambiguity) requires exploring a large backtracking tree -- without it,
    a pathological grid can make this call block indefinitely. When the
    budget is exhausted before the search concludes, the result is
    inconclusive and `limit` is returned (the same sentinel used for "at
    least `limit` solutions"), so callers that only check `== 1` correctly
    treat it as "not confirmed unique".

    Returns:
        The true solution count if it is below `limit`, otherwise `limit`.
    """
    prepared = _prepare_search(cells, width, height)
    if prepared is None:
        return 0
    run_combos, runs_by_cell = prepared

    search = _CountingSearch(runs_by_cell, run_combos, limit, max_nodes)
    try:
        return search.run()
    except _SearchBudgetExceeded:
        return limit


def find_ambiguity(
    cells: list[Cell],
    width: int,
    height: int,
    max_nodes: int | None = None,
) -> tuple[Assignment, Assignment] | None:
    """Return two distinct solutions to `cells`'s clues, if they exist.

    Used by `generator.py` to locally repair an ambiguous fill: knowing
    exactly which cells differ between two valid solutions pinpoints the
    swap causing the ambiguity, so only the run(s) touching those cells
    need to be re-rolled, instead of the whole grid re-filled.

    Returns:
        A pair of distinct solutions if the clues admit more than one.
        `None` if they're uniquely solvable, unsatisfiable, or `max_nodes`
        is exhausted before a second solution is found (ambiguity
        unconfirmed, not ruled out).
    """
    prepared = _prepare_search(cells, width, height)
    if prepared is None:
        return None
    run_combos, runs_by_cell = prepared

    search = _CountingSearch(runs_by_cell, run_combos, limit=2, max_nodes=max_nodes)
    try:
        search.run()
    except _SearchBudgetExceeded:
        return None
    if len(search.solutions) < 2:
        return None
    return search.solutions[0], search.solutions[1]


def _prepare_search(
    cells: list[Cell], width: int, height: int
) -> tuple[dict[Run, list[frozenset[int]]], dict[Coord, list[Run]]] | None:
    """Build each run's candidate combos and a coord -> runs index.

    Shared setup for `count_solutions` and `find_ambiguity`, which
    otherwise both need it before constructing a `_CountingSearch`.

    Returns:
        `None` if some run's clue sum admits no valid combo at all --
        the puzzle is unsatisfiable, independent of any search.
    """
    runs = runs_from_cells(cells, width, height)
    run_combos: dict[Run, list[frozenset[int]]] = {}
    for run in runs:
        combos = [
            frozenset(combo) for combo in get_combos(run.clue_sum, run.length).combos
        ]
        if not combos:
            return None
        run_combos[run] = combos

    runs_by_cell: dict[Coord, list[Run]] = {}
    for run in runs:
        for coord in run.cells:
            runs_by_cell.setdefault(coord, []).append(run)

    return run_combos, runs_by_cell


class _SearchBudgetExceeded(Exception):
    """Raised internally when `_CountingSearch` exceeds its node budget."""


class _CountingSearch:
    """Backtracking search over cell digits, pruned by run-combo membership."""

    def __init__(
        self,
        runs_by_cell: dict[Coord, list[Run]],
        run_combos: dict[Run, list[frozenset[int]]],
        limit: int,
        max_nodes: int | None = None,
    ) -> None:
        self._runs_by_cell = runs_by_cell
        self._run_combos = run_combos
        self._limit = limit
        self._max_nodes = max_nodes
        self._assignment: Assignment = {}
        self._count = 0
        self._nodes = 0
        self.solutions: list[Assignment] = []

    def run(self) -> int:
        """Execute the search and return the (possibly capped) count.

        Raises:
            _SearchBudgetExceeded: if `max_nodes` is set and exceeded.
        """
        self._backtrack()
        return self._count

    def _backtrack(self) -> bool:
        """Return whether the search should stop (limit reached)."""
        self._nodes += 1
        if self._max_nodes is not None and self._nodes > self._max_nodes:
            raise _SearchBudgetExceeded
        unassigned = [c for c in self._runs_by_cell if c not in self._assignment]
        if not unassigned:
            self._count += 1
            self.solutions.append(dict(self._assignment))
            return self._count >= self._limit

        domains = {c: self._cell_domain(c) for c in unassigned}
        coord = min(unassigned, key=lambda c: len(domains[c]))
        if not domains[coord]:
            return False

        for digit in domains[coord]:
            self._assignment[coord] = digit
            if self._backtrack():
                return True
            del self._assignment[coord]

        return False

    def _cell_domain(self, coord: Coord) -> set[int]:
        """Digits still viable for `coord` given the current assignment."""
        remaining_per_run = []
        for run in self._runs_by_cell[coord]:
            assigned = frozenset(
                self._assignment[c] for c in run.cells if c in self._assignment
            )
            compatible = [combo for combo in self._run_combos[run] if assigned <= combo]
            if not compatible:
                return set()
            remaining: set[int] = set()
            for combo in compatible:
                remaining |= combo - assigned
            remaining_per_run.append(remaining)

        domain = remaining_per_run[0]
        for other in remaining_per_run[1:]:
            domain &= other
        return domain
