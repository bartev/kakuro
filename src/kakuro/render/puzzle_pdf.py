"""Render a `kakuro.models.Puzzle` to PDF.

Follows the scanned-example convention: black cells are split by a
diagonal from top-left to bottom-right, the across-sum clue sits in
the top-right triangle and the down-sum clue in the bottom-left
triangle, and only the triangle(s) whose clue is set are drawn. White
cells are bordered, and (on the solution sheet) show their solved
digit.
"""

from __future__ import annotations

from reportlab.lib.colors import black, white
from reportlab.lib.pagesizes import A4, LEGAL, TABLOID, letter
from reportlab.pdfgen.canvas import Canvas

from kakuro.models import Cell, Puzzle
from kakuro.render.fonts import BOLD, REGULAR

PAGE_SIZES: dict[str, tuple[float, float]] = {
    "letter": letter,
    "a4": A4,
    "legal": LEGAL,
    "tabloid": TABLOID,
}

MARGIN = 40
FOOTER_HEIGHT = 20
FONT = REGULAR
BOLD_FONT = BOLD
BLACK_CELL_INSET = 1.5


def _page_size(page_size: str) -> tuple[float, float]:
    """Look up `page_size`'s `(width, height)` in points."""
    try:
        return PAGE_SIZES[page_size]
    except KeyError:
        raise ValueError(
            f"unknown page_size {page_size!r}; choose one of {sorted(PAGE_SIZES)}"
        ) from None


def max_dimensions(
    page_size: str, cell_size: float, margin: float = 40
) -> tuple[int, int]:
    """Return the max `(width, height)` in grid cells fitting on `page_size`.

    Space for the footer is reserved regardless of `cell_size`, since
    the footer's text height doesn't scale with the grid.
    """
    page_width, page_height = _page_size(page_size)
    width = int((page_width - 2 * margin) // cell_size)
    height = int((page_height - 2 * margin - FOOTER_HEIGHT) // cell_size)
    return width, height


def _draw_black_cell(
    c: Canvas, cell: Cell, x: float, y_top: float, size: float
) -> None:
    """Draw one black cell, with its clue diagonal if it holds a clue.

    A thin white inset border separates adjacent black cells visually --
    without it, a run of several clue-free black cells reads as one
    undifferentiated block.
    """
    y_bottom = y_top - size
    c.setFillColor(black)
    c.rect(x, y_bottom, size, size, fill=1, stroke=1)

    c.setStrokeColor(white)
    c.setLineWidth(0.75)
    inset = BLACK_CELL_INSET
    c.rect(x + inset, y_bottom + inset, size - 2 * inset, size - 2 * inset, fill=0)
    c.setLineWidth(1)
    c.setStrokeColor(black)

    if cell.across_clue is None and cell.down_clue is None:
        return

    pad = inset + size * 0.1
    font_size = size * 0.32
    c.setStrokeColor(white)
    c.line(x + inset, y_top - inset, x + size - inset, y_bottom + inset)
    c.setStrokeColor(black)
    c.setFillColor(white)
    c.setFont(FONT, font_size)
    if cell.across_clue is not None:
        c.drawRightString(
            x + size - pad, y_top - pad - font_size * 0.7, str(cell.across_clue)
        )
    if cell.down_clue is not None:
        c.drawString(x + pad, y_bottom + pad, str(cell.down_clue))
    c.setFillColor(black)


def _draw_white_cell(
    c: Canvas, cell: Cell, x: float, y_top: float, size: float, show_solution: bool
) -> None:
    """Draw one white cell, with its solution digit when requested."""
    y_bottom = y_top - size
    c.setFillColor(white)
    c.setStrokeColor(black)
    c.rect(x, y_bottom, size, size, fill=1, stroke=1)

    if show_solution and cell.solution is not None:
        font_size = size * 0.5
        c.setFillColor(black)
        c.setFont(BOLD_FONT, font_size)
        c.drawCentredString(
            x + size / 2, y_bottom + size / 2 - font_size * 0.35, str(cell.solution)
        )


def _draw_footer(c: Canvas, puzzle: Puzzle, page_width: float) -> None:
    """Draw the self-documenting footer below the grid."""
    text = (
        f"{puzzle.width}x{puzzle.height} | {puzzle.difficulty} | "
        f"seed {puzzle.seed} | max run {puzzle.max_run_length}"
    )
    c.setFont(FONT, 10)
    c.setFillColor(black)
    c.drawCentredString(page_width / 2, MARGIN, text)


def render_puzzle_pdf(
    puzzle: Puzzle,
    filename: str,
    show_solution: bool,
    cell_size: float = 30,
    page_size: str = "letter",
) -> None:
    """Render `puzzle` to `filename`, centered within `page_size`'s margins.

    Raises `ValueError` if `puzzle` doesn't fit within margins at
    `cell_size` on `page_size` -- before drawing anything.
    """
    page_width, page_height = _page_size(page_size)
    max_width, max_height = max_dimensions(page_size, cell_size, MARGIN)
    if puzzle.width > max_width or puzzle.height > max_height:
        raise ValueError(
            f"{puzzle.width}x{puzzle.height} puzzle exceeds the max "
            f"{max_width}x{max_height} grid that fits a {page_size} page "
            f"at {cell_size}pt cells"
        )

    grid_width = puzzle.width * cell_size
    grid_height = puzzle.height * cell_size
    x0 = (page_width - grid_width) / 2
    usable_height = page_height - 2 * MARGIN - FOOTER_HEIGHT
    y0 = MARGIN + FOOTER_HEIGHT + (usable_height - grid_height) / 2

    c = Canvas(filename, pagesize=(page_width, page_height))
    for row in range(puzzle.height):
        for col in range(puzzle.width):
            cell = puzzle.cell_at(row, col)
            x = x0 + col * cell_size
            y_top = y0 + grid_height - row * cell_size
            if cell.is_black:
                _draw_black_cell(c, cell, x, y_top, cell_size)
            else:
                _draw_white_cell(c, cell, x, y_top, cell_size, show_solution)

    _draw_footer(c, puzzle, page_width)
    c.save()
