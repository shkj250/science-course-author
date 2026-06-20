#!/usr/bin/env python3
"""Validate learner-facing Markdown files for course structure, math, and image links."""

from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET


IMAGE_RE = re.compile(r"!\[[^\]]*]\(([^)]+)\)")
RAW_LATEX_TOKENS = (
    "\\Delta",
    "\\delta",
    "\\frac",
    "\\int",
    "\\sum",
    "\\begin",
    "\\end",
    "\\cdot",
    "\\ln",
    "\\gamma",
    "\\eta",
    "\\theta",
    "\\partial",
)
BAD_VISIBLE_CHARS = {"�", "□", "▯", "�"}
ROUTE_FILENAME = "00-learning-route.md"
DEFAULT_PREREQUISITE_REVIEW = Path("prerequisites") / "00-prerequisite-review.md"


@dataclass
class Issue:
    severity: str
    path: Path
    line: int
    message: str


def markdown_files(root: Path, include_sources: bool) -> list[Path]:
    ignored_dirs = {".git", "__pycache__", "node_modules"}
    if not include_sources:
        ignored_dirs.add("sources")
    files: list[Path] = []
    for path in root.rglob("*.md"):
        if any(part in ignored_dirs for part in path.parts):
            continue
        files.append(path)
    return sorted(files)


def has_bad_extraction_characters(text: str) -> bool:
    for char in text:
        if char in BAD_VISIBLE_CHARS:
            return True
        if unicodedata.category(char) == "Co":
            return True
    return False


def image_target(raw_target: str) -> str:
    target = raw_target.strip()
    if target.startswith("<") and target.endswith(">"):
        target = target[1:-1]
    if " " in target and not Path(target).exists():
        target = target.split()[0].strip("\"'")
    return target


def check_image(path: Path) -> str | None:
    suffix = path.suffix.lower()
    try:
        data = path.read_bytes()
    except OSError as exc:
        return f"could not read image: {exc}"

    if suffix == ".svg":
        try:
            ET.parse(path)
        except ET.ParseError as exc:
            return f"invalid SVG XML: {exc}"
    elif suffix == ".png":
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            return "invalid PNG signature"
    elif suffix in {".jpg", ".jpeg"}:
        if not data.startswith(b"\xff\xd8"):
            return "invalid JPEG signature"
    elif suffix == ".gif":
        if not (data.startswith(b"GIF87a") or data.startswith(b"GIF89a")):
            return "invalid GIF signature"
    elif suffix == ".webp":
        if not (data.startswith(b"RIFF") and data[8:12] == b"WEBP"):
            return "invalid WEBP signature"
    elif suffix in {".tif", ".tiff"}:
        if not (data.startswith(b"II*\x00") or data.startswith(b"MM\x00*")):
            return "invalid TIFF signature"
    return None


def validate_file(path: Path, root: Path) -> list[Issue]:
    issues: list[Issue] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()

    if text.count("$$") % 2:
        issues.append(Issue("ERROR", path, 1, "unbalanced display math delimiter '$$'"))

    in_code = False
    in_math = False
    code_lang = ""
    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            if not in_code:
                code_lang = stripped[3:].strip().lower()
                if code_lang in {"tex", "latex", "math"}:
                    issues.append(
                        Issue(
                            "ERROR",
                            path,
                            lineno,
                            "formula fence found; use '$$...$$' instead of fenced tex/latex/math blocks",
                        )
                    )
                in_code = True
            else:
                in_code = False
                code_lang = ""
            continue

        if in_code:
            continue

        if stripped == "$$":
            in_math = not in_math
            continue

        if has_bad_extraction_characters(line):
            issues.append(Issue("WARNING", path, lineno, "possible PDF/OCR extraction garbage character"))

        if not in_math and "$" not in line and any(token in line for token in RAW_LATEX_TOKENS):
            issues.append(Issue("WARNING", path, lineno, "possible raw LaTeX outside '$...$' or '$$...$$'"))

        for match in IMAGE_RE.finditer(line):
            target = image_target(match.group(1))
            if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target):
                continue
            image_path = (path.parent / target).resolve()
            try:
                image_path.relative_to(root.resolve())
            except ValueError:
                issues.append(Issue("ERROR", path, lineno, f"image path escapes root: {target}"))
                continue
            if not image_path.exists():
                issues.append(Issue("ERROR", path, lineno, f"missing image: {target}"))
                continue
            if image_path.suffix.lower() == ".svg":
                issues.append(
                    Issue(
                        "WARNING",
                        path,
                        lineno,
                        "SVG image linked; prefer raster PNG/WebP generated assets unless vector output was explicitly requested",
                    )
                )
            image_problem = check_image(image_path)
            if image_problem:
                issues.append(Issue("ERROR", path, lineno, f"{target}: {image_problem}"))

    return issues


def is_main_lesson_file(path: Path, root: Path) -> bool:
    try:
        relative_path = path.relative_to(root)
    except ValueError:
        return False
    if any(part in {"sources", "prerequisites"} for part in relative_path.parts):
        return False
    if path.name == ROUTE_FILENAME:
        return False
    return re.fullmatch(r"(0[1-9]|[1-9]\d)-.+\.md", path.name) is not None


def has_prerequisite_material(files: list[Path], root: Path) -> bool:
    for path in files:
        try:
            relative_path = path.relative_to(root)
        except ValueError:
            continue
        if path.name == ROUTE_FILENAME:
            continue
        lowered = str(relative_path).lower()
        if "prerequisite" in lowered or "前备" in str(relative_path):
            return True
    return False


def validate_course_structure(root: Path, files: list[Path]) -> list[Issue]:
    issues: list[Issue] = []
    route = root / ROUTE_FILENAME
    main_lessons = [path for path in files if is_main_lesson_file(path, root)]

    if route.exists():
        route_text = route.read_text(encoding="utf-8", errors="replace")
        if "前备知识" not in route_text:
            issues.append(Issue("ERROR", route, 1, "learning route must include a '前备知识' section"))
    elif main_lessons:
        issues.append(Issue("ERROR", route, 1, "full course package is missing 00-learning-route.md"))

    if main_lessons and not has_prerequisite_material(files, root):
        issues.append(
            Issue(
                "ERROR",
                root / DEFAULT_PREREQUISITE_REVIEW,
                1,
                "full course package is missing prerequisite review material",
            )
        )

    return issues


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Validate course Markdown math and image references.")
    parser.add_argument("root", nargs="?", default=".", help="Course folder or Markdown file to validate.")
    parser.add_argument("--include-sources", action="store_true", help="Also validate Markdown under sources/.")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as failures.")
    args = parser.parse_args(argv)

    root = Path(args.root).expanduser().resolve()
    if root.is_file():
        files = [root]
        base = root.parent
    else:
        files = markdown_files(root, args.include_sources)
        base = root

    issues: list[Issue] = []
    for file_path in files:
        issues.extend(validate_file(file_path, base))
    if not root.is_file():
        issues.extend(validate_course_structure(base, files))

    for issue in issues:
        rel = issue.path
        try:
            rel = issue.path.relative_to(base)
        except ValueError:
            pass
        print(f"{issue.severity}: {rel}:{issue.line}: {issue.message}")

    error_count = sum(1 for issue in issues if issue.severity == "ERROR")
    warning_count = sum(1 for issue in issues if issue.severity == "WARNING")
    if not issues:
        print(f"No issues found in {len(files)} Markdown file(s).")
        return 0

    print(f"Checked {len(files)} Markdown file(s): {error_count} error(s), {warning_count} warning(s).")
    if error_count or (args.strict and warning_count):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
