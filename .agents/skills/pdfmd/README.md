# pdfmd

PDF to Markdown. Text, headings, lists and tables in; images out. Pages without a
text layer are read with Tesseract.

A small filter, plus a linter for what it produces.

```console
$ pdfmd report.pdf > report.md
$ pdfmd report.pdf | mdlint
$ pdfmd --pages 1-5 report.pdf | head -40
```

## Why

`pymupdf4llm` already does the hard part: headings from font size, GFM tables,
lists. What it leaves behind is noise — bold wrapping every heading, numbered
list items promoted to headings, stacked blank lines, stray page numbers, tables
without their separator row. `pdfmd` wraps it in a Unix filter and normalizes the
output with seven deterministic rules.

## Install

Needs [`uv`](https://docs.astral.sh/uv/). The venv brings its own CPython 3.12, so
the distro's Python version does not matter. OCR needs `tesseract` and its language
data from the distro (`tesseract-data-spa` for Spanish).

```console
$ git clone <url> ~/dotagents
$ ~/dotagents/init-packages
$ cd ~/dotagents/.agents/skills/pdfmd
$ make setup          # uv sync
$ .venv/bin/pdfmd --version
```

Add `.venv/bin` to `PATH` if you want `pdfmd` and `mdlint` as plain commands.
The skill lives in `.agents/skills/pdfmd`; the commands and the skill id stay
short: `pdfmd` and `mdlint`.

## Usage

`pdfmd [options] [PDF]` — with no argument, or `-`, the PDF is read from stdin.
Markdown goes to stdout, diagnostics to stderr, so pipes stay clean.

| Option | Effect |
|---|---|
| `-o FILE` | write to FILE instead of stdout |
| `--pages SPEC` | `3`, `1-4`, `1,3-5` (1-indexed) |
| `--lang LANGS` | OCR languages, `+` separated, default `spa+eng` |
| `--no-ocr` | fail on pages without a text layer instead of reading them |
| `--no-clean` | skip normalization, dump the extractor output |
| `-v` | print `tables, headings, bytes` on stderr |
| `--version` | print version |

`mdlint [FILE ...]` — reads files or stdin, prints problems to stderr, exits 1 if
any. Checks trailing whitespace, stacked blank lines, bold-wrapped headings,
list items promoted to headings, malformed headings, stray page numbers, images,
tabs and broken GFM tables.

Exit codes: `0` success, `1` failure (bad input, unusable PDF, lint problems),
`2` usage error.

## What it does not do

- Scanned or image-only PDFs: read with Tesseract (300 dpi) when the language data
  is installed; `--no-ocr` turns that off and fails with `no text layer`.
- OCR limits: two-column pages come out interleaved, and scanned tables arrive as
  one-column Markdown.
- Images: dropped, not referenced.
- Merged table cells: text can come out interleaved.
- Formulas and code: plain text, no LaTeX, no fenced blocks.
- Encrypted PDFs: refuses.

See `references/limites.md` for the observed output of each case.

## Layout

```text
src/pdfmd/extract.py   PDF -> Markdown (pymupdf4llm)
src/pdfmd/clean.py     normalization rules
src/pdfmd/cli.py       what pdfmd exposes
src/pdfmd/lint.py      what mdlint exposes
tests/                 unittest, no extra dependencies
references/            formatting rules and known limits
```

Extending it means adding a module and an entry point:

```toml
[project.scripts]
pdfmd = "pdfmd.cli:main"
mdlint = "pdfmd.lint:main"
```

Every command is a function of text: `extract` returns a string, `clean` is a
pure string function, `check` returns a list of problems. OCR lives inside
`extract`, behind the same signature.

## As an OpenCode skill

`SKILL.md` is the agent-facing contract: when to invoke it, the bootstrap step,
the convert/verify/report loop and the failure table. Discovery paths are
`~/.config/opencode/skills`, `~/.claude/skills`, `~/.agents/skills` or
`.opencode/skills` in the project. The repository name is descriptive, so the
symlink carries the skill id, not the repository name:

```console
$ ln -s "$PWD" ~/.config/opencode/skills/pdfmd
```

## License

GPL-3.0-only. See `LICENSE`.

`pymupdf` is AGPL-3.0-only or Artifex commercial. It is a dependency here, not
vendored code.
