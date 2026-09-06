"""Tests for `kakuro.fill`."""

from __future__ import annotations

import math
import random

import pytest

from kakuro.combos import get_combos
from kakuro.fill import _ambiguity_key, fill_digits
from kakuro.layout import carve_layout
from kakuro.models import Cell, runs_from_cells


def _no_duplicate_digit_within_any_run(
    cells: list[Cell], width: int, height: int
) -> bool:
    for run in runs_from_cells(cells, width, height):
        digits = [cells[r * width + c].solution for r, c in run.cells]
        if len(set(digits)) != len(digits):
            return False
    return True


def _all_white_cells_filled(cells: list[Cell]) -> bool:
    return all(cell.solution is not None for cell in cells if not cell.is_black)


@pytest.mark.parametrize("seed", [0, 1, 7, 42])
def test_fill_digits_no_duplicates_across_seeds(seed: int) -> None:
    rng = random.Random(seed)
    cells = carve_layout(width=6, height=6, rng=rng, density=0.25, max_run_length=6)

    fill_digits(cells, width=6, height=6, rng=random.Random(seed))

    assert _all_white_cells_filled(cells)
    assert _no_duplicate_digit_within_any_run(cells, 6, 6)


@pytest.mark.parametrize("seed", [0, 1, 7, 42])
@pytest.mark.parametrize("prefer_low_ambiguity", [True, False])
def test_fill_digits_no_duplicates_with_ambiguity_bias(
    seed: int, prefer_low_ambiguity: bool
) -> None:
    rng = random.Random(seed)
    cells = carve_layout(width=6, height=6, rng=rng, density=0.25, max_run_length=6)

    fill_digits(
        cells,
        width=6,
        height=6,
        rng=random.Random(seed),
        prefer_low_ambiguity=prefer_low_ambiguity,
    )

    assert _all_white_cells_filled(cells)
    assert _no_duplicate_digit_within_any_run(cells, 6, 6)


@pytest.mark.parametrize(("width", "height"), [(5, 5), (8, 4), (4, 8)])
def test_fill_digits_no_duplicates_across_layouts(width: int, height: int) -> None:
    rng = random.Random(123)
    cells = carve_layout(
        width=width, height=height, rng=rng, density=0.3, max_run_length=5
    )

    fill_digits(cells, width=width, height=height, rng=random.Random(123))

    assert _all_white_cells_filled(cells)
    assert _no_duplicate_digit_within_any_run(cells, width, height)


def test_fill_digits_all_black_grid_is_a_noop() -> None:
    width, height = 3, 3
    cells = [
        Cell(row=r, col=c, is_black=True) for r in range(height) for c in range(width)
    ]

    fill_digits(cells, width=width, height=height, rng=random.Random(0))

    assert cells == [
        Cell(row=r, col=c, is_black=True) for r in range(height) for c in range(width)
    ]


def test_fill_digits_is_reproducible_for_same_seed() -> None:
    width, height = 6, 6
    layout_rng = random.Random(99)
    cells_a = carve_layout(
        width=width, height=height, rng=layout_rng, density=0.25, max_run_length=6
    )
    cells_b = [Cell(row=c.row, col=c.col, is_black=c.is_black) for c in cells_a]

    fill_digits(cells_a, width=width, height=height, rng=random.Random(5))
    fill_digits(cells_b, width=width, height=height, rng=random.Random(5))

    assert [c.solution for c in cells_a] == [c.solution for c in cells_b]


@pytest.mark.parametrize("prefer_low_ambiguity", [True, False])
def test_fill_digits_is_reproducible_for_same_seed_with_ambiguity_bias(
    prefer_low_ambiguity: bool,
) -> None:
    width, height = 6, 6
    layout_rng = random.Random(99)
    cells_a = carve_layout(
        width=width, height=height, rng=layout_rng, density=0.25, max_run_length=6
    )
    cells_b = [Cell(row=c.row, col=c.col, is_black=c.is_black) for c in cells_a]

    fill_digits(
        cells_a,
        width=width,
        height=height,
        rng=random.Random(5),
        prefer_low_ambiguity=prefer_low_ambiguity,
    )
    fill_digits(
        cells_b,
        width=width,
        height=height,
        rng=random.Random(5),
        prefer_low_ambiguity=prefer_low_ambiguity,
    )

    assert [c.solution for c in cells_a] == [c.solution for c in cells_b]


def test_fill_digits_raises_on_impossible_layout() -> None:
    width, height = 11, 1
    cells = [Cell(row=0, col=c, is_black=False) for c in range(width)]

    with pytest.raises(RuntimeError):
        fill_digits(cells, width=width, height=height, rng=random.Random(0))


def test_ambiguity_key_is_infinite_when_digit_completes_no_run() -> None:
    runs_by_coord = {(0, 0): [((0, 0), (0, 1))]}

    key = _ambiguity_key(
        digit=5,
        coord=(0, 0),
        runs_by_coord=runs_by_coord,
        assignment={},
        prefer_low_ambiguity=True,
    )

    assert key == math.inf


def test_ambiguity_key_uses_combo_count_of_completed_run() -> None:
    runs_by_coord = {(0, 0): [((0, 0), (0, 1))]}
    assignment = {(0, 1): 1}

    key = _ambiguity_key(
        digit=2,
        coord=(0, 0),
        runs_by_coord=runs_by_coord,
        assignment=assignment,
        prefer_low_ambiguity=True,
    )

    assert key == get_combos(3, 2).count


def test_ambiguity_key_low_ambiguity_prefers_fewer_combos() -> None:
    runs_by_coord = {(0, 0): [((0, 0), (0, 1))]}
    assignment = {(0, 1): 1}

    # digit=2 completes the run at sum=3 (1 combo); digit=9 completes it
    # at sum=10 (4 combos): 2's key should sort before 9's.
    low_key = _ambiguity_key(2, (0, 0), runs_by_coord, assignment, True)
    high_key = _ambiguity_key(9, (0, 0), runs_by_coord, assignment, True)

    assert low_key < high_key


def test_ambiguity_key_high_ambiguity_prefers_more_combos() -> None:
    runs_by_coord = {(0, 0): [((0, 0), (0, 1))]}
    assignment = {(0, 1): 1}

    low_key = _ambiguity_key(2, (0, 0), runs_by_coord, assignment, False)
    high_key = _ambiguity_key(9, (0, 0), runs_by_coord, assignment, False)

    assert high_key < low_key
