"""Kakuro cell expander

Given an integer `n`, and number of cells `1 <= k <= 9`,
find all combinations of `k` numbers `1-9` that sum up
to `n`, where no number is used more than once.
"""

from dataclasses import dataclass, field
from itertools import combinations


from pdf_output import generate_pdf

nums = [1, 2, 3, 4, 5, 6, 7, 8, 9]

# TODO [2026-08-20] How can i find possible valid combos?

cheat_combos = [
    (3, 2),
    (4, 2),
    (5, 2),
    (6, 2),
    (6, 3),
    (7, 2),
    (7, 3),
    (8, 2),
    (8, 3),
    (9, 2),
    (9, 3),
    (10, 3),
    (10, 4),
    (11, 2),
    (11, 3),
    (11, 4),
    (12, 2),
    (12, 3),
    (13, 2),
    (13, 3),
    (13, 4),
    (14, 2),
    (14, 3),
    (14, 3),
    (15, 2),
    (15, 3),
    (15, 4),
    (15, 5),
    (16, 2),
    (16, 4),
    (16, 5),
    (17, 2),
    (17, 3),
    (18, 3),
    (18, 5),
    (19, 3),
    (19, 4),
    (19, 5),
    (20, 3),
    (20, 4),
    (20, 5),
    (21, 3),
    (21, 5),
    (21, 6),
    (22, 3),
    (22, 6),
    (23, 3),
    (23, 4),
    (23, 6),
    (24, 3),
    (24, 5),
    (24, 6),
    (25, 4),
    (25, 5),
    (25, 6),
    (26, 4),
    (26, 5),
    (26, 6),
    (27, 6),
    (28, 4),
    (29, 4),
    (29, 5),
    (30, 4),
    (30, 5),
    (30, 6),
    (31, 5),
    (31, 6),
    (32, 5),
    (32, 6),
    (33, 5),
    (33, 6),
    # (34, 2),
    (34, 5),
    (34, 6),
    (35, 5),
    (35, 6),
    (36, 6),
    (37, 6),
    (38, 6),
    (39, 6),
]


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
    return ComboResult(
        sum=s, k=k, combos=[c for c in combinations(nums, k) if sum(c) == s]
    )


def main():
    """Iterate over all `cheat_combos`. Print the possible combos"""
    cheats = [get_combos(s, k) for (s, k) in sorted(cheat_combos)]
    # for cheat in cheats:
    #     rich.print(cheat)
    generate_pdf(cheats, "kakuro_cheatsheet.pdf")


if __name__ == "__main__":
    main()
