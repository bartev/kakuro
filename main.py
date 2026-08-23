#!/usr/bin/env python

"""Kakuro cell expander

Given an integer `n`, and number of cells `1 <= k <= 9`,
find all combinations of `k` numbers `1-9` that sum up
to `n`, where no number is used more than once.
"""

from dataclasses import dataclass, field
from itertools import combinations

from pdf_output import generate_pdf

MAX_K = 9


def valid_sum_range(k: int) -> tuple[int, int]:
    """Min/max achievable sum of `k` distinct digits from 1-9."""
    return k * (k + 1) // 2, 9 * k - k * (k - 1) // 2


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


def get_combos(s: int, k: int) -> ComboResult:
    """Get all combos of `k` elements of 1-9 that sum up to `s`

    itertools.combinations guarantees each tuple comes out in sorted order
    (since nums is sorted)
    """
    nums = [1, 2, 3, 4, 5, 6, 7, 8, 9]
    return ComboResult(
        sum=s, k=k, combos=[c for c in combinations(nums, k) if sum(c) == s]
    )


def main():
    """Generate every achievable `(sum, k)` combo and render the cheatsheet."""
    pairs = sorted(
        (s, k)
        for k in range(2, MAX_K + 1)
        for s in range(valid_sum_range(k)[0], valid_sum_range(k)[1] + 1)
    )
    cheats = [get_combos(s, k) for s, k in pairs]
    generate_pdf(cheats, "kakuro_cheatsheet.pdf")


if __name__ == "__main__":
    main()
