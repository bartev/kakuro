# Kakuro puzzle generator — design

Date: 2026-09-05
Status: approved, in implementation

## Goal

A CLI app that generates printable Kakuro puzzles (and matching solution
sheets) with dimensions and difficulty as parameters, fully reproducible
from a printed seed. Designed so a future macOS/iOS app can reuse the
engine's output without re-implementing the algorithm.

## Package layout

```
src/kakuro/
  __init__.py
  models.py           # Cell, Run, Puzzle, runs_from_cells -- DONE, shared contract
  combos.py            # k-digit combos summing to n (migrated from main.py)
  difficulty.py       # named-tier presets -> generation parameters
  layout.py             # black/white cell carving + run-length repair
  fill.py                 # backtracking digit fill over a fixed layout
  solver.py             # uniqueness-verification CSP solver
  generator.py       # orchestrates layout -> fill -> clues -> uniqueness retry
  cli.py                  # argparse entrypoint: `kakuro generate`, `kakuro cheatsheet`
  render/
    __init__.py
    puzzle_pdf.py     # renders a Puzzle (blank or solved) to PDF
    cheatsheet_pdf.py  # migrated from pdf_output.py, unchanged behavior
tests/
  test_*.py            # mirrors src/kakuro/
macos/KakuroGenerator/  # stub SwiftUI app, shells out to the `kakuro` CLI
```

`src/kakuro/models.py` already exists — treat it as a fixed contract.
Do not change its public shapes (`Cell`, `Run`, `Puzzle`, `runs_from_cells`)
without checking with the other modules that depend on them; adding fields
is fine, renaming/removing is not.

## Data model (already implemented, `src/kakuro/models.py`)

- `Cell(row, col, is_black, across_clue=None, down_clue=None, solution=None)`
  — mutable; generation code sets `is_black`/`solution`/clues in place.
- `Run(cells: tuple[(row,col),...], clue_sum)` with `.length` — only runs of
  length >= 2 exist; a length-1 white cell is not a valid Kakuro run.
- `Puzzle(width, height, difficulty, seed, max_run_length, cells)` —
  `cells` is row-major (`cells[row * width + col]`), plus `.cell_at(r, c)`,
  `.to_json()` / `Puzzle.from_json()`.
- `runs_from_cells(cells, width, height) -> list[Run]` derives every
  across/down run from the black/white pattern. Its `clue_sum` is 0 until
  all cells in that run have a `solution` assigned.

## Layout convention

Row 0 and column 0 are always black — they exist only to hold clues for
runs that start at the grid's edge (a run needs a black cell immediately
above/left of it to hold its sum; the very first row/column has nowhere
else to put one). The playable interior is rows/cols `1..height-1` /
`1..width-1`. This matches the scanned example
(`kakuro_scanned_example.png`): the whole first row and column are black,
and every white run has a black clue cell directly above or to its left,
diagonally split, with the across sum in the top-right triangle and the
down sum in the bottom-left triangle.

## Generation algorithm

1. Everything is driven by a single `random.Random(seed)` instance — same
   `(width, height, difficulty, seed, max_run_length)` must always produce
   an identical `Puzzle`.
2. **Layout** (`layout.py`): start with row 0 / col 0 black, interior all
   white. Randomly black out interior cells at a density from the
   difficulty preset. Repair pass: any white run shorter than 2 gets its
   black cell removed (merge into the run); any white run longer than
   `max_run_length` gets a black cell inserted to split it. Repeat until
   stable. `max_run_length` is a first-class parameter, valid range 2-9,
   default 6 (independent of difficulty — difficulty presets set a
   default, but an explicit `--max-run-length` flag always wins).
3. **Fill** (`fill.py`): backtracking assignment of 1-9 to white cells, no
   digit repeated within any run (use `runs_from_cells` to know the
   constraints). Order and tie-breaks driven by the seeded RNG.
4. **Clue difficulty bias**: when choosing between fill backtracking
   branches (or when accepting/rejecting a completed fill), prefer runs
   whose resulting `(sum, length)` has few possible combos (via
   `combos.get_combos`) for easy difficulty, many for hard. This reuses
   `combos.py` as the ambiguity signal — see `difficulty.py`.
5. **Uniqueness check** (`solver.py`): a CSP solver over runs, candidate
   digit-sets per run from `combos.get_combos(sum, length)`, pruned by
   cross-constraints at shared cells, MRV heuristic (fewest remaining
   candidates first). Must detect >= 2 solutions and stop early (don't
   need to enumerate all). If not unique: re-fill (bounded retries) with
   the same layout, then re-carve the layout if still failing.
