"""Tests for `kakuro.combos`."""

from kakuro.combos import MAX_K, ComboResult, get_combos, valid_sum_range


def test_valid_sum_range_two_digits() -> None:
    assert valid_sum_range(2) == (3, 17)


def test_valid_sum_range_nine_digits() -> None:
    assert valid_sum_range(9) == (45, 45)


def test_valid_sum_range_one_digit() -> None:
    assert valid_sum_range(1) == (1, 9)


def test_max_k_is_nine() -> None:
    assert MAX_K == 9


def test_get_combos_unique_low_sum() -> None:
    result = get_combos(3, 2)
    assert result.combos == [(1, 2)]
    assert result.count == 1
    assert result.all_digits == [1, 2]


def test_get_combos_unique_high_sum() -> None:
    result = get_combos(17, 2)
    assert result.combos == [(8, 9)]
    assert result.count == 1


def test_get_combos_multiple_options() -> None:
    result = get_combos(10, 2)
    assert result.combos == [(1, 9), (2, 8), (3, 7), (4, 6)]
    assert result.count == 4
    assert result.all_digits == [1, 2, 3, 4, 6, 7, 8, 9]


def test_get_combos_three_digits() -> None:
    result = get_combos(6, 3)
    assert result.combos == [(1, 2, 3)]
    assert result.count == 1


def test_get_combos_out_of_range_sum_has_no_combos() -> None:
    result = get_combos(1, 2)
    assert result.combos == []
    assert result.count == 0
    assert result.all_digits == []


def test_combo_result_fields_are_derived() -> None:
    result = ComboResult(sum=10, k=2, combos=[(1, 9), (4, 6)])
    assert result.count == 2
    assert result.all_digits == [1, 4, 6, 9]
