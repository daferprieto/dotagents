import unittest

from pdfmd.clean import clean


class HeadingTest(unittest.TestCase):
    def test_bold_is_removed_from_whole_heading(self):
        self.assertEqual(clean("# **1. Data**\n"), "# 1. Data\n")

    def test_partial_bold_survives(self):
        self.assertEqual(clean("# 1. **Data** now\n"), "# 1. **Data** now\n")

    def test_bold_list_item_is_not_a_heading(self):
        self.assertEqual(clean("# 1. **Source Code:**\n"), "1. **Source Code:**\n")

    def test_sections_drop_below_document_title(self):
        md = "# Title\n\n# **1. Intro**\n\n## **1.1 Detail**\n"
        self.assertEqual(clean(md), "# Title\n\n## 1. Intro\n\n### 1.1 Detail\n")

    def test_sections_stay_top_level_without_title(self):
        md = "# **1. Intro**\n\n# **2. Next**\n"
        self.assertEqual(clean(md), "# 1. Intro\n\n# 2. Next\n")

    def test_lettered_item_nests_under_last_section(self):
        md = "# **1. Intro**\n\n# **A. Part**\n"
        self.assertEqual(clean(md), "# 1. Intro\n\n## A. Part\n")

    def test_empty_heading_is_dropped(self):
        self.assertEqual(clean("text\n\n##\n\nmore\n"), "text\n\nmore\n")


class WhitespaceTest(unittest.TestCase):
    def test_trailing_whitespace(self):
        self.assertEqual(clean("text   \n"), "text\n")

    def test_stacked_blank_lines(self):
        self.assertEqual(clean("a\n\n\n\nb\n"), "a\n\nb\n")

    def test_double_spaces_inside_prose(self):
        self.assertEqual(clean("the  student\n"), "the student\n")

    def test_blank_line_around_heading(self):
        self.assertEqual(clean("a\n# B\ntext\n"), "a\n\n# B\n\ntext\n")

    def test_table_keeps_internal_spacing(self):
        md = "|a  b|c|\n|---|---|\n|1|2|\n"
        self.assertIn("|a  b|c|", clean(md))

    def test_list_indentation_is_preserved(self):
        self.assertEqual(clean("1. one\n   - nested\n"), "1. one\n   - nested\n")

    def test_fenced_code_is_untouched(self):
        md = "```\na  b\n```\n"
        self.assertEqual(clean(md), md)


class DiacriticTest(unittest.TestCase):
    def test_accent_before_letter_is_folded(self):
        self.assertEqual(clean("# ´Indice general\n"), "# Índice general\n")

    def test_umlaut_and_tilde(self):
        self.assertEqual(clean("ping¨uino y ma~nana\n"), "pingüino y mañana\n")

    def test_accent_already_correct_is_untouched(self):
        self.assertEqual(clean("Introducción\n"), "Introducción\n")

    def test_decomposed_text_is_composed(self):
        self.assertEqual(clean("Introduccio\u0301n\n"), "Introducción\n")

    def test_fenced_code_is_untouched(self):
        md = "```\n´Indice\n```\n"
        self.assertEqual(clean(md), md)

    def test_empty_emphasis_is_removed(self):
        self.assertEqual(clean("1** **_|_ title\n"), "1_|_ title\n")

    def test_strikethrough_survives(self):
        self.assertEqual(clean("~~gone~~ and ma~nana\n"), "~~gone~~ and mañana\n")

    def test_approximate_tilde_survives(self):
        self.assertEqual(clean("about ~5 kg\n"), "about ~5 kg\n")

    def test_real_emphasis_survives(self):
        self.assertEqual(clean("a **bold** word\n"), "a **bold** word\n")


class IdempotencyTest(unittest.TestCase):
    def test_clean_twice(self):
        md = "# T\n\n\n# **1. A**\n\nthe  student   \n\n|a|b|\n|---|---|\n|1|2|\n"
        once = clean(md)
        self.assertEqual(clean(once), once)


if __name__ == "__main__":
    unittest.main()
