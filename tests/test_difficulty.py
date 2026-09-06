"""Tests for `kakuro.difficulty`."""

import pytest

from kakuro.difficulty import PRESETS, get_preset
from kakuro.generator import MAX_MAX_RUN_LENGTH, MIN_MAX_RUN_LENGTH

TIERS = ("easy", "medium", "hard", "expert")


def test_presets_has_all_four_tiers() -> None:
    assert set(PRESETS) == set(TIERS)


@pytest.mark.parametrize("name", TIERS)
def test_preset_name_matches_key(name: str) -> None:
    assert PRESETS[name].name == name


@pytest.mark.parametrize("name", TIERS)
def test_black_cell_density_in_range(name: str) -> None:
    density = PRESETS[name].black_cell_density
    assert 0.15 <= density <= 0.45


@pytest.mark.parametrize("name", TIERS)
def test_default_max_run_length_in_range(name: str) -> None:
    length = PRESETS[name].default_max_run_length
    assert MIN_MAX_RUN_LENGTH <= length <= MAX_MAX_RUN_LENGTH


def test_black_cell_density_increases_with_difficulty() -> None:
    densities = [PRESETS[name].black_cell_density for name in TIERS]
    assert densities == sorted(densities)
    assert len(set(densities)) == len(densities)


def test_default_max_run_length_increases_with_difficulty() -> None:
    lengths = [PRESETS[name].default_max_run_length for name in TIERS]
    assert lengths == sorted(lengths)


def test_easy_prefers_low_ambiguity() -> None:
    assert PRESETS["easy"].prefer_low_ambiguity is True


def test_hard_and_expert_prefer_high_ambiguity() -> None:
    assert PRESETS["hard"].prefer_low_ambiguity is False
    assert PRESETS["expert"].prefer_low_ambiguity is False


def test_get_preset_returns_named_preset() -> None:
    assert get_preset("hard") is PRESETS["hard"]


def test_get_preset_unknown_name_raises_value_error() -> None:
    with pytest.raises(ValueError, match="unknown difficulty"):
        get_preset("nightmare")
