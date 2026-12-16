# Known limits

What this version does **not** do, with the output actually observed.

## Scanned or image-only PDFs

Pages without a text layer are read with Tesseract, at 300 dpi, only when they
need it: pages that already carry text are never re-OCR'd.

```console
$ pdfmd scanned.pdf --lang spa
pdfmd: OCR on 318/318 pages (spa)
```

The progress line goes to stderr, the Markdown to stdout. What OCR does not fix:

- **Two-column pages.** Text of both columns comes out interleaved, because the
  OCR text layer carries no column geometry. One-page essays read fine; journal
  layouts do not.
- **Language data.** Tesseract needs `<lang>.traineddata`. Asking for a missing
  language would return an empty page instead of an error, so `pdfmd` checks the
  language against the installed data before converting:

  ```console
  $ pdfmd scanned.pdf --lang deu
  pdfmd: OCR language not installed: deu (installed: eng, osd, spa); install its tesseract data package
  $ echo $?
  1
  ```

- **Covers and plates.** A page with no recognisable text yields nothing; if the
  whole selection yields nothing, `pdfmd` fails with `no text extracted` instead
  of writing an empty `.md`.
- **Scanned tables.** They arrive as a one-column table, sometimes without the
  GFM separator row, and `mdlint` reports it. Not repaired: guessing which lines
  are columns would invent structure.

With `--no-ocr` the old failure is kept:

```console
$ pdfmd scanned.pdf --no-ocr
pdfmd: no text layer: scanned or image-only PDF; OCR is off (--no-ocr)
$ echo $?
1
```

## Images

Dropped. No `![...]()`, no files on disk, no placeholder. Surrounding text is kept.

## Merged table cells

`pymupdf_layout` interleaves the text of cells spanning several rows:

```markdown
|Títldlt|Multiplicación de Matrices de Gran Escala (C = A _×_|
|uo e proyeco|B): Comparación CPU vs GPU con CUDA|
```

The original was one `Título del proyecto` cell merged across two rows. Not fixed:
any automatic repair would invent content.

## Tables with multi-line cells

The extractor uses `<br>` inside cells, and one PDF row can become several
Markdown rows:

```markdown
|Unidad|Fundamentos, métricas y|16 h (aprox.|Código CPU +|
|1<br>Unidad<br>2|línea base en CPU<br>...|semanas 1–4)<br>...|mediciones base<br>...|
```

Valid Markdown, full text, but it does not look like the PDF. Column count and the
separator row are preserved, so `mdlint` stays silent.

## Table of contents with rules

A TOC built by LaTeX with leader rules can be read as a table, and the rule shows
up as `_|_` inside the heading:

```markdown
# 1_|_ Introducción
|**´Indice de cuad**|**ros**|**7**|
```

The text is all there and the accents are fixed, but the rule is not removed: it
carries no reliable meaning to map.

## Formulas and code

No detection, no conversion. Formulas come out as plain text (`FLOPs = 2N 3`) or as
the LaTeX the source document carried (`$C = A \times B$`). Code is only respected
when the PDF already marked it as monospaced; otherwise it is a paragraph.

## Encrypted PDFs

Refused with a clear message. No password prompt, no cracking.

## Page numbers and running headers

Dropped by the extractor (`header=False, footer=False`). If a PDF numbers inside
the text area, the number can survive; `mdlint` reports it as a stray page number.

## Non-goals for now

- Image extraction into `assets/` with relative references.
- Coverage check: verifying that the `.md` accounts for every page of text.
