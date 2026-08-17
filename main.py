"""Kakuro cell expander

Given an integer `n`, and number of cells `1 <= k <= 9`,
find all combinations of `k` numbers `1-9` that sum up
to `n`, where no number is used more than once.
"""

from itertools import combinations

import rich

nums = [1, 2, 3, 4, 5, 6, 7, 8, 9]

cheat_combos = [(9, 3), (6, 3), (26, 4)]


def get_combos(s: int, k: int) -> list[tuple[int, ...]]:
    """Get all combos of `k` elements of 1-9 that sum up to `s`"""
    combos = list(combinations(nums, k))
    filtered_combos = [combo for combo in combos if sum(combo) == s]
    return {
        "len": len(filtered_combos),
        "sum": s,
        "k": k,
        "combos": filtered_combos,
    }


def main():
    print("Hello from kakuro!")
    fc = get_combos(9, 3)
    rich.print(fc)
    print("---")
    cheats = [get_combos(s, k) for (s, k) in cheat_combos]
    for cheat in cheats:
        rich.print(cheat)


if __name__ == "__main__":
    main()
