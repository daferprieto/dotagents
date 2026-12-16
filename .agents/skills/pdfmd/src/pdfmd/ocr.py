"""Read pages without a text layer with Tesseract, as paragraphs.

pymupdf4llm's layout model flattens OCR text into long lines and loses the
reading order, so scanned documents take this path instead: Tesseract returns
blocks, each block is one paragraph, and blocks that continue a sentence are
merged back together.
"""

from __future__ import annotations

import re

import pymupdf

OCR_DPI = 300

PAGE_NUMBER = re.compile(r"^[\divxlcdm\s.\-]+$", re.I)
LEADING_MARKS = re.compile(r"^[>»«\-—–|]+\s*")
TERMINAL = (".", "!", "?", ":", ";", "»", '"', "”")
HEADING_RATIO = 1.25
BIG_HEADING_RATIO = 1.75


def _line_text(line: dict) -> str:
    return " ".join(span["text"].strip() for span in line["spans"]).strip()


def _block_text(block: dict) -> tuple[str, float]:
    """Join the lines of a block; a line ending in '-' continues the word."""
    lines = [_line_text(line) for line in block["lines"]]
    lines = [line for line in lines if line]
    text = ""
    for line in lines:
        if text.endswith("-"):
            text = text[:-1] + line
        else:
            text = f"{text} {line}".strip()
    size = max(
        (span["size"] for line in block["lines"] for span in line["spans"]),
        default=0.0,
    )
    return text, size


def _usable(text: str) -> bool:
    """Drop page numbers and blocks with nothing readable left."""
    return sum(1 for character in text if character.isalpha()) >= 3 and not PAGE_NUMBER.match(text)


def _continues(previous: str, text: str) -> bool:
    if previous.endswith(TERMINAL):
        return False
    return text[:1].islower() or previous.endswith((",", "-", "("))


def _median(values: list[float]) -> float:
    ordered = sorted(value for value in values if value)
    return ordered[len(ordered) // 2] if ordered else 0.0


def paragraphs(page: pymupdf.Page, language: str, dpi: int = OCR_DPI) -> list[tuple[str, float]]:
    """(text, font size) per block, in Tesseract's reading order."""
    textpage = page.get_textpage_ocr(language=language, dpi=dpi, full=True)
    return [
        _block_text(block)
        for block in textpage.extractDICT()["blocks"]
        if block.get("type") == 0
    ]


def markdown(doc: pymupdf.Document, pages: list[int], language: str, dpi: int = OCR_DPI) -> str:
    """Whole document as Markdown paragraphs, joining sentences split across blocks."""
    out: list[str] = []
    for number in pages:
        blocks = [(LEADING_MARKS.sub("", text).strip(), size) for text, size in paragraphs(doc[number], language, dpi)]
        reference = _median([size for text, size in blocks if _usable(text)])
        for text, size in blocks:
            if not _usable(text):
                continue
            heading = (
                reference
                and size >= reference * HEADING_RATIO
                and len(text) <= 120
                and not text.endswith(".")
            )
            if heading:
                level = "#" if size >= reference * BIG_HEADING_RATIO else "##"
                out.append(f"{level} {text}")
            elif out and not out[-1].startswith("#") and _continues(out[-1], text):
                out[-1] = f"{out[-1]} {text}"
            else:
                out.append(text)
    return "\n\n".join(out) + "\n"
