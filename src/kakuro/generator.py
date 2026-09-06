"""Puzzle generation: layout -> fill -> clues -> uniqueness repair/retry.

Orchestrates `kakuro.layout`, `kakuro.fill`, and `kakuro.solver` into one
reproducible `kakuro.models.Puzzle`. Every random choice is driven by a
single `random.Random(seed)` instance, so the same `(width, height,
difficulty, seed, max_run_length)` always produces an identical `Puzzle`.
"""

from __future__ import annotations

import random
import time

from kakuro.difficulty import DifficultyPreset, get_preset
from kakuro.fill import fill_digits
from kakuro.layout import carve_layout
from kakuro.models import Cell, Puzzle, Run, runs_from_cells
from kakuro.solver import count_solutions, find_ambiguity

Coord = tuple[int, int]

MIN_MAX_RUN_LENGTH = 4
MAX_MAX_RUN_LENGTH = 9

_MAX_LAYOUTS = 400
_REFILLS_PER_LAYOUT = 25
_MAX_LOCAL_REPAIRS_PER_FILL = 20
_TIME_BUDGET_SECONDS = 45.0

# A random fill's clue sums are rarely globally unique -- most fills admit
# many alternate digit assignments consistent with the same sums. Proving
# uniqueness (or ambiguity) can itself require an expensive search, so
# `count_solutions`/`find_ambiguity` are capped to keep each attempt
# cheap; a capped (inconclusive) result is treated the same as "not
# unique" and retried.
_SOLVER_NODE_CAP = 2000
_REPAIR_NODE_CAP = 5000
_FILL_NODE_CAP = 200_000
_UNVERIFIED_ATTEMPTS = 10


class GenerationError(Exception):
    """Raised when no unique puzzle could be generated within budget."""


def generate_puzzle(
    width: int,
    height: int,
    difficulty: str,
    seed: int | None = None,
    max_run_length: int | None = None,
) -> Puzzle:
    """Generate a `Puzzle` whose clues have exactly one solution.

    `seed` is resolved via the standard `random` module when omitted, so
    the caller can still reproduce the result by printing it back.
    `max_run_length` falls back to the `difficulty` preset's default when
    omitted; an explicit value always wins, and must be in
    `[MIN_MAX_RUN_LENGTH, MAX_MAX_RUN_LENGTH]` -- shorter caps can't
    stay uniquely solvable while keeping the grid connected (see
    `kakuro.layout`'s module docstring).

    For each layout, ambiguous fills are first repaired locally --
    `kakuro.solver.find_ambiguity` pinpoints the run(s) responsible for a
    swap, and only those are re-rolled -- before falling back to a full
    re-fill (`_REFILLS_PER_LAYOUT` times) and then a fresh layout (up to
    `_MAX_LAYOUTS`, bounded by `_TIME_BUDGET_SECONDS` wall clock).

    Raises:
        GenerationError: if no unique puzzle is found within the retry
            budget.
        ValueError: if `difficulty` is not a known tier (from
            `kakuro.difficulty.get_preset`), or `max_run_length` is out of
            range.
    """
    resolved_seed, rng, preset, run_length = _resolve_params(
        difficulty, seed, max_run_length
    )

    deadline = time.monotonic() + _TIME_BUDGET_SECONDS
    for _layout_attempt in range(_MAX_LAYOUTS):
        if time.monotonic() > deadline:
            break
        try:
            cells = carve_layout(
                width, height, rng, preset.black_cell_density, run_length, deadline
            )
        except RuntimeError:
            continue

        for _fill_attempt in range(_REFILLS_PER_LAYOUT):
            try:
                fill_digits(
                    cells,
                    width,
                    height,
                    rng,
                    preset.prefer_low_ambiguity,
                    max_nodes=_FILL_NODE_CAP,
                )
            except RuntimeError:
                break

            if _resolve_uniqueness(cells, width, height, rng, deadline):
                _assign_clues(cells, width, height)
                return Puzzle(
                    width=width,
                    height=height,
                    difficulty=difficulty,
                    seed=resolved_seed,
                    max_run_length=run_length,
                    cells=cells,
                )

            if time.monotonic() > deadline:
                break

    raise GenerationError(
        f"couldn't generate a unique {width}x{height} {difficulty} puzzle "
        f"within budget -- try different dimensions or difficulty"
    )


def generate_unverified_puzzle(
    width: int,
    height: int,
    difficulty: str,
    seed: int | None = None,
    max_run_length: int | None = None,
) -> Puzzle:
    """Generate a `Puzzle` without checking that its clues are uniquely
    solvable -- for quickly previewing layout and rendering output while
    `generate_puzzle`'s uniqueness step is still unreliable at larger
    sizes. The result is very likely to have more than one solution.

    Raises:
        GenerationError: if no valid layout+fill is found within
            `_UNVERIFIED_ATTEMPTS` attempts.
        ValueError: if `difficulty` is not a known tier, or
            `max_run_length` is out of range.
    """
    resolved_seed, rng, preset, run_length = _resolve_params(
        difficulty, seed, max_run_length
    )

    for _attempt in range(_UNVERIFIED_ATTEMPTS):
        try:
            cells = carve_layout(
                width, height, rng, preset.black_cell_density, run_length
            )
            fill_digits(
                cells,
                width,
                height,
                rng,
                preset.prefer_low_ambiguity,
                max_nodes=_FILL_NODE_CAP,
            )
        except RuntimeError:
            continue
        _assign_clues(cells, width, height)
        return Puzzle(
            width=width,
            height=height,
            difficulty=difficulty,
            seed=resolved_seed,
            max_run_length=run_length,
            cells=cells,
        )

    raise GenerationError(
        f"couldn't carve/fill a {width}x{height} {difficulty} layout "
        f"after {_UNVERIFIED_ATTEMPTS} attempts"
    )


