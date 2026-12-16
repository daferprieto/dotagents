"""Extract text from a PDF as Markdown.

One job: turn a PDF into Markdown. No cleanup, no I/O decisions; see clean.py.
Pages without a text layer are read with Tesseract when OCR is enabled.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pymupdf
import pymupdf4llm

from . import ocr

DEFAULT_LANGUAGES = "spa+eng"


class PdfError(Exception):
    """The input is not a PDF we can convert."""


def parse_pages(spec: str, total: int) -> list[int]:
    """'1-3,5' -> [0, 1, 2, 4], zero-indexed. Raises on bad ranges."""
    pages: list[int] = []
    for chunk in spec.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        try:
            if "-" in chunk:
                first, last = (int(part) for part in chunk.split("-", 1))
            else:
                first = last = int(chunk)
        except ValueError:
            raise PdfError(f"bad page range: {chunk!r}") from None
        if first < 1 or last < first:
            raise PdfError(f"bad page range: {chunk!r}")
        pages.extend(range(first, last + 1))
    outside = [page for page in pages if page > total]
    if outside:
        raise PdfError(f"page {outside[0]} does not exist: PDF has {total}")
    return sorted({page - 1 for page in pages})


def tessdata(directory: Path | None = None) -> Path | None:
    """Directory holding <lang>.traineddata, or None if Tesseract is absent."""
    if directory is not None:
        return directory if directory.is_dir() else None
    try:
        found = pymupdf.get_tessdata()
    except Exception:  # no Tesseract installation to inspect
        return None
    return Path(found) if found else None


def available_languages(directory: Path | None) -> list[str]:
    """Languages whose traineddata file is installed."""
    if directory is None:
        return []
    return sorted(path.stem for path in directory.glob("*.traineddata"))


def resolve_languages(spec: str, directory: Path | None) -> str:
    """'spa+eng' once every language in it is known to be installed.

    Asking Tesseract for a language whose traineddata is missing makes it fail
    with an empty page instead of an error, so it is checked up front.
    """
    wanted = [part.strip() for part in spec.split("+") if part.strip()]
    installed = available_languages(directory)
    if not wanted:
        raise PdfError("empty OCR language list")
    if not installed:
        raise PdfError(
            "OCR needs Tesseract language data: install tesseract or set TESSDATA_PREFIX"
        )
    missing = [language for language in wanted if language not in installed]
    if missing:
        raise PdfError(
            f"OCR language not installed: {missing[0]} "
            f"(installed: {', '.join(installed)}); install its tesseract data package"
        )
    return "+".join(wanted)


def _blank_pages(doc: pymupdf.Document, selected: list[int]) -> list[int]:
    return [page for page in selected if not doc[page].get_text("text").strip()]


def _to_markdown(
    doc: pymupdf.Document,
    pages: str | None,
    languages: str,
    ocr_enabled: bool,
) -> str:
    if doc.needs_pass:
        raise PdfError("encrypted PDF: passwords are not supported")
    if doc.page_count == 0:
        raise PdfError("empty PDF: no pages")
    wanted = parse_pages(pages, doc.page_count) if pages else None
    selected = list(wanted if wanted is not None else range(doc.page_count))
    blank = _blank_pages(doc, selected)

    language = "eng"
    use_ocr = ocr_enabled and bool(blank)
    if use_ocr:
        try:
            language = resolve_languages(languages, tessdata())
        except PdfError as exc:
            if len(blank) == len(selected):
                raise
            # Text is still available: OCR is an improvement here, not a need.
            print(
                f"pdfmd: {len(blank)} page(s) without text left unread: {exc}",
                file=sys.stderr,
            )
            use_ocr = False
        else:
            print(
                f"pdfmd: OCR on {len(blank)}/{len(selected)} pages ({language})",
                file=sys.stderr,
            )
    elif not ocr_enabled and len(blank) == len(selected):
        raise PdfError(
            "no text layer: scanned or image-only PDF; OCR is off (--no-ocr)"
        )

    pymupdf.set_messages(stream=sys.stderr)  # the extractor talks on stdout by default
    if use_ocr and len(blank) == len(selected):
        # Nothing to extract: the layout model would interleave columns, so the
        # blocks Tesseract returns are assembled into paragraphs instead.
        markdown = ocr.markdown(doc, selected, language)
    else:
        markdown = pymupdf4llm.to_markdown(
            doc,
            pages=wanted,
            use_ocr=use_ocr,
            ocr_language=language,
            ocr_dpi=ocr.OCR_DPI,
            header=False,
            footer=False,
        )
    if not markdown.strip():
        raise PdfError("no text extracted: pages are blank or OCR found nothing")
    return markdown


def from_path(
    path: Path,
    pages: str | None = None,
    languages: str = DEFAULT_LANGUAGES,
    ocr_enabled: bool = True,
) -> str:
    try:
        doc = pymupdf.open(path)
    except Exception as exc:  # pymupdf raises FileDataError and friends
        raise PdfError(f"cannot open {path.name}: {exc}") from exc
    try:
        return _to_markdown(doc, pages, languages, ocr_enabled)
    finally:
        doc.close()


def from_bytes(
    data: bytes,
    pages: str | None = None,
    languages: str = DEFAULT_LANGUAGES,
    ocr_enabled: bool = True,
) -> str:
    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise PdfError(f"cannot read PDF from stdin: {exc}") from exc
    try:
        return _to_markdown(doc, pages, languages, ocr_enabled)
    finally:
        doc.close()
