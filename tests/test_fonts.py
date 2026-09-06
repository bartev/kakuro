"""Tests for Inter font registration."""

from reportlab.pdfbase import pdfmetrics

from kakuro.render.fonts import BOLD, REGULAR


def test_regular_and_bold_fonts_are_registered() -> None:
    assert pdfmetrics.getFont(REGULAR) is not None
    assert pdfmetrics.getFont(BOLD) is not None
