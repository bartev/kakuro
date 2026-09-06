"""Black/white cell layout carving via backtracking.

Row 0 and column 0 are always black -- they hold clues for runs that start
at the grid's edge. See the design spec's "Layout convention" section.

Every white run must have length in `[_MIN_RUN_LENGTH, max_run_length]`,
and the white region must form a single connected piece (no isolated
"island" of cells cut off from the rest of the puzzle by black cells).
Guaranteeing both at once isn't achievable by carving randomly and
patching local violations after the fact -- a length-1 or too-long run
fixed in isolation can easily reintroduce the other violation, or wall
off part of the grid. Instead, cells are decided one at a time in a
single backtracking search: each choice is checked against the run-length
bound immediately (so violations are never created in the first place),
and connectivity is checked once a complete, run-length-valid layout is
found, with the search backtracking into a different layout on failure.
"""

from __future__ import annotations

import random
import time

from kakuro.models import Cell

_MIN_RUN_LENGTH = 2
_WHITE_FIRST_PROBABILITY = 0.8
_MAX_CARVE_ATTEMPTS = 400
_NODES_PER_ATTEMPT = 5_000


def carve_layout(
    width: int,
    height: int,
    rng: random.Random,
    density: float,
    max_run_length: int,
    deadline: float | None = None,
) -> list[Cell]:
    """Carve a connected black/white cell layout for a `width`x`height` grid.

    Row 0 and column 0 are always black. The interior is shaped by a
    backtracking search so every white run has length in `[2,
    max_run_length]` and the white region is connected, then extra black
    cells are added (preserving both properties) up to roughly `density`
    of the interior, for visual density and difficulty.

    `deadline` (a `time.monotonic()` timestamp) bounds the *total* time
    spent across all attempts -- without it, a caller with its own time
    budget (`generator.py`) could see a single call run far longer than
    that budget, since each attempt is individually cheap but there can
    be many of them.

    Raises:
        RuntimeError: if no valid, connected layout is found within a
            bounded number of attempts (or before `deadline`).
    """
    for _ in range(_MAX_CARVE_ATTEMPTS):
        if deadline is not None and time.monotonic() > deadline:
            break
        is_black = _backtrack_minimal_layout(width, height, rng, max_run_length)
        if is_black is not None:
            _add_bonus_density(is_black, width, height, rng, density)
            return [
                Cell(row=row, col=col, is_black=is_black[row * width + col])
                for row in range(height)
                for col in range(width)
            ]
    raise RuntimeError(
        f"couldn't carve a connected {width}x{height} layout with "
        f"max_run_length={max_run_length} after {_MAX_CARVE_ATTEMPTS} attempts"
    )


def _backtrack_minimal_layout(
    width: int, height: int, rng: random.Random, max_run_length: int
) -> list[bool] | None:
    """Search for a minimal-density valid, connected layout.

    Decides each interior cell in row-major order, preferring white
    (extending the current run) and only trying black when white either
    isn't viable or backtracking requires it. Connectivity can only be
    checked once every cell is decided, so it's checked at that point,
    with a failure there causing backtracking into a different layout
    rather than a fresh attempt from scratch.
    """
    is_black = [row == 0 or col == 0 for row in range(height) for col in range(width)]
    order = [(row, col) for row in range(1, height) for col in range(1, width)]
    col_run = [0] * width
    nodes = [0]

    def recurse(index: int, row_run: int) -> bool:
        nodes[0] += 1
        if nodes[0] > _NODES_PER_ATTEMPT:
            return False
        if index == len(order):
            return _final_closing_ok(
                is_black, width, height
            ) and _white_region_connected(is_black, width, height)

        row, col = order[index]
        if col == 1:
            row_run = 0

        choices = (
            (False, True) if rng.random() < _WHITE_FIRST_PROBABILITY else (True, False)
        )
        for choose_black in choices:
            if choose_black:
                if (
                    row_run == _MIN_RUN_LENGTH - 1
                    or col_run[col] == _MIN_RUN_LENGTH - 1
                ):
                    continue
                is_black[row * width + col] = True
                previous_col_run = col_run[col]
                col_run[col] = 0
                if recurse(index + 1, 0):
                    return True
                col_run[col] = previous_col_run
                is_black[row * width + col] = False
            else:
                if row_run + 1 > max_run_length or col_run[col] + 1 > max_run_length:
                    continue
                is_black[row * width + col] = False
                previous_col_run = col_run[col]
                col_run[col] = previous_col_run + 1
                if recurse(index + 1, row_run + 1):
                    return True
                col_run[col] = previous_col_run
        return False

    return is_black if recurse(0, 0) else None


