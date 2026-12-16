"""Normalize the Markdown produced by extract.py.

Rules, each one earned from a real defect (see references/formato.md):
  1. trailing whitespace and stacked blank lines
  2. bold wrapping a whole heading
  3. numbered list items promoted to headings
  4. heading level derived from the numbering (1., 1.1., A.)
  5. single spaces inside prose, list indentation preserved
  6. accents printed before their letter (`´Indice`) folded onto it
  7. empty emphasis markers (`** **`) removed
  8. text OCR'd from pictures (`<!-- Start of picture text -->`) dropped
  9. `<br>` and HTML comments removed
 10. ligatures (`ﬁ`, `ﬂ`, `ﬀ`) folded into their letters
"""

from __future__ import annotations

import re
import unicodedata

HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
EMPHASIS_WRAPPED = re.compile(r"^(\*\*|__)(.+)\1$")
NUMBERED = re.compile(r"^(\d+)((?:\.\d+)*)\.?\s")
LETTERED = re.compile(r"^[A-Z]\.\s")
BOLD_TITLE = re.compile(r"^\d+\.\s+\*\*[^*]+\*\*:?$")
LIST_ITEM = re.compile(r"^\s*([-*+]|\d+\.)\s")
BARE_HEADING = re.compile(r"^#{1,6}\s*$")
DIACRITIC_BEFORE_LETTER = re.compile(r"([\u00b4\u00a8\u02dc])([A-Za-z\u00c0-\u017f])")
ASCII_TILDE = re.compile(r"(?<!~)~(?![~])([A-Za-z\u00c0-\u017f])")
EMPTY_EMPHASIS = re.compile(r"(\*\*|__)[^\S\n]*(\*\*|__)")
PICTURE_START = re.compile(r"<!--\s*start of (?:picture|image) text\s*-->", re.I)
PICTURE_END = re.compile(r"<!--\s*end of (?:picture|image) text\s*-->", re.I)
HTML_COMMENT = re.compile(r"<!--.*?-->")
HTML_BREAK = re.compile(r"<br\s*/?>", re.I)
LIGATURES = {"\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl", "\ufb03": "ffi", "\ufb04": "ffl", "\ufb05": "st", "\ufb06": "st"}
COMBINING = {"\u00b4": "\u0301", "\u00a8": "\u0308", "\u02dc": "\u0303"}
TILDE = "\u0303"


def _is_table(line: str) -> bool:
    return line.lstrip().startswith("|")


def _fix_headings(lines: list[str]) -> list[str]:
    parsed: list[tuple[int, str] | None] = []
    for line in lines:
        if BARE_HEADING.match(line):
            parsed.append((0, ""))
            continue
        match = HEADING.match(line)
        if not match:
            parsed.append(None)
            continue
        text = match.group(2)
        wrapped = EMPHASIS_WRAPPED.match(text)
        if wrapped:
            text = wrapped.group(2).strip()
        parsed.append((len(match.group(1)), text))

    texts = [item[1] for item in parsed if item]
    has_title = bool(texts) and not NUMBERED.match(texts[0]) and not LETTERED.match(texts[0])
    section_level = 2 if has_title else 1

    out: list[str] = []
    for line, heading in zip(lines, parsed):
        if heading is None:
            out.append(line)
            continue
        level, text = heading
        if not text:
            continue
        if BOLD_TITLE.match(text):
            out.append(text)
            continue
        numbered = NUMBERED.match(text)
        if numbered:
            depth = len(re.findall(r"\.\d+", numbered.group(0)))
            level = min(section_level + depth, 6)
        elif LETTERED.match(text):
            level = min(section_level + 1, 6)
        out.append(f"{'#' * level} {text}")
    return out


def _drop_picture_text(lines: list[str]) -> list[str]:
    """Pictures inside a PDF are OCR'd too; their text is noise for the reader."""
    out: list[str] = []
    inside = False
    for line in lines:
        if PICTURE_START.search(line):
            inside = True
            continue
        if PICTURE_END.search(line):
            inside = False
            continue
        if not inside:
            out.append(line)
    return out


def _drop_html(lines: list[str]) -> list[str]:
    out: list[str] = []
    fenced = False
    for line in lines:
        if line.lstrip().startswith("```"):
            fenced = not fenced
            out.append(line)
            continue
        if not fenced:
            line = HTML_BREAK.sub(" ", line)
            line = HTML_COMMENT.sub("", line)
        out.append(line)
    return out


def _fix_diacritics(lines: list[str]) -> list[str]:
    """Type1 Computer Modern PDFs put the accent before its letter: 'Introducci´on'."""
    out: list[str] = []
    fenced = False
    for line in lines:
        if line.lstrip().startswith("```"):
            fenced = not fenced
            out.append(line)
            continue
        if not fenced:
            line = DIACRITIC_BEFORE_LETTER.sub(
                lambda match: unicodedata.normalize("NFC", match.group(2) + COMBINING[match.group(1)]),
                line,
            )
            line = ASCII_TILDE.sub(lambda match: unicodedata.normalize("NFC", match.group(1) + TILDE), line)
            line = line.translate(str.maketrans(LIGATURES))
        out.append(unicodedata.normalize("NFC", line))
    return out


def _drop_empty_emphasis(lines: list[str]) -> list[str]:
    out: list[str] = []
    fenced = False
    for line in lines:
        if line.lstrip().startswith("```"):
            fenced = not fenced
            out.append(line)
            continue
        out.append(line if fenced else EMPTY_EMPHASIS.sub("", line))
    return out


def _collapse_spaces(lines: list[str]) -> list[str]:
    out: list[str] = []
    fenced = False
    for line in lines:
        if line.lstrip().startswith("```"):
            fenced = not fenced
            out.append(line)
            continue
        if fenced or _is_table(line) or line.startswith("    "):
            out.append(line)
            continue
        indent = line[: len(line) - len(line.lstrip())]
        body = re.sub(r"[^\S\n]{2,}", " ", line.strip())
        keeps_indent = LIST_ITEM.match(line) and len(indent) <= 3
        out.append((indent if keeps_indent else "") + body)
    return out


def _squeeze_blanks(lines: list[str]) -> list[str]:
    """At most one blank line, always around headings and tables."""
    out: list[str] = []
    pending = False
    for line in lines:
        if not line.strip():
            pending = True
            continue
        prev = out[-1] if out else ""
        heading = line.startswith("#")
        table_edge = _is_table(line) != _is_table(prev) if prev else False
        if prev and (pending or heading or prev.startswith("#") or table_edge):
            out.append("")
        out.append(line)
        pending = False
    return out


def clean(md: str) -> str:
    """Normalize Markdown. Idempotent: clean(clean(x)) == clean(x)."""
    lines = [line.rstrip() for line in md.splitlines()]
    lines = _drop_picture_text(lines)
    lines = _drop_html(lines)
    lines = _fix_diacritics(lines)
    lines = _drop_empty_emphasis(lines)
    lines = _fix_headings(lines)
    lines = _collapse_spaces(lines)
    lines = _squeeze_blanks(lines)
    return "\n".join(lines).strip("\n") + "\n"
