"""Backtracking digit fill over a fixed black/white layout.

Assigns 1-9 to every white cell such that no run (from
`kakuro.models.runs_from_cells`) repeats a digit.
"""

from __future__ import annotations

import math
import random

from kakuro.combos import get_combos
from kakuro.models import Cell, runs_from_cells

Coord = tuple[int, int]
RunCoords = tuple[Coord, ...]


def fill_digits(
    cells: list[Cell],
    width: int,
    height: int,
    rng: random.Random,
    prefer_low_ambiguity: bool | None = None,
    max_nodes: int | None = None,
) -> None:
    """Fill every white cell's `.solution` with a valid 1-9 digit, in place.

    Order of cells and of digit tries is driven by `rng`, so the same
    seed always produces the same fill. When `prefer_low_ambiguity` is
    not `None`, candidate digits that complete a run are additionally
    ordered by that run's `combos.get_combos(sum, length).count` --
    ascending (fewer possible combos, i.e. easier) when `True`,
    descending (more possible combos, i.e. harder) when `False` -- as a
    bias layered on top of the `rng`-shuffled order.

    `max_nodes` bounds the search -- MRV ordering keeps most layouts fast,
    but doesn't guarantee it (filling is still NP-hard in general), so a
    caller with its own time budget (`generator.py`) needs a way to bail
    out of a single pathological call rather than risk it running far
    longer than that budget.

    Raises:
        RuntimeError: if no valid fill exists for this layout, or
            `max_nodes` is exhausted before one is found.
    """
    peers = _build_peers(cells, width, height)
    runs_by_coord = _build_runs_by_coord(cells, width, height)
    coords = [(cell.row, cell.col) for cell in cells if not cell.is_black]

    assignment: dict[Coord, int] = {}
    nodes = [0]
    if not _backtrack(
        set(coords),
        peers,
        runs_by_coord,
        assignment,
        rng,
        prefer_low_ambiguity,
        nodes,
        max_nodes,
    ):
        raise RuntimeError(
            f"no valid digit fill exists for this {width}x{height} layout, "
            "or the search budget was exhausted before finding one"
        )

    for cell in cells:
        if not cell.is_black:
            cell.solution = assignment[(cell.row, cell.col)]


def _build_peers(cells: list[Cell], width: int, height: int) -> dict[Coord, set[Coord]]:
    """Map each white coord to the other coords sharing a run with it."""
    peers: dict[Coord, set[Coord]] = {}
    for run in runs_from_cells(cells, width, height):
        for coord in run.cells:
            peers.setdefault(coord, set()).update(c for c in run.cells if c != coord)
    return peers


def _build_runs_by_coord(
    cells: list[Cell], width: int, height: int
) -> dict[Coord, list[RunCoords]]:
    """Map each white coord to the run(s) (as coord tuples) it belongs to."""
    runs_by_coord: dict[Coord, list[RunCoords]] = {}
    for run in runs_from_cells(cells, width, height):
        for coord in run.cells:
            runs_by_coord.setdefault(coord, []).append(run.cells)
    return runs_by_coord


def _backtrack(
    unassigned: set[Coord],
    peers: dict[Coord, set[Coord]],
    runs_by_coord: dict[Coord, list[RunCoords]],
    assignment: dict[Coord, int],
    rng: random.Random,
    prefer_low_ambiguity: bool | None,
    nodes: list[int],
    max_nodes: int | None,
) -> bool:
    """Assign every coord in `unassigned`, backtracking on dead ends.

    Picks the most-constrained coord (fewest remaining candidate digits)
    next at each step, rather than a fixed order -- without this, a
    fixed-order search can commit early to a branch that only reveals a
    dead end deep in the grid, causing severe blowup on larger or denser
    layouts. Selection is otherwise deterministic given `assignment`, so
    reproducibility comes entirely from the same `rng` draws happening in
    the same order for a given seed.
    """
    nodes[0] += 1
    if max_nodes is not None and nodes[0] > max_nodes:
        return False
    if not unassigned:
        return True

    coord, candidates = _most_constrained(unassigned, peers, assignment)
    if not candidates:
        return False

    rng.shuffle(candidates)
    if prefer_low_ambiguity is not None:
        candidates.sort(
            key=lambda digit: _ambiguity_key(
                digit, coord, runs_by_coord, assignment, prefer_low_ambiguity
            )
        )

    unassigned.discard(coord)
    for digit in candidates:
        assignment[coord] = digit
        if _backtrack(
            unassigned,
            peers,
            runs_by_coord,
            assignment,
            rng,
            prefer_low_ambiguity,
            nodes,
            max_nodes,
        ):
            return True
        del assignment[coord]
    unassigned.add(coord)

    return False


def _most_constrained(
    unassigned: set[Coord],
    peers: dict[Coord, set[Coord]],
    assignment: dict[Coord, int],
) -> tuple[Coord, list[int]]:
    """The unassigned coord with fewest remaining candidate digits, and them."""
    best_coord: Coord | None = None
    best_candidates: list[int] | None = None
    for coord in unassigned:
        used = {assignment[peer] for peer in peers.get(coord, ()) if peer in assignment}
        candidates = [digit for digit in range(1, 10) if digit not in used]
        if best_candidates is None or len(candidates) < len(best_candidates):
            best_coord, best_candidates = coord, candidates
            if not candidates:
                break
    assert best_coord is not None and best_candidates is not None
    return best_coord, best_candidates


def _ambiguity_key(
    digit: int,
    coord: Coord,
    runs_by_coord: dict[Coord, list[RunCoords]],
    assignment: dict[Coord, int],
    prefer_low_ambiguity: bool,
) -> float:
    """Sort key biasing toward low- or high-combo-count run completions.

    Only runs that `digit` would fully complete (every other cell
    already assigned) carry a signal; digits that complete no run sort
    after all digits that do, in either direction, so the bias never
    overrides information we actually have.
    """
    combo_counts = []
    for run_coords in runs_by_coord.get(coord, ()):
        others = [c for c in run_coords if c != coord]
        if all(other in assignment for other in others):
            total = digit + sum(assignment[other] for other in others)
            combo_counts.append(get_combos(total, len(run_coords)).count)

    if not combo_counts:
        return math.inf

    average = sum(combo_counts) / len(combo_counts)
    return average if prefer_low_ambiguity else -average
