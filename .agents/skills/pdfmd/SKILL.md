---
name: pdfmd
description: >-
  Converts PDF files to Markdown keeping headings, paragraphs, lists and tables,
  and dropping images. Reads pages without a text layer with Tesseract OCR. Use it
  when the user asks to "convert this PDF to markdown", "pass the pdf to md",
  "pasar este PDF a markdown", "convertir el pdf a md", extract text from a PDF,
  digitize a scanned book, or add a PDF to a repository as documentation.
  No image extraction, no formula handling.
---

# pdfmd

One job: turn a PDF into a readable `.md`. Text becomes Markdown; images are
dropped.

## Contract

- Text is extracted with `pymupdf`/`pymupdf4llm`, read with Tesseract on pages
  that have no text layer, and normalized by `pdfmd.clean`.
- Never invent the content of a PDF you could not read. If conversion fails,
  report the error verbatim.
- Never edit the input PDF. Output is a separate `.md`.
- Do not promise images, formulas or code blocks: they are not in this version.

## Step 0 — Environment (once per clone, idempotent)

Check that `.venv/bin/pdfmd` exists at the skill root. If not:

```console
$ make setup
```

That runs `uv sync`: it downloads a private CPython 3.12 and `pymupdf` (~260 MB)
the first time, then takes milliseconds. Without `uv`, the target fails and says
how to install it (`sudo pacman -S uv` on Arch/Artix, or the astral.sh script).

OCR also needs Tesseract and its language data, outside the venv:

```console
$ tesseract --list-langs          # expect eng, osd, spa
$ sudo pacman -S tesseract tesseract-data-spa    # Arch/Artix
$ sudo apt install tesseract-ocr tesseract-ocr-spa   # Debian/Ubuntu
```

The default `--lang spa+eng` needs both `spa` and `eng`.

## Step 1 — Convert

```console
$ .venv/bin/pdfmd document.pdf > document.md
$ .venv/bin/pdfmd document.pdf -o out.md
$ .venv/bin/pdfmd --pages 1-5 document.pdf > part.md
$ .venv/bin/pdfmd - < document.pdf
$ .venv/bin/pdfmd scanned.pdf --lang spa    # scanned book, Spanish
$ .venv/bin/pdfmd scanned.pdf --no-ocr      # fail instead of reading images
```

Markdown goes to stdout, diagnostics to stderr. With `-v` you get
`2 tables, 8 headings, 3444 bytes` on stderr.

A scanned book takes seconds per page (~5 s here): check `--pages` first, and
warn the user before converting hundreds of pages.

## Step 2 — Verify

```console
$ .venv/bin/mdlint document.md
```

Silent and exit 0 means the output is well formed. Otherwise it prints one line
per problem and exits 1. Report the problems; do not hand-patch around them
silently.

OCR gives no font sizes, so pages read by Tesseract produce no headings: `no
headings at all` and `table missing GFM separator row` are expected there. Report
them and leave the text as it came; do not invent `#` levels or table pipes.

## Step 3 — Report

```text
document.pdf -> document.md | 4 pages | 3 tables | 20 headings | 6807 bytes
mdlint: clean
not supported: images, formulas, code
```

## Rules applied

Detail and examples in `references/formato.md`.

1. One heading per line, `#`..`######`, never bold-wrapped.
2. Level from the numbering: `1.` is a section, `1.1.` a subsection, `A.` a
   subsection of the last section.
3. If the PDF has a document title, numbered sections move down to `##`.
4. `1. **Source Code:**` stays a list item, not a heading.
5. At most one blank line, always around headings and tables.
6. No trailing whitespace, no double spaces.
7. Accents printed before their letter (`Introducci´on`) are folded onto it
   (`Introducción`); empty emphasis pairs are dropped.

## When it fails

| Symptom | Cause | Action |
|---|---|---|
| `pdfmd: no text layer ... OCR is off (--no-ocr)` | scanned PDF, OCR disabled | rerun without `--no-ocr` |
| `pdfmd: OCR language not installed: spa` | Tesseract data missing | install `tesseract-data-spa`; do not switch the language silently |
| `pdfmd: no text extracted` | blank pages or nothing recognisable | report it; do not write an empty `.md` |
| `pdfmd: OCR needs Tesseract language data` | no Tesseract at all | install `tesseract` |
| `pdfmd: encrypted PDF` | password | ask for an unlocked PDF |
| `pdfmd: bad page range` | typo | fix the range |
| `mdlint` reports inconsistent columns | merged or multi-line cells | document it, never invent cells |
| `make setup` fails on `uv` | missing tool | install `uv` |

## Scope discipline

If the user asks for images or formulas, say it is not supported yet and what
the current output does instead. Do not silently add dependencies or
post-processing for it. OCR is supported, but only through Tesseract and only for
pages without a text layer: do not add another engine on your own.
