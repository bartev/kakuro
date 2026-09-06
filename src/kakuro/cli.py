"""`kakuro` command-line entry point.

Two subcommands:

- `kakuro generate`: builds a `kakuro.models.Puzzle` via
  `kakuro.generator.generate_puzzle` and renders it to a puzzle PDF and a
  solution PDF via `kakuro.render.puzzle_pdf.render_puzzle_pdf`.
- `kakuro cheatsheet`: reproduces the repo's original `main.py` behavior
  -- render every achievable `(sum, k)` combo to `kakuro_cheatsheet.pdf`
  in the current directory.
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from kakuro.combos import MAX_K, get_combos, valid_sum_range
from kakuro.difficulty import DIFFICULTY_ORDER, resolve_difficulty_name
from kakuro.generator import (
    MAX_MAX_RUN_LENGTH,
    MIN_MAX_RUN_LENGTH,
    GenerationError,
    generate_puzzle,
    generate_unverified_puzzle,
)
from kakuro.render.cheatsheet_pdf import generate_pdf
from kakuro.render.puzzle_pdf import PAGE_SIZES, render_puzzle_pdf

CHEATSHEET_FILENAME = "kakuro_cheatsheet.pdf"
DIFFICULTY_HELP = ", ".join(
    f"{index}={name}" for index, name in enumerate(DIFFICULTY_ORDER, start=1)
)

app = typer.Typer(help="Generate printable Kakuro puzzles.", no_args_is_help=True)


@app.command()
def generate(
    width: Annotated[int, typer.Option("--width", "-w", help="Grid width in cells.")],
    height: Annotated[
        int, typer.Option("--height", "-H", help="Grid height in cells.")
    ],
    difficulty: Annotated[
        str,
        typer.Option("--difficulty", "-d", help=f"One of: {DIFFICULTY_HELP}."),
    ],
    seed: Annotated[
        int | None,
        typer.Option("--seed", "-s", help="Random seed; omit to pick one."),
    ] = None,
    max_run_length: Annotated[
        int | None,
        typer.Option(
            "--max-run-length",
            "-m",
            help=(
                "Override the difficulty preset's max run length "
                f"({MIN_MAX_RUN_LENGTH}-{MAX_MAX_RUN_LENGTH})."
            ),
        ),
    ] = None,
    cell_size: Annotated[
        float, typer.Option("--cell-size", "-c", help="Cell size in points.")
    ] = 30.0,
    page_size: Annotated[
        str,
        typer.Option(
            "--page-size", "-p", help=f"One of: {', '.join(sorted(PAGE_SIZES))}."
        ),
    ] = "letter",
    output_dir: Annotated[
        Path,
        typer.Option("--output-dir", "-o", help="Directory to write the PDFs into."),
    ] = Path("."),
    name: Annotated[
        str | None,
        typer.Option("--name", "-n", help="Base filename; auto-generated if omitted."),
    ] = None,
    no_verify: Annotated[
        bool,
        typer.Option(
            "--no-verify",
            help=(
                "Debug: skip the uniqueness check and render whatever fill "
                "comes out first. The result is very likely to have more "
                "than one solution -- for previewing layout/rendering only."
            ),
        ),
    ] = False,
) -> None:
    """Generate a puzzle PDF and its matching solution PDF."""
    try:
        difficulty_name = resolve_difficulty_name(difficulty)
    except ValueError as exc:
        raise typer.BadParameter(str(exc), param_hint="--difficulty") from exc
    if page_size not in PAGE_SIZES:
        raise typer.BadParameter(
            f"must be one of {sorted(PAGE_SIZES)}", param_hint="--page-size"
        )
    if max_run_length is not None and not (
        MIN_MAX_RUN_LENGTH <= max_run_length <= MAX_MAX_RUN_LENGTH
    ):
        raise typer.BadParameter(
            f"must be between {MIN_MAX_RUN_LENGTH} and {MAX_MAX_RUN_LENGTH}",
            param_hint="--max-run-length",
        )

    generate_fn = generate_unverified_puzzle if no_verify else generate_puzzle
    try:
        puzzle = generate_fn(
            width=width,
            height=height,
            difficulty=difficulty_name,
            seed=seed,
            max_run_length=max_run_length,
        )
    except GenerationError as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(1) from exc

    if no_verify:
        typer.echo(
            "warning: --no-verify was used -- this puzzle's clues are NOT "
            "guaranteed to have a unique solution.",
            err=True,
        )

    resolved_name = (
        name or f"kakuro_{width}x{height}_{difficulty_name}_seed{puzzle.seed}"
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    puzzle_path = output_dir / f"{resolved_name}_puzzle.pdf"
    solution_path = output_dir / f"{resolved_name}_solution.pdf"

    try:
        render_puzzle_pdf(
            puzzle,
            str(puzzle_path),
            show_solution=False,
            cell_size=cell_size,
            page_size=page_size,
        )
        render_puzzle_pdf(
            puzzle,
            str(solution_path),
            show_solution=True,
            cell_size=cell_size,
            page_size=page_size,
        )
    except ValueError as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(1) from exc

    typer.echo(f"seed: {puzzle.seed}")
    typer.echo(f"puzzle: {puzzle_path}")
    typer.echo(f"solution: {solution_path}")


@app.command()
def cheatsheet() -> None:
    """Generate the combo cheatsheet PDF in the current directory."""
    pairs = sorted(
        (s, k)
        for k in range(2, MAX_K + 1)
        for s in range(valid_sum_range(k)[0], valid_sum_range(k)[1] + 1)
    )
    cheats = [get_combos(s, k) for s, k in pairs]
    generate_pdf(cheats, CHEATSHEET_FILENAME)
    typer.echo(CHEATSHEET_FILENAME)


def main() -> None:
    """Entry point registered as the `kakuro` console script."""
    app()


if __name__ == "__main__":
    main()
