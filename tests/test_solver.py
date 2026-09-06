"""Tests for `kakuro.solver`."""

from __future__ import annotations

from kakuro.models import Cell
from kakuro.solver import count_solutions, find_ambiguity


def _cross_layout(across_sum: int, down_sum: int) -> list[Cell]:
    """A 3x3 grid with one across run and one down run sharing (1, 1).

    Row 0 / col 0 are black per the layout convention. `(1, 1)-(1, 2)` is
    the across run, `(1, 1)-(2, 1)` is the down run; `.solution` is set so
    `runs_from_cells` derives the requested clue sums.
    """
    shared = 1
    cells = [Cell(row=r, col=c, is_black=True) for r in range(3) for c in range(3)]
    cells[1 * 3 + 1] = Cell(row=1, col=1, is_black=False, solution=shared)
    cells[1 * 3 + 2] = Cell(row=1, col=2, is_black=False, solution=across_sum - shared)
    cells[2 * 3 + 1] = Cell(row=2, col=1, is_black=False, solution=down_sum - shared)
    return cells


def test_count_solutions_finds_unique_solution() -> None:
    cells = _cross_layout(across_sum=3, down_sum=4)

    assert count_solutions(cells, width=3, height=3) == 1


def test_count_solutions_detects_ambiguity() -> None:
    cells = _cross_layout(across_sum=10, down_sum=10)

    assert count_solutions(cells, width=3, height=3) >= 2


def test_count_solutions_returns_zero_for_unsatisfiable_clue() -> None:
    cells = [Cell(row=r, col=c, is_black=True) for r in range(3) for c in range(3)]
    cells[1 * 3 + 1] = Cell(row=1, col=1, is_black=False, solution=1)
    cells[1 * 3 + 2] = Cell(row=1, col=2, is_black=False, solution=1)

    assert count_solutions(cells, width=3, height=3) == 0


def test_count_solutions_stops_at_limit() -> None:
    cells = _cross_layout(across_sum=10, down_sum=10)

    assert count_solutions(cells, width=3, height=3, limit=1) == 1


def test_find_ambiguity_returns_none_for_unique_solution() -> None:
    cells = _cross_layout(across_sum=3, down_sum=4)

    assert find_ambiguity(cells, width=3, height=3) is None


def test_find_ambiguity_returns_two_distinct_solutions() -> None:
    cells = _cross_layout(across_sum=10, down_sum=10)

    pair = find_ambiguity(cells, width=3, height=3)

    assert pair is not None
    solution_a, solution_b = pair
    assert solution_a != solution_b
    assert set(solution_a) == set(solution_b) == {(1, 1), (1, 2), (2, 1)}


def test_find_ambiguity_returns_none_for_unsatisfiable_clue() -> None:
    cells = [Cell(row=r, col=c, is_black=True) for r in range(3) for c in range(3)]
    cells[1 * 3 + 1] = Cell(row=1, col=1, is_black=False, solution=1)
    cells[1 * 3 + 2] = Cell(row=1, col=2, is_black=False, solution=1)

    assert find_ambiguity(cells, width=3, height=3) is None


def test_find_ambiguity_returns_none_when_node_budget_exhausted() -> None:
    cells = _cross_layout(across_sum=10, down_sum=10)

    assert find_ambiguity(cells, width=3, height=3, max_nodes=0) is None
