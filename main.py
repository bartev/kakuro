"""Kakuro cell expander

Given an integer `n`, and number of cells `1 <= k <= 9`,
find all combinations of `k` numbers `1-9` that sum up
to `n`, where no number is used more than once.
"""

from dataclasses import dataclass, field
from itertools import combinations

import rich

nums = [1, 2, 3, 4, 5, 6, 7, 8, 9]

cheat_combos = [(9, 3), (6, 3), (26, 6), (26, 4)]


@dataclass
class ComboResult:
    """Combinations of `k` elements of 1-9 that sum up to `sum`."""

    sum: int
    k: int
    combos: list[tuple[int, ...]]
    count: int = field(init=False)

    def __post_init__(self) -> None:
        self.count = len(self.combos)


def get_combos(s: int, k: int) -> ComboResult:
    """Get all combos of `k` elements of 1-9 that sum up to `s`

    itertools.combinations guarantees each tuple comes out in sorted order
    (since nums is sorted)
    """
    return ComboResult(
        sum=s, k=k, combos=[c for c in combinations(nums, k) if sum(c) == s]
    )


def main():
    """Iterate over all `cheat_combos`. Print the possible combos"""
    cheats = [get_combos(s, k) for (s, k) in sorted(cheat_combos)]
    for cheat in cheats:
        rich.print(cheat)


if __name__ == "__main__":
    main()
