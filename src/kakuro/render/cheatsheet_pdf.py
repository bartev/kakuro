"""Render Kakuro cheat sheet combos to a PDF.

Each combo is drawn as a 3x3 grid enclosed by a square, with digits
placed in their fixed keypad position: 1,2,3 / 4,5,6 / 7,8,9. Only
digits that are part of the combo are drawn. Each section starts
with a red-bordered grid showing every digit that appears in any of
its combos.
"""

from collections.abc import Sequence

from reportlab.lib.colors import Color, red
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen.canvas import Canvas

from kakuro.combos import ComboResult
from kakuro.render.fonts import BOLD, REGULAR

GRID_SIZE = 30
GRID_GAP = 6
ROW_GAP = 6
LABEL_WIDTH = 44
ALL_DIGITS_GAP = 6
COLUMN_GAP = 24
NUM_COLUMNS = 2
MARGIN = 40
FONT = REGULAR
LABEL_FONT = BOLD
LABEL_SIZE = 11
PAGE_WIDTH, PAGE_HEIGHT = letter

CONTENT_WIDTH = PAGE_WIDTH - 2 * MARGIN
COLUMN_WIDTH = (CONTENT_WIDTH - COLUMN_GAP * (NUM_COLUMNS - 1)) / NUM_COLUMNS
COLUMN_X = [MARGIN + i * (COLUMN_WIDTH + COLUMN_GAP) for i in range(NUM_COLUMNS)]


def _draw_grid(
    c: Canvas,
    x: float,
    y: float,
    digits: Sequence[int],
    border_color: Color | None = None,
) -> None:
    """Draw one 3x3 grid with its bottom-left corner at (x, y).

    `digits` are placed in their fixed keypad position: 1,2,3 /
    4,5,6 / 7,8,9. `border_color` defaults to black when omitted.
    """
    cell = GRID_SIZE / 3
    if border_color is not None:
        c.setStrokeColor(border_color)
    c.rect(x, y, GRID_SIZE, GRID_SIZE)
    if border_color is not None:
        c.setStrokeColor("black")

    c.setFont(FONT, 8)
    for digit in digits:
        row, col = divmod(digit - 1, 3)
        cx = x + col * cell + cell / 2
        cy = y + GRID_SIZE - (row + 1) * cell + cell / 2 - 3
        c.drawCentredString(cx, cy, str(digit))


def _line_capacity(grids_x: float, column_right: float) -> int:
    """Number of grids that fit on one line between `grids_x` and `column_right`."""
    width = column_right - grids_x
    return max(1, int((width + GRID_GAP) // (GRID_SIZE + GRID_GAP)))


def _lines_needed(combo_count: int, capacity: int) -> int:
    """Number of wrapped lines needed to lay out `combo_count` grids."""
    return -(-combo_count // capacity)


def generate_pdf(cheats: list[ComboResult], filename: str) -> None:
    """Write one row per `ComboResult` in `cheats` to `filename`.

    Each row starts with a red-bordered grid of `all_digits`, then a
    `sum | k` label in a fixed-width column, followed by that combo
    list's grids on the same line, wrapping onto indented
    continuation lines when a row runs out of column width. The
    fixed label column keeps grids aligned across rows. Rows flow
    down the first page column, then continue at the top of the
    next column, and finally onto a new page. A section that would
    otherwise be split across columns starts fresh at the top of the
    next column instead.
    """
    c = Canvas(filename, pagesize=letter)
    column = 0
    y = PAGE_HEIGHT - MARGIN - GRID_SIZE
    column_top_y = y

    def advance_column() -> None:
        nonlocal column, y
        column += 1
        if column >= NUM_COLUMNS:
            c.showPage()
            column = 0
        y = column_top_y

    for cheat in cheats:
        if y < MARGIN:
            advance_column()

        all_digits_x = COLUMN_X[column] + LABEL_WIDTH
        grids_x = all_digits_x + GRID_SIZE + ALL_DIGITS_GAP
        column_right = COLUMN_X[column] + COLUMN_WIDTH

        capacity = _line_capacity(grids_x, column_right)
        needed = _lines_needed(len(cheat.combos), capacity)
        available = int((y - MARGIN) // (GRID_SIZE + GRID_GAP)) + 1
        if needed > available and y != column_top_y:
            advance_column()
            all_digits_x = COLUMN_X[column] + LABEL_WIDTH
            grids_x = all_digits_x + GRID_SIZE + ALL_DIGITS_GAP
            column_right = COLUMN_X[column] + COLUMN_WIDTH

        c.setFont(LABEL_FONT, LABEL_SIZE)
        label = f"{cheat.sum} | {cheat.k}"
        c.drawString(COLUMN_X[column], y + (GRID_SIZE - LABEL_SIZE) / 2, label)

        _draw_grid(c, all_digits_x, y, cheat.all_digits, border_color=red)
        x = grids_x

        for combo in cheat.combos:
            if x + GRID_SIZE > column_right:
                x = grids_x
                y -= GRID_SIZE + GRID_GAP
                if y < MARGIN:
                    advance_column()
                    all_digits_x = COLUMN_X[column] + LABEL_WIDTH
                    grids_x = all_digits_x + GRID_SIZE + ALL_DIGITS_GAP
                    column_right = COLUMN_X[column] + COLUMN_WIDTH
                    x = grids_x
            _draw_grid(c, x, y, combo)
            x += GRID_SIZE + GRID_GAP

        y -= GRID_SIZE + ROW_GAP

    c.save()
