"""Tests for `kakuro.generator`."""

from __future__ import annotations

from dataclasses import asdict

import pytest

from kakuro.generator import generate_puzzle, generate_unverified_puzzle
from kakuro.models import runs_from_cells
from kakuro.solver import count_solutions


def test_generate_puzzle_is_deterministic_for_a_given_seed() -> None:
    first = generate_puzzle(width=7, height=7, difficulty="easy", seed=1)
    second = generate_puzzle(width=7, height=7, difficulty="easy", seed=1)

    assert asdict(first) == asdict(second)


def test_generate_puzzle_without_seed_is_unique_and_solvable() -> None:
    puzzle = generate_puzzle(width=7, height=7, difficulty="easy")

    assert isinstance(puzzle.seed, int)
    assert count_solutions(puzzle.cells, puzzle.width, puzzle.height) == 1


def test_generate_puzzle_respects_max_run_length_override() -> None:
    puzzle = generate_puzzle(
        width=7, height=7, difficulty="easy", seed=2, max_run_length=4
    )

    assert puzzle.max_run_length == 4
    runs = runs_from_cells(puzzle.cells, puzzle.width, puzzle.height)
    assert all(2 <= run.length <= 4 for run in runs)


@pytest.mark.parametrize("max_run_length", [1, 2, 3, 10])
def test_generate_puzzle_rejects_out_of_range_max_run_length(
    max_run_length: int,
) -> None:
    with pytest.raises(ValueError, match="max_run_length"):
        generate_puzzle(
            width=7, height=7, difficulty="easy", seed=1, max_run_length=max_run_length
        )


def test_generate_puzzle_assigns_clue_sums_on_black_cells() -> None:
    puzzle = generate_puzzle(width=7, height=7, difficulty="medium", seed=3)

    runs = runs_from_cells(puzzle.cells, puzzle.width, puzzle.height)
    assert runs
    for run in runs:
        (first_row, first_col), (second_row, _second_col) = run.cells[0], run.cells[1]
        if first_row == second_row:
            clue_cell = puzzle.cell_at(first_row, first_col - 1)
            assert clue_cell.across_clue == run.clue_sum
        else:
            clue_cell = puzzle.cell_at(first_row - 1, first_col)
            assert clue_cell.down_clue == run.clue_sum


def test_generate_unverified_puzzle_is_deterministic_for_a_given_seed() -> None:
    first = generate_unverified_puzzle(width=13, height=21, difficulty="medium", seed=1)
    second = generate_unverified_puzzle(
        width=13, height=21, difficulty="medium", seed=1
    )

    assert asdict(first) == asdict(second)


def test_generate_unverified_puzzle_without_seed_produces_a_valid_fill() -> None:
    puzzle = generate_unverified_puzzle(width=13, height=21, difficulty="medium")

    assert isinstance(puzzle.seed, int)
    runs = runs_from_cells(puzzle.cells, puzzle.width, puzzle.height)
    assert runs
    for run in runs:
        digits = [puzzle.cell_at(row, col).solution for row, col in run.cells]
        assert len(set(digits)) == len(digits)


def test_generate_unverified_puzzle_respects_max_run_length_override() -> None:
    puzzle = generate_unverified_puzzle(
        width=13, height=21, difficulty="medium", seed=2, max_run_length=4
    )

    assert puzzle.max_run_length == 4
    runs = runs_from_cells(puzzle.cells, puzzle.width, puzzle.height)
    assert all(2 <= run.length <= 4 for run in runs)


@pytest.mark.parametrize("max_run_length", [1, 2, 3, 10])
def test_generate_unverified_puzzle_rejects_out_of_range_max_run_length(
    max_run_length: int,
) -> None:
    with pytest.raises(ValueError, match="max_run_length"):
        generate_unverified_puzzle(
            width=7, height=7, difficulty="easy", seed=1, max_run_length=max_run_length
        )


def test_generate_unverified_puzzle_assigns_clue_sums_on_black_cells() -> None:
    puzzle = generate_unverified_puzzle(width=13, height=21, difficulty="hard", seed=3)

    runs = runs_from_cells(puzzle.cells, puzzle.width, puzzle.height)
    assert runs
    for run in runs:
        (first_row, first_col), (second_row, _second_col) = run.cells[0], run.cells[1]
        if first_row == second_row:
            clue_cell = puzzle.cell_at(first_row, first_col - 1)
            assert clue_cell.across_clue == run.clue_sum
        else:
            clue_cell = puzzle.cell_at(first_row - 1, first_col)
            assert clue_cell.down_clue == run.clue_sum
