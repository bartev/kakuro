"""Named difficulty tiers for Kakuro generation.

Each `DifficultyPreset` bundles the knobs `layout.py` and `fill.py` use to
bias generation toward easier or harder puzzles: how densely interior
cells are blacked out, how long runs default to, and whether clue sums
with few or many possible digit combos (see `combos.get_combos`) are
preferred.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class DifficultyPreset:
    """Generation parameters for one named difficulty tier."""

    name: str
    black_cell_density: float
    default_max_run_length: int
    prefer_low_ambiguity: bool


# `default_max_run_length` stays >= `generator.MIN_MAX_RUN_LENGTH` (4):
# below that, keeping the grid connected while also uniquely solvable
# stops being practically achievable within the generator's retry budget
# (see `kakuro.layout`'s module docstring). Density here is *bonus*
# density layered on top of whatever `kakuro.layout.carve_layout`
# already needed structurally to respect `max_run_length`, so it mainly
# controls visual density/difficulty feel, not run-length itself.
PRESETS: dict[str, DifficultyPreset] = {
    "easy": DifficultyPreset(
        name="easy",
        black_cell_density=0.15,
        default_max_run_length=5,
        prefer_low_ambiguity=True,
    ),
    "medium": DifficultyPreset(
        name="medium",
        black_cell_density=0.25,
        default_max_run_length=6,
        prefer_low_ambiguity=True,
    ),
    "hard": DifficultyPreset(
        name="hard",
        black_cell_density=0.3,
        default_max_run_length=7,
        prefer_low_ambiguity=False,
    ),
    "expert": DifficultyPreset(
        name="expert",
        black_cell_density=0.35,
        default_max_run_length=9,
        prefer_low_ambiguity=False,
    ),
}


def get_preset(name: str) -> DifficultyPreset:
    """Look up a `DifficultyPreset` by tier name.

    Raises:
        ValueError: if `name` is not one of `PRESETS`.
    """
    try:
        return PRESETS[name]
    except KeyError:
        valid = ", ".join(sorted(PRESETS))
        raise ValueError(
            f"unknown difficulty {name!r} -- expected one of: {valid}"
        ) from None


# Easiest to hardest, in the order a user would naturally rank them --
# not `sorted(PRESETS)`, which would put "expert" before "hard".
DIFFICULTY_ORDER: tuple[str, ...] = tuple(PRESETS)


def resolve_difficulty_name(value: str) -> str:
    """Resolve `value` to a canonical difficulty name.

    Accepts either a name (e.g. "easy") or its 1-based position in
    `DIFFICULTY_ORDER` (e.g. "1" for "easy"), so typing a full name isn't
    required every time.

    Raises:
        ValueError: if `value` is neither a known name nor a valid index.
    """
    if value in PRESETS:
        return value

    try:
        index = int(value)
    except ValueError:
        valid = ", ".join(sorted(PRESETS))
        raise ValueError(
            f"unknown difficulty {value!r} -- expected one of: {valid}, or "
            f"1-{len(DIFFICULTY_ORDER)}"
        ) from None

    if not 1 <= index <= len(DIFFICULTY_ORDER):
        raise ValueError(
            f"difficulty index must be between 1 and {len(DIFFICULTY_ORDER)}, "
            f"got {index}"
        )
    return DIFFICULTY_ORDER[index - 1]
