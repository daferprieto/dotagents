import sys
import tempfile
import unittest
from pathlib import Path

import pymupdf

from pdfmd.cli import main


def make_pdf(directory: str) -> Path:
    """Two pages: a big title, a numbered section and a small table."""
    path = Path(directory) / "sample.pdf"
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 90), "Report Title", fontsize=22)
    page.insert_text((72, 130), "1. Introduction", fontsize=15)
    page.insert_text((72, 155), "Body text of the introduction.", fontsize=10)
    page.insert_text((72, 300), "Page number here:", fontsize=10)
    doc.save(path)
    doc.close()
    return path


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pdf = make_pdf(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args: str) -> int:
        import contextlib
        import io

        self.stdout = io.StringIO()
        self.stderr = io.StringIO()
        with contextlib.redirect_stdout(self.stdout), contextlib.redirect_stderr(self.stderr):
            return main(list(args))

    def test_stdout_is_markdown(self):
        self.assertEqual(self.run_cli(str(self.pdf)), 0)
        out = self.stdout.getvalue()
        self.assertIn("# Report Title", out)
        self.assertTrue(out.endswith("\n"))

    def test_output_file_keeps_stdout_clean(self):
        target = Path(self.tmp.name) / "out.md"
        self.assertEqual(self.run_cli(str(self.pdf), "-o", str(target)), 0)
        self.assertEqual(self.stdout.getvalue(), "")
        self.assertIn("# Report Title", target.read_text(encoding="utf-8"))

    def test_pages_limit(self):
        self.assertEqual(self.run_cli(str(self.pdf), "--pages", "1"), 0)
        self.assertIn("# Report Title", self.stdout.getvalue())

    def test_bad_page_range_fails(self):
        self.assertEqual(self.run_cli(str(self.pdf), "--pages", "9"), 1)
        self.assertIn("does not exist", self.stderr.getvalue())

    def test_missing_file_fails(self):
        self.assertEqual(self.run_cli("/nope/missing.pdf"), 1)
        self.assertIn("no such file", self.stderr.getvalue())

    def test_verbose_reports_on_stderr(self):
        self.assertEqual(self.run_cli(str(self.pdf), "-v"), 0)
        self.assertIn("headings", self.stderr.getvalue())
        self.assertNotIn("headings", self.stdout.getvalue())

    def test_stdin_filter(self):
        data = self.pdf.read_bytes()
        import io

        self.stdout = io.StringIO()
        self.stderr = io.StringIO()
        real_stdin = sys.stdin
        sys.stdin = type("FakeStdin", (), {"buffer": io.BytesIO(data)})()
        try:
            import contextlib

            with contextlib.redirect_stdout(self.stdout), contextlib.redirect_stderr(self.stderr):
                code = main(["-"])
        finally:
            sys.stdin = real_stdin
        self.assertEqual(code, 0)
        self.assertIn("# Report Title", self.stdout.getvalue())

    def test_no_clean_keeps_raw_output(self):
        self.assertEqual(self.run_cli(str(self.pdf), "--no-clean"), 0)
        self.assertNotEqual(self.stdout.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
