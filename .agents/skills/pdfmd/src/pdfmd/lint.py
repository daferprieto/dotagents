"""mdlint: check that a Markdown file has the shape pdfmd promises.

Reads a file or stdin, writes problems to stderr, exits 1 if any.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

BARE_NUMBER = re.compile(r"^\d{1,3}$")
WRAPPED_HEADING = re.compile(r"^#{1,6}\s+(\*\*|__).+\1\s*$")
LIST_LIKE_HEADING = re.compile(r"^#{1,6}\s+\d+\.\s+\*\*[^*]+\*\*:?$")
SEPARATOR = re.compile(r"\|[\s:|-]+\|?")


def check(md: str) -> list[str]:
    lines = md.splitlines()
    if not md.strip():
        return ["empty document"]

    problems: list[str] = []
    if not any(line.startswith("#") for line in lines):
        problems.append("no headings at all")

    for number, line in enumerate(lines, 1):
        if line != line.rstrip():
            problems.append(f"line {number}: trailing whitespace")
            break
    for number, line in enumerate(lines, 1):
        if line and not line.strip():
            problems.append(f"line {number}: whitespace-only line")
            break
    for number in range(1, len(lines)):
        if not lines[number] and not lines[number - 1]:
            problems.append(f"line {number + 1}: stacked blank lines")
            break
    for number, line in enumerate(lines, 1):
        if WRAPPED_HEADING.match(line):
            problems.append(f"line {number}: bold wrapping a heading: {line[:60]}")
            break
    for number, line in enumerate(lines, 1):
        if LIST_LIKE_HEADING.match(line):
            problems.append(f"line {number}: list item promoted to heading: {line[:60]}")
            break
    for number, line in enumerate(lines, 1):
        if line.startswith("#") and not re.match(r"^#{1,6} \S", line):
            problems.append(f"line {number}: empty or malformed heading: {line!r}")
            break
    for number, line in enumerate(lines, 1):
        if BARE_NUMBER.match(line):
            problems.append(f"line {number}: stray page number ({line})")
            break
    if any("![" in line for line in lines):
        problems.append("images present: pdfmd does not extract them")
    if any("\t" in line for line in lines):
        problems.append("tab characters present")

    for index, line in enumerate(lines):
        if not line.lstrip().startswith("|"):
            continue
        rows: list[str] = []
        for row in lines[index:]:
            if not row.lstrip().startswith("|"):
                break
            rows.append(row)
        widths = {row.count("|") for row in rows}
        if len(widths) > 1:
            problems.append(f"line {index + 1}: table columns inconsistent {sorted(widths)}")
        if len(rows) < 2 or not SEPARATOR.fullmatch(rows[1]):
            problems.append(f"line {index + 1}: table missing GFM separator row")
        break
    return problems


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args and args[0] in ("-h", "--help"):
        print("usage: mdlint [FILE ...]   (no FILE: read stdin)")
        return 0
    sources = args or ["-"]
    failed = False
    for source in sources:
        try:
            md = sys.stdin.read() if source == "-" else Path(source).read_text(encoding="utf-8")
        except OSError as exc:
            print(f"mdlint: {exc}", file=sys.stderr)
            failed = True
            continue
        problems = check(md)
        for problem in problems:
            label = "stdin" if source == "-" else source
            print(f"mdlint: {label}: {problem}", file=sys.stderr)
        failed = failed or bool(problems)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
