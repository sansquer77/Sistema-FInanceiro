#!/usr/bin/env python3
"""Extract and validate the authoritative notes for one app version."""

from __future__ import annotations

import re
import sys
from pathlib import Path


REQUIRED_HEADINGS = ("### Segurança", "### Migração de dados")
VERSION_HEADING = re.compile(r"^## \[([0-9]+\.[0-9]+\.[0-9]+)\](?:\s+-\s+.+)?$", re.MULTILINE)


def extract_release_notes(changelog: str, version: str) -> str:
    normalized_version = version.removeprefix("v")
    matches = list(VERSION_HEADING.finditer(changelog))
    current = next(
        (match for match in matches if match.group(1) == normalized_version),
        None,
    )
    if current is None:
        raise ValueError(f"CHANGELOG.md não contém a versão {normalized_version}.")

    next_heading = next(
        (match for match in matches if match.start() > current.start()),
        None,
    )
    section = changelog[current.start() : next_heading.start() if next_heading else len(changelog)]
    missing = [heading for heading in REQUIRED_HEADINGS if heading not in section]
    if missing:
        headings = ", ".join(missing)
        raise ValueError(
            f"A seção da versão {normalized_version} não contém as seções obrigatórias: {headings}."
        )
    return section.rstrip() + "\n"


def main() -> int:
    if len(sys.argv) != 2:
        print("Uso: extract-release-notes.py X.Y.Z", file=sys.stderr)
        return 2

    changelog_path = Path(__file__).resolve().parents[2] / "CHANGELOG.md"
    try:
        notes = extract_release_notes(changelog_path.read_text(encoding="utf-8"), sys.argv[1])
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1

    sys.stdout.write(notes)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
