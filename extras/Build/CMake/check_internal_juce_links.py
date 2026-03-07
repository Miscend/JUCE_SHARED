#!/usr/bin/env python3
"""Fail when internal CMake targets link raw juce::juce_* modules directly."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


RAW_JUCE_RE = re.compile(r"juce::juce_[A-Za-z0-9_]+")
SCRIPT_VERSION = "2026-03-07.1"


def strip_comments(text: str) -> str:
    result: list[str] = []
    in_quote = False
    escape = False
    i = 0
    while i < len(text):
        ch = text[i]
        if in_quote:
            result.append(ch)
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_quote = False
            i += 1
            continue
        if ch == '"':
            in_quote = True
            result.append(ch)
            i += 1
            continue
        if ch == "#":
            while i < len(text) and text[i] != "\n":
                i += 1
            continue
        result.append(ch)
        i += 1
    return "".join(result)


def extract_calls(text: str) -> list[tuple[int, str]]:
    calls: list[tuple[int, str]] = []
    needle = "target_link_libraries"
    pos = 0
    while True:
        start = text.find(needle, pos)
        if start < 0:
            return calls
        paren = text.find("(", start + len(needle))
        if paren < 0:
            raise ValueError(f"Unparseable target_link_libraries near offset {start}")
        depth = 0
        in_quote = False
        escape = False
        idx = paren
        while idx < len(text):
            ch = text[idx]
            if in_quote:
                if escape:
                    escape = False
                elif ch == "\\":
                    escape = True
                elif ch == '"':
                    in_quote = False
            else:
                if ch == '"':
                    in_quote = True
                elif ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
                    if depth == 0:
                        calls.append((start, text[paren + 1 : idx]))
                        pos = idx + 1
                        break
            idx += 1
        else:
            raise ValueError(f"Unbalanced target_link_libraries starting near offset {start}")


def first_token(body: str) -> str:
    body = body.strip()
    if not body:
        raise ValueError("Empty target_link_libraries body")
    token: list[str] = []
    depth = 0
    in_quote = False
    escape = False
    for ch in body:
        if in_quote:
            token.append(ch)
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_quote = False
            continue
        if ch == '"':
            in_quote = True
            token.append(ch)
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif depth == 0 and ch.isspace():
            break
        token.append(ch)
    return "".join(token).strip().strip('"')


def line_number(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def check_file(path: Path, allowed_targets: set[str]) -> list[str]:
    try:
        text = strip_comments(path.read_text())
    except OSError as exc:
        raise ValueError(f"failed to read {path}: {exc}") from exc
    violations: list[str] = []
    for offset, body in extract_calls(text):
        target = first_token(body)
        if target in allowed_targets:
            continue
        matches = sorted(set(RAW_JUCE_RE.findall(body)))
        if matches:
            violations.append(
                f"{path}:{line_number(text, offset)}: {target} links raw JUCE modules: {', '.join(matches)}"
            )
    return violations


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--print-version", action="store_true")
    parser.add_argument("files", nargs="*", type=Path)
    parser.add_argument("--allow-target", action="append", default=[])
    args = parser.parse_args()

    if args.print_version:
        print(SCRIPT_VERSION)
        return 0
    if not args.files:
        parser.error("files are required unless --print-version is used")

    violations: list[str] = []
    try:
        for path in args.files:
            violations.extend(check_file(path, set(args.allow_target)))
    except (OSError, ValueError) as exc:
        print(f"lint error: {exc}", file=sys.stderr)
        return 2

    if violations:
        print("\n".join(violations), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
