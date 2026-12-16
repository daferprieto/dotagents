import io
import contextlib
import shutil
import tempfile
import unittest
from pathlib import Path

import pymupdf

from pdfmd.cli import main
from pdfmd.extract import (
    PdfError,
    available_languages,
    resolve_languages,
    tessdata,
)


def make_scanned_pdf(directory: str) -> Path:
    """A page of text rendered as an image: no text layer, OCR needed."""
    source = pymupdf.open()
    page = source.new_page(width=595, height=842)
    for line in range(8):
        page.insert_text((60, 80 + line * 30), f"Line number {line + 1} of the scanned page", fontsize=12)
    pixmap = page.get_pixmap(dpi=200)
    source.close()

    path = Path(directory) / "scanned.pdf"
    doc = pymupdf.open()
    target = doc.new_page(width=595, height=842)
    target.insert_image(pymupdf.Rect(0, 0, 595, 842), stream=pixmap.tobytes("png"))
    doc.save(path)
    doc.close()
    return path


def make_mixed_pdf(directory: str) -> Path:
    """Page one has a text layer, page two is only an image."""
    source = pymupdf.open()
    page = source.new_page(width=595, height=842)
    for line in range(8):
        page.insert_text((60, 80 + line * 30), f"Line number {line + 1} of the scanned page", fontsize=12)
    pixmap = page.get_pixmap(dpi=200)
    source.close()

    path = Path(directory) / "mixed.pdf"
    doc = pymupdf.open()
    first = doc.new_page()
    first.insert_text((72, 90), "Typed page", fontsize=20)
    for line in range(3):
        first.insert_text((72, 130 + line * 18), f"Body line {line + 1} of the typed page.", fontsize=10)
    second = doc.new_page(width=595, height=842)
    second.insert_image(pymupdf.Rect(0, 0, 595, 842), stream=pixmap.tobytes("png"))
    doc.save(path)
    doc.close()
    return path


class Cli:
    def run_cli(self, *args: str) -> int:
        self.stdout = io.StringIO()
        self.stderr = io.StringIO()
        with contextlib.redirect_stdout(self.stdout), contextlib.redirect_stderr(self.stderr):
            return main(list(args))


class LanguageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        for language in ("eng", "spa"):
            (self.dir / f"{language}.traineddata").write_bytes(b"")

    def tearDown(self):
        self.tmp.cleanup()

    def test_installed_languages_are_listed(self):
        self.assertEqual(available_languages(self.dir), ["eng", "spa"])

    def test_missing_directory_has_no_languages(self):
        self.assertEqual(available_languages(self.dir / "nope"), [])

    def test_valid_combination_is_kept(self):
        self.assertEqual(resolve_languages("spa+eng", self.dir), "spa+eng")

    def test_unknown_language_names_the_fix(self):
        with self.assertRaises(PdfError) as raised:
            resolve_languages("deu", self.dir)
        self.assertIn("deu", str(raised.exception))
        self.assertIn("install its tesseract data package", str(raised.exception))

    def test_absent_tessdata_is_reported(self):
        with self.assertRaises(PdfError) as raised:
            resolve_languages("eng", self.dir / "nope")
        self.assertIn("TESSDATA_PREFIX", str(raised.exception))

    def test_empty_spec_is_rejected(self):
        with self.assertRaises(PdfError):
            resolve_languages("+", self.dir)


INSTALLED = available_languages(tessdata())
NEEDS_ENG = unittest.skipUnless(
    shutil.which("tesseract") and "eng" in INSTALLED,
    "tesseract with English data not installed",
)


class MissingLanguageTest(unittest.TestCase, Cli):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pdf = make_mixed_pdf(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_text_page_converts_when_language_is_missing(self):
        self.assertEqual(self.run_cli(str(self.pdf), "--lang", "deu"), 0)
        self.assertIn("# Typed page", self.stdout.getvalue())

    def test_unread_page_is_reported(self):
        self.assertEqual(self.run_cli(str(self.pdf), "--lang", "deu"), 0)
        self.assertIn("1 page(s) without text left unread", self.stderr.getvalue())


@NEEDS_ENG
class OcrTest(unittest.TestCase, Cli):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pdf = make_scanned_pdf(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_scanned_page_is_read(self):
        self.assertEqual(self.run_cli(str(self.pdf), "--lang", "eng"), 0)
        self.assertIn("Line number 1", self.stdout.getvalue())

    def test_progress_goes_to_stderr(self):
        self.assertEqual(self.run_cli(str(self.pdf), "--lang", "eng"), 0)
        self.assertIn("OCR on 1/1 pages", self.stderr.getvalue())
        self.assertNotIn("OCR on", self.stdout.getvalue())

    def test_extractor_messages_do_not_reach_stdout(self):
        self.assertEqual(self.run_cli(str(self.pdf), "--lang", "eng"), 0)
        self.assertNotIn("Document parser messages", self.stdout.getvalue())

    def test_no_ocr_keeps_the_old_failure(self):
        self.assertEqual(self.run_cli(str(self.pdf), "--no-ocr"), 1)
        self.assertIn("no text layer", self.stderr.getvalue())

    def test_missing_language_fails_before_converting(self):
        self.assertEqual(self.run_cli(str(self.pdf), "--lang", "deu"), 1)
        self.assertIn("OCR language not installed: deu", self.stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