def _final_closing_ok(is_black: list[bool], width: int, height: int) -> bool:
    """No run may end at the grid's bottom/right edge with length 1.

    Mid-search, a run's final length is only known once something closes
    it (a black cell, or the edge) -- interior closes are checked as they
    happen, but the two edges need a check once the whole grid is filled.
    """
    for row in range(1, height):
        length = 0
        for col in range(width - 1, 0, -1):
            if is_black[row * width + col]:
                break
            length += 1
        if length == _MIN_RUN_LENGTH - 1:
            return False
    for col in range(1, width):
        length = 0
        for row in range(height - 1, 0, -1):
            if is_black[row * width + col]:
                break
            length += 1
        if length == _MIN_RUN_LENGTH - 1:
            return False
    return True


def _white_region_connected(is_black: list[bool], width: int, height: int) -> bool:
    """Whether every white cell is reachable from every other via edges."""
    whites = [
        (row, col)
        for row in range(height)
        for col in range(width)
        if not is_black[row * width + col]
    ]
    if not whites:
        return True

    remaining = set(whites)
    stack = [whites[0]]
    remaining.discard(whites[0])
    while stack:
        row, col = stack.pop()
        for neighbor_row, neighbor_col in (
            (row - 1, col),
            (row + 1, col),
            (row, col - 1),
            (row, col + 1),
        ):
            if (neighbor_row, neighbor_col) in remaining:
                remaining.discard((neighbor_row, neighbor_col))
                stack.append((neighbor_row, neighbor_col))
    return not remaining


def _run_length_at(
    is_black: list[bool], width: int, height: int, row: int, col: int, vertical: bool
) -> int:
    """Length of the white run through `(row, col)`, which must be white."""
    dr, dc = (1, 0) if vertical else (0, 1)
    length = 1
    r, c = row - dr, col - dc
    while 0 <= r < height and 0 <= c < width and not is_black[r * width + c]:
        length += 1
        r, c = r - dr, c - dc
    r, c = row + dr, col + dc
    while 0 <= r < height and 0 <= c < width and not is_black[r * width + c]:
        length += 1
        r, c = r + dr, c + dc
    return length


def _add_bonus_density(
    is_black: list[bool],
    width: int,
    height: int,
    rng: random.Random,
    density: float,
) -> None:
    """Blacken extra interior cells, up to `density`, without breaking
    the run-length or connectivity invariants `is_black` already satisfies.

    Adding a black cell can only shorten runs, never lengthen one, so the
    upper bound can't be broken this way -- only the length->=2 floor and
    connectivity need checking per addition.
    """
    interior = [(row, col) for row in range(1, height) for col in range(1, width)]
    rng.shuffle(interior)
    black_count = sum(is_black) - (width + height - 1)
    target_black_count = round(len(interior) * density)

    for row, col in interior:
        if black_count >= target_black_count:
            break
        index = row * width + col
        if is_black[index]:
            continue

        is_black[index] = True
        strands_neighbor = any(
            0 <= r < height
            and 0 <= c < width
            and not is_black[r * width + c]
            and _run_length_at(is_black, width, height, r, c, vertical)
            == _MIN_RUN_LENGTH - 1
            for vertical, (r, c) in (
                (False, (row, col - 1)),
                (False, (row, col + 1)),
                (True, (row - 1, col)),
                (True, (row + 1, col)),
            )
        )
        if strands_neighbor or not _white_region_connected(is_black, width, height):
            is_black[index] = False
        else:
            black_count += 1