def _resolve_params(
    difficulty: str, seed: int | None, max_run_length: int | None
) -> tuple[int, random.Random, DifficultyPreset, int]:
    """Resolve and validate the shared inputs both generation entry
    points need: the seed, its `random.Random`, the difficulty preset,
    and the effective max run length."""
    resolved_seed = seed if seed is not None else random.randrange(2**32)
    rng = random.Random(resolved_seed)
    preset = get_preset(difficulty)
    run_length = (
        max_run_length if max_run_length is not None else preset.default_max_run_length
    )
    if not MIN_MAX_RUN_LENGTH <= run_length <= MAX_MAX_RUN_LENGTH:
        raise ValueError(
            f"max_run_length must be between {MIN_MAX_RUN_LENGTH} and "
            f"{MAX_MAX_RUN_LENGTH}, got {run_length}"
        )
    return resolved_seed, rng, preset, run_length


def _resolve_uniqueness(
    cells: list[Cell],
    width: int,
    height: int,
    rng: random.Random,
    deadline: float,
) -> bool:
    """Try to make the current fill uniquely solvable, mutating in place.

    Repeatedly finds a witnessing pair of alternate solutions and re-rolls
    one run touched by their difference, which is far cheaper than
    re-filling the whole grid and tends to converge quickly since each
    repair removes one specific swap rather than gambling on a fresh fill
    avoiding all of them.
    """
    for _ in range(_MAX_LOCAL_REPAIRS_PER_FILL):
        if count_solutions(cells, width, height, max_nodes=_SOLVER_NODE_CAP) == 1:
            return True
        if time.monotonic() > deadline:
            return False
        if not _repair_one_ambiguity(cells, width, height, rng):
            return False
    return count_solutions(cells, width, height, max_nodes=_SOLVER_NODE_CAP) == 1


def _repair_one_ambiguity(
    cells: list[Cell], width: int, height: int, rng: random.Random
) -> bool:
    """Re-roll one run touched by a found ambiguity; return whether it changed."""
    ambiguity = find_ambiguity(cells, width, height, max_nodes=_REPAIR_NODE_CAP)
    if ambiguity is None:
        return False
    solution_a, solution_b = ambiguity
    differing = [
        coord for coord in solution_a if solution_a[coord] != solution_b[coord]
    ]
    rng.shuffle(differing)

    runs_by_coord: dict[Coord, list[Run]] = {}
    for run in runs_from_cells(cells, width, height):
        for coord in run.cells:
            runs_by_coord.setdefault(coord, []).append(run)

    for coord in differing:
        candidate_runs = runs_by_coord.get(coord, [])
        if candidate_runs and _reroll_run(
            cells, width, rng.choice(candidate_runs), runs_by_coord, rng
        ):
            return True
    return False


def _reroll_run(
    cells: list[Cell],
    width: int,
    run: Run,
    runs_by_coord: dict[Coord, list[Run]],
    rng: random.Random,
) -> bool:
    """Assign `run`'s cells a fresh, valid digit *set*, not just a
    reordering of the current one.

    A run's clue sum -- the only thing the solver's search sees -- only
    depends on which digits are used, not which cell holds which, so
    permuting the current digits can never change the constraint causing
    the ambiguity. Picking new digits (still respecting the perpendicular
    run through each cell) can.
    """
    current = tuple(_solution_at(cells, width, coord) for coord in run.cells)
    order = list(run.cells)
    rng.shuffle(order)

    assignment = _backtrack_run_digits(cells, width, run, order, {}, runs_by_coord, rng)
    if assignment is None or tuple(assignment[coord] for coord in run.cells) == current:
        return False

    for coord, digit in assignment.items():
        cells[coord[0] * width + coord[1]].solution = digit
    return True


def _backtrack_run_digits(
    cells: list[Cell],
    width: int,
    run: Run,
    remaining: list[Coord],
    assignment: dict[Coord, int],
    runs_by_coord: dict[Coord, list[Run]],
    rng: random.Random,
) -> dict[Coord, int] | None:
    """Assign a digit to each of `remaining`, consistent with the
    perpendicular run through each cell and with the others in
    `assignment`; backtracks within this run only (bounded by its
    length, at most `generator.MAX_MAX_RUN_LENGTH`)."""
    if not remaining:
        return assignment

    coord, *rest = remaining
    forbidden = set(assignment.values())
    for other_run in runs_by_coord.get(coord, ()):
        if other_run.cells == run.cells:
            continue
        for other_coord in other_run.cells:
            if other_coord != coord:
                forbidden.add(_solution_at(cells, width, other_coord))

    candidates = [digit for digit in range(1, 10) if digit not in forbidden]
    rng.shuffle(candidates)
    for digit in candidates:
        assignment[coord] = digit
        result = _backtrack_run_digits(
            cells, width, run, rest, assignment, runs_by_coord, rng
        )
        if result is not None:
            return result
        del assignment[coord]
    return None


def _solution_at(cells: list[Cell], width: int, coord: Coord) -> int:
    """The digit at `coord`, which must already be filled."""
    solution = cells[coord[0] * width + coord[1]].solution
    assert solution is not None
    return solution


def _assign_clues(cells: list[Cell], width: int, height: int) -> None:
    """Set `across_clue`/`down_clue` on each run's black clue cell, in place."""
    for run in runs_from_cells(cells, width, height):
        (first_row, first_col), (second_row, _second_col) = run.cells[0], run.cells[1]
        if first_row == second_row:
            cells[first_row * width + (first_col - 1)].across_clue = run.clue_sum
        else:
            cells[(first_row - 1) * width + first_col].down_clue = run.clue_sum
