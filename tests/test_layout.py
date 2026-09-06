"""Tests for `kakuro.layout`."""

import random

import pytest

from kakuro.layout import carve_layout
from kakuro.models import Cell

GRID_SIZES = [(8, 8), (10, 7), (13, 21)]
SEEDS = [1, 2, 42]
DENSITY = 0.25
MAX_RUN_LENGTH = 6


def _white_run_lengths(cells: list[Cell], width: int, height: int) -> list[int]:
    def cell_at(row: int, col: int) -> Cell:
        return cells[row * width + col]

    lengths: list[int] = []

    for row in range(height):
        run_length = 0
        for col in range(width + 1):
            is_white = col < width and not cell_at(row, col).is_black
            if is_white:
                run_length += 1
            elif run_length > 0:
                lengths.append(run_length)
                run_length = 0

    for col in range(width):
        run_length = 0
        for row in range(height + 1):
            is_white = row < height and not cell_at(row, col).is_black
            if is_white:
                run_length += 1
            elif run_length > 0:
                lengths.append(run_length)
                run_length = 0

    return lengths


def _is_white_region_connected(cells: list[Cell]) -> bool:
    whites = [(cell.row, cell.col) for cell in cells if not cell.is_black]
    if not whites:
        return True

    remaining = set(whites)
    stack = [whites[0]]
    remaining.discard(whites[0])
    while stack:
        row, col = stack.pop()
        for neighbor in (
            (row - 1, col),
            (row + 1, col),
            (row, col - 1),
            (row, col + 1),
        ):
            if neighbor in remaining:
                remaining.discard(neighbor)
                stack.append(neighbor)
    return not remaining


@pytest.mark.parametrize("width,height", GRID_SIZES)
@pytest.mark.parametrize("seed", SEEDS)
def test_row_zero_and_column_zero_are_black(width: int, height: int, seed: int) -> None:
    cells = carve_layout(width, height, random.Random(seed), DENSITY, MAX_RUN_LENGTH)
    for cell in cells:
        if cell.row == 0 or cell.col == 0:
            assert cell.is_black


@pytest.mark.parametrize("width,height", GRID_SIZES)
@pytest.mark.parametrize("seed", SEEDS)
def test_every_white_run_length_within_bounds(
    width: int, height: int, seed: int
) -> None:
    cells = carve_layout(width, height, random.Random(seed), DENSITY, MAX_RUN_LENGTH)
    lengths = _white_run_lengths(cells, width, height)
    assert lengths
    assert all(2 <= length <= MAX_RUN_LENGTH for length in lengths)


@pytest.mark.parametrize("width,height", GRID_SIZES)
@pytest.mark.parametrize("seed", SEEDS)
def test_white_region_is_connected(width: int, height: int, seed: int) -> None:
    cells = carve_layout(width, height, random.Random(seed), DENSITY, MAX_RUN_LENGTH)
    assert _is_white_region_connected(cells)


@pytest.mark.parametrize("width,height", GRID_SIZES)
@pytest.mark.parametrize("seed", SEEDS)
def test_carve_layout_is_deterministic(width: int, height: int, seed: int) -> None:
    first = carve_layout(width, height, random.Random(seed), DENSITY, MAX_RUN_LENGTH)
    second = carve_layout(width, height, random.Random(seed), DENSITY, MAX_RUN_LENGTH)
    assert first == second
