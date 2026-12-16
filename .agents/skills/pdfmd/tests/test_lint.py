import unittest

from pdfmd.lint import check

GOOD = """# Title

## 1. Section

Body text.

|a|b|
|---|---|
|1|2|
"""


class LintTest(unittest.TestCase):
    def test_good_document_passes(self):
        self.assertEqual(check(GOOD), [])

    def test_trailing_whitespace(self):
        self.assertTrue(any("trailing" in p for p in check(GOOD.replace("Body text.", "Body text. "))))

    def test_bold_wrapping_heading(self):
        self.assertTrue(any("bold wrapping" in p for p in check("# **Title**\n")))

    def test_list_item_promoted(self):
        self.assertTrue(any("promoted" in p for p in check("# 1. **Source:**\n")))

    def test_stray_page_number(self):
        self.assertTrue(any("stray page number" in p for p in check(GOOD + "\n12\n")))

    def test_images_are_flagged(self):
        self.assertTrue(any("images" in p for p in check(GOOD + "\n![x](y.png)\n")))

    def test_broken_table(self):
        broken = "|a|b|\n|1|2|3|\n"
        self.assertTrue(any("inconsistent" in p for p in check(broken)))

    def test_empty_document(self):
        self.assertEqual(check("   \n\n"), ["empty document"])


if __name__ == "__main__":
    unittest.main()
