"""PDF handling with PyMuPDF (fitz).

For each page: if it already carries a usable embedded text layer we use it
directly (free, instant). Otherwise we rasterise the page to a PNG so it can be
sent to Claude vision (covers scanned pages and handwriting).
"""
from __future__ import annotations

from dataclasses import dataclass

import fitz  # PyMuPDF

# Minimum characters of embedded text for a page to count as "has a text layer".
# Scanned pages typically return little or no extractable text.
_TEXT_THRESHOLD = 20
# Render DPI for the vision fallback. 200 balances legibility vs. payload size.
_RENDER_DPI = 200


@dataclass
class PdfPage:
    index: int  # 0-based page number
    text: str | None  # set when an embedded text layer was used
    image_png: bytes | None  # set when the page was rasterised for vision OCR

    @property
    def needs_ocr(self) -> bool:
        return self.image_png is not None


def split_pdf(data: bytes) -> list[PdfPage]:
    """Return per-page results: either embedded text or a PNG to OCR."""
    pages: list[PdfPage] = []
    with fitz.open(stream=data, filetype="pdf") as doc:
        for i, page in enumerate(doc):
            text = page.get_text().strip()
            if len(text) >= _TEXT_THRESHOLD:
                pages.append(PdfPage(index=i, text=text, image_png=None))
            else:
                pix = page.get_pixmap(dpi=_RENDER_DPI)
                pages.append(
                    PdfPage(index=i, text=None, image_png=pix.tobytes("png"))
                )
    return pages
