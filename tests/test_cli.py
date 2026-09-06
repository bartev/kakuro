"""Subprocess smoke tests for the `kakuro` CLI."""

from __future__ import annotations

import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_generate_writes_puzzle_and_solution_pdfs(tmp_path: Path) -> None:
    result = subprocess.run(
        [
            "uv",
            "run",
            "kakuro",
            "generate",
            "--width",
            "7",
            "--height",
            "7",
            "--difficulty",
            "easy",
            "--seed",
            "1",
            "--output-dir",
            str(tmp_path),
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr

    pdfs = sorted(tmp_path.glob("*.pdf"))
    assert len(pdfs) == 2
    for pdf in pdfs:
        assert pdf.stat().st_size > 0


def test_generate_reports_error_for_unknown_difficulty(tmp_path: Path) -> None:
    result = subprocess.run(
        [
            "uv",
            "run",
            "kakuro",
            "generate",
            "--width",
            "7",
            "--height",
            "7",
            "--difficulty",
            "impossible",
            "--output-dir",
            str(tmp_path),
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode != 0


def test_generate_no_verify_skips_uniqueness_check_and_is_fast(tmp_path: Path) -> None:
    result = subprocess.run(
        [
            "uv",
            "run",
            "kakuro",
            "generate",
            "--width",
            "13",
            "--height",
            "21",
            "--difficulty",
            "medium",
            "--seed",
            "1",
            "--no-verify",
            "--output-dir",
            str(tmp_path),
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )

    assert result.returncode == 0, result.stderr
    assert "NOT guaranteed to have a unique solution" in result.stderr

    pdfs = sorted(tmp_path.glob("*.pdf"))
    assert len(pdfs) == 2
    for pdf in pdfs:
        assert pdf.stat().st_size > 0


def test_cheatsheet_writes_pdf_in_current_directory(tmp_path: Path) -> None:
    result = subprocess.run(
        ["uv", "run", "--project", str(REPO_ROOT), "kakuro", "cheatsheet"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr

    output = tmp_path / "kakuro_cheatsheet.pdf"
    assert output.exists()
    assert output.stat().st_size > 0
