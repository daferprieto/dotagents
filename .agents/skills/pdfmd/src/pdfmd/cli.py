"""pdfmd: PDF to Markdown on stdout. Filters, nothing else."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .clean import clean
from .extract import DEFAULT_LANGUAGES, PdfError, from_bytes, from_path


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="pdfmd",
        description="Convert a PDF to Markdown: headings, lists, tables. Images are dropped.",
        epilog="With no FILE, or FILE '-', read the PDF from stdin.",
    )
    parser.add_argument("pdf", nargs="?", default="-", metavar="PDF", help="input PDF, or - for stdin")
    parser.add_argument("-o", "--output", type=Path, metavar="FILE", help="write to FILE instead of stdout")
    parser.add_argument("--pages", metavar="SPEC", help="pages to convert, 1-indexed: 3, 1-4, 1,3-5")
    parser.add_argument("--lang", default=DEFAULT_LANGUAGES, metavar="LANGS", help="OCR languages, + separated: spa+eng")
    parser.add_argument("--no-ocr", action="store_true", help="do not read pages without a text layer")
    parser.add_argument("--no-clean", action="store_true", help="keep the extractor output untouched")
    parser.add_argument("-v", "--verbose", action="store_true", help="report stats on stderr")
    parser.add_argument("--version", action="version", version=f"pdfmd {__version__}")
    return parser.parse_args(argv)


def _stats(md: str) -> str:
    headings = sum(1 for line in md.splitlines() if line.startswith("#"))
    tables = 0
    inside = False
    for line in md.splitlines():
        row = line.lstrip().startswith("|")
        if row and not inside:
            tables += 1
        inside = row
    return f"{tables} tables, {headings} headings, {len(md)} bytes"


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    try:
        ocr = not args.no_ocr
        if args.pdf == "-":
            md = from_bytes(sys.stdin.buffer.read(), args.pages, args.lang, ocr)
        else:
            path = Path(args.pdf)
            if not path.is_file():
                raise PdfError(f"{path}: no such file")
            md = from_path(path, args.pages, args.lang, ocr)
    except PdfError as exc:
        print(f"pdfmd: {exc}", file=sys.stderr)
        return 1

    if not args.no_clean:
        md = clean(md)
    if not md.endswith("\n"):
        md += "\n"

    if args.output:
        try:
            args.output.write_text(md, encoding="utf-8")
        except OSError as exc:
            print(f"pdfmd: {exc}", file=sys.stderr)
            return 1
    else:
        sys.stdout.write(md)

    if args.verbose:
        print(f"pdfmd: {_stats(md)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
