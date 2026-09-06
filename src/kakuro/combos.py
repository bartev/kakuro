"""Kakuro run combos.

Given a clue sum `s` and a run length `k`, find every combination of `k`
distinct digits 1-9 that sums to `s`. This is the ambiguity signal used
by both `difficulty.py` (biasing generation) and `solver.py` (candidate
digit-sets per run).
"""

from dataclasses import dataclass, field
from functools import cache
from itertools import combinations

MAX_K = 9


def valid_sum_range(k: int) -> tuple[int, int]:
    """Min/max achievable sum of `k` distinct digits from 1-9."""
    min_range = k * (k + 1) // 2
    max_range = 9 * k - k * (k - 1) // 2
    return min_range, max_range


@dataclass
class ComboResult:
    """Combinations of `k` elements of 1-9 that sum up to `sum`."""

    sum: int
    k: int
    combos: list[tuple[int, ...]]
    count: int = field(init=False)
    all_digits: list[int] = field(init=False)

    def __post_init__(self) -> None:
        self.count = len(self.combos)
        self.all_digits = sorted({digit for combo in self.combos for digit in combo})


@cache
def get_combos(s: int, k: int) -> ComboResult:
    """Get all combos of `k` elements of 1-9 that sum up to `s`.

    `itertools.combinations` guarantees each tuple comes out in sorted
    order (since `nums` is sorted). Cached -- `(s, k)` ranges over only a
    few hundred distinct pairs, but `fill.py`'s ambiguity bias calls this
    for every candidate digit at every backtracking node, so recomputing
    from scratch each time is pure waste. Safe to cache since callers
    only ever read the result, never mutate it.
    """
    nums = [1, 2, 3, 4, 5, 6, 7, 8, 9]
    return ComboResult(
        sum=s, k=k, combos=[c for c in combinations(nums, k) if sum(c) == s]
    )
