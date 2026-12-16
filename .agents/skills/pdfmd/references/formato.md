# Formatting rules

`pdfmd.clean` applies these rules to whatever the extractor returns. Each one
exists because of a defect observed in real PDFs.

## 1. Whitespace and blank lines

`pymupdf4llm` ends almost every line with a space and leaves two or three blank
lines between blocks.

```markdown
# 2. Objectives

                    <- two blank lines
Text   
```

Rule: `rstrip` every line, at most one blank line between blocks, and always one
around headings and tables (GFM needs the blank line before a table; without it
the table is not rendered).

## 2. Bold wrapping a heading

The extractor marks heading text as bold, so the heading ends up with `**`
inside:

```markdown
# **1. Data**      ->      # 1. Data
```

Rule: when the whole heading text is wrapped in `**` or `__`, drop the wrapper.
Partial bold stays.

## 3. List items promoted to headings

A numbered list item whose text is bold gets detected as a heading, because bold
and headings share a font size:

```markdown
# 1. **Source Code:**              ->      1. **Source Code:**
```

Rule: a heading that starts with `N.`, has **all** the rest in bold and ends with
`:` becomes a list item. The trailing colon is what separates an item from a real
heading (`2. Objectives` has none).

## 4. Heading level from the numbering

The extractor derives levels from font size, which drifts in documents with
`A.`, `B.` items or subtitles:

```markdown
# A. Version 1: CPU Sequential        ->      ## A. Version 1: CPU Sequential
```

| Heading text | Level |
|---|---|
| first unnumbered heading (document title) | `#` |
| `1.` | `#`, or `##` when the document has a title |
| `1.1.` | one level below `1.` |
| `A.` | one level below the last numbered section |
| unnumbered | keep whatever the extractor chose |

## 5. Inner spaces

Double spaces inside a paragraph (`the  student`) collapse to one. Tables, fenced
code and four-space indented lines are left alone. List indentation is preserved
up to three spaces so nesting survives.

## 6. Accents printed before their letter

PDFs built with Type1 Computer Modern (typical LaTeX) emit the accent as its own
glyph *before* the letter it belongs to:

```markdown
# ´Indice general          ->      # Índice general
Introducci´on              ->      Introducción
ma~nana                    ->      mañana
```

Rule: an acute, umlaut or tilde before a letter becomes a combining mark on that
letter, then the line is normalized to NFC. A `~` flanked by other `~` is left
alone, so `~~strikethrough~~` survives; a `~` before a digit is left alone too.

Grave accents (`` `a `` for `à`) are not handled: a backtick before a letter is
far more often broken inline code.

## 7. Empty emphasis markers

The extractor sometimes emits an empty bold pair, which breaks the emphasis
around it:

```markdown
1** **_|_ title           ->      1_|_ title
```

Rule: `**` or `__` with only spaces between them is removed. Non-empty emphasis
is untouched.

## Guarantees

- `clean()` is idempotent: `clean(clean(x)) == clean(x)`.
- It never rewrites content: only whitespace, markers and heading levels.
- It never deletes text. The only lines that can disappear are empty headings.
  Page numbers and running headers are dropped earlier, by the extractor
  (`header=False, footer=False`).
- Text inside fenced code blocks is never touched.
