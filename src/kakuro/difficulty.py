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
