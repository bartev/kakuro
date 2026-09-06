"""Tests for `kakuro.render.puzzle_pdf`."""

import os
from pathlib import Path

import pytest

from kakuro.models import Cell, Puzzle
from kakuro.render.puzzle_pdf import max_dimensions, render_puzzle_pdf


def _small_puzzle() -> Puzzle:
    """A 3x3 puzzle: row 0 / col 0 black, one across run, one down run."""
    cells = [
        Cell(0, 0, is_black=True),
        Cell(0, 1, is_black=True),
        Cell(0, 2, is_black=True, down_clue=7),
        Cell(1, 0, is_black=True, across_clue=8),
        Cell(1, 1, is_black=False, solution=3),
        Cell(1, 2, is_black=False, solution=5),
        Cell(2, 0, is_black=True),
        Cell(2, 1, is_black=False, solution=4),
        Cell(2, 2, is_black=False, solution=2),
    ]
    return Puzzle(
        width=3, height=3, difficulty="easy", seed=1, max_run_length=6, cells=cells
    )


def test_max_dimensions_shrinks_as_cell_size_grows() -> None:
    small_cell = max_dimensions("letter", 20)
    large_cell = max_dimensions("letter", 40)
    assert small_cell[0] > large_cell[0]
    assert small_cell[1] > large_cell[1]


def test_max_dimensions_positive_for_default_cell_size() -> None:
    width, height = max_dimensions("letter", 30)
    assert width > 0
    assert height > 0


def test_max_dimensions_unknown_page_size_raises() -> None:
    with pytest.raises(ValueError):
        max_dimensions("poster", 30)


def test_render_puzzle_pdf_oversized_grid_raises(tmp_path: Path) -> None:
    max_width, max_height = max_dimensions("letter", 30)
    cells = [
        Cell(r, c, is_black=(r == 0 or c == 0))
        for r in range(max_height + 5)
        for c in range(max_width + 5)
    ]
    huge = Puzzle(
        width=max_width + 5,
        height=max_height + 5,
        difficulty="hard",
        seed=1,
        max_run_length=6,
        cells=cells,
    )
    output = tmp_path / "oversized.pdf"
    with pytest.raises(ValueError):
        render_puzzle_pdf(huge, str(output), show_solution=False)
    assert not output.exists()


def test_render_puzzle_pdf_writes_puzzle_sheet(tmp_path: Path) -> None:
    output = tmp_path / "puzzle.pdf"
    render_puzzle_pdf(_small_puzzle(), str(output), show_solution=False)
    assert output.exists()
    assert os.path.getsize(output) > 0


def test_render_puzzle_pdf_writes_solution_sheet(tmp_path: Path) -> None:
    output = tmp_path / "solution.pdf"
    render_puzzle_pdf(_small_puzzle(), str(output), show_solution=True)
    assert output.exists()
    assert os.path.getsize(output) > 0
