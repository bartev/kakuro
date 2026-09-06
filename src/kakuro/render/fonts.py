"""Register the bundled Inter font with ReportLab.

Inter is chosen over the built-in Helvetica for legibility of small clue
digits (Inter's 18pt optical-size instance is designed for small text,
with clearer digit shapes than Helvetica at 8-11pt).
"""

from pathlib import Path

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

_FONTS_DIR = Path(__file__).parent / "fonts"

REGULAR = "Inter"
BOLD = "Inter-Bold"

pdfmetrics.registerFont(TTFont(REGULAR, str(_FONTS_DIR / "Inter-Regular.ttf")))
pdfmetrics.registerFont(TTFont(BOLD, str(_FONTS_DIR / "Inter-Bold.ttf")))