6. Retry budget exceeded -> raise a clear error (surfaced by the CLI):
   e.g. "couldn't generate a unique 13x21 hard puzzle after N attempts —
   try different dimensions or difficulty."

## Difficulty (`difficulty.py`)

Named tiers: `easy`, `medium`, `hard`, `expert`. Each is a preset bundle of:
black-cell density, run-length distribution (skewed short for easy, long
for hard, bounded by `max_run_length`), and combo-ambiguity preference
(low-combo-count sums preferred for easy, high for hard/expert). Presets
set the *default* `max_run_length`; an explicit `--max-run-length` flag
overrides it for any tier.

## Rendering (`render/puzzle_pdf.py`)

- ReportLab canvas-based, same style as the existing
  `render/cheatsheet_pdf.py` (migrated `pdf_output.py`): explicit x/y
  layout math, no layout framework.
- Cell size and page size are both parameters:
  - `--cell-size` points, default 30 (matches `kakuro_cheatsheet.pdf`'s
    `GRID_SIZE` — the minimum readable size for writing a digit by hand).
    This is a floor by convention, not by code: if the user explicitly
    passes a smaller `--cell-size`, honor it (their explicit choice to
    trade legibility for a bigger grid on one page).
  - `--page-size` (`letter` default; also support `a4`, `legal`,
    `tabloid`) determines the printable area.
  - Given page size and cell size, compute the max `width`/`height` that
    fit within margins. If the requested `--width`/`--height` exceeds
    that at the effective cell size, error out with a message stating the
    max size at that cell size (no multi-page tiling in this pass — note
    it as a future extension, don't build it).
- Black cells: diagonal split, across sum top-right, down sum bottom-left
  (only draw the half that applies), matching the scanned example. White
  cells: blank on the puzzle sheet, filled with `solution` on the
  solution sheet.
- Footer on both puzzle and solution PDFs: width x height, difficulty,
  seed, max run length — so a printed sheet is self-documenting and the
  exact `kakuro generate` invocation can be reconstructed from it.

## CLI (`cli.py`, stdlib `argparse`, no new dependency)

```
kakuro generate --width W --height H --difficulty {easy,medium,hard,expert}
  [--seed N] [--max-run-length N] [--cell-size PT] [--page-size letter|a4|legal|tabloid]
  [--output-dir DIR] [--name NAME]
```
Writes `<name>_puzzle.pdf` and `<name>_solution.pdf` (two files — not a
combined PDF). Omitted `--seed` picks one at random and prints it, so the
run is still reproducible after the fact.

```
kakuro cheatsheet
```
Existing `main.py` behavior, unchanged, just relocated behind the CLI.

Registered via `[project.scripts] kakuro = "kakuro.cli:main"` in
`pyproject.toml` (already added).

## macOS stub (`macos/KakuroGenerator/`)

A plain Xcode SwiftUI app — a portability spike, not production UI:
width/height steppers, a difficulty picker, an optional seed field, a
"Generate" button that runs the installed `kakuro` CLI via `Process`
(look it up via `/usr/bin/env kakuro`, with a settings field to override
the path if it's not on `PATH`), and reveals the two resulting PDFs in
Finder on success. No packaging/signing/distribution work in this pass.
No automated tests for it — manual verification only.

## Testing

pytest, mirroring `src/kakuro/`:
- `combos.py`: correctness of `get_combos`/`valid_sum_range` (formalizes
  what `main.py` already does today).
- `layout.py`: after carving+repair, every run is length 2..`max_run_length`;
  row 0 / col 0 are always black.
- `fill.py`: no repeated digit within any run in the completed fill.
- `solver.py`: a crafted ambiguous clue set is detected as non-unique; a
  crafted good one is confirmed unique.
- `generator.py`: determinism — same `(width, height, difficulty, seed,
  max_run_length)` produces field-identical `Puzzle`s across two calls.
- `cli.py`: subprocess smoke test — invoke `kakuro generate ...`, check
  exit code and that both output files exist.
- No automated tests for the macOS stub.

## Coding standards to follow (from the user's global config)

Python: type hints everywhere, docstrings on public functions/classes,
short/descriptive names, PEP 8, functions do one thing, `ruff check` +
`ruff format` + `pyright` must be clean. No comments explaining *what*
code does — only non-obvious *why*. No speculative abstraction — build
what this design calls for, not more.
