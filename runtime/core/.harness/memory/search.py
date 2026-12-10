#!/usr/bin/env python3
"""Find project notes without printing their full contents."""

import argparse
from pathlib import Path
import re
import unicodedata


HERE = Path(__file__).resolve().parent
KINDS = ("decisions", "conventions", "incidents", "connaissances", "taches")


def words(value):
    decomposed = unicodedata.normalize("NFKD", value.casefold())
    folded = "".join(char for char in decomposed if not unicodedata.combining(char))
    return set(re.findall(r"[^\W_]+", folded))


def rank(path, query, include_archived):
    content = path.read_text(encoding="utf-8")
    lines = content.splitlines()
    title = next((line[2:].strip() for line in lines if line.startswith("# ")), path.stem)
    tags = next((line[5:] for line in lines if line.lower().startswith("tags:")), "")
    status = next((line[7:] for line in lines if line.lower().startswith("statut:")), "")
    archived = bool(words(status) & {"obsolete", "remplace", "remplacee", "archive", "archivee"})
    if archived and not include_archived:
        return None

    title_words = words(title) | words(path.stem)
    tag_words = words(tags)
    if not query <= (words(content) | title_words):
        return None

    score = 3 * len(query & title_words) + 2 * len(query & tag_words)
    return (archived, -score, path, title)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", help="Search words, ignoring case and accents.")
    parser.add_argument("--kind", choices=KINDS, help="Restrict the search to one note type.")
    parser.add_argument("--limit", type=int, default=5, help="Maximum results (1 to 20).")
    parser.add_argument("--all", action="store_true", help="Include superseded or obsolete notes.")
    args = parser.parse_args()
    query = words(args.query)
    if not query:
        parser.error("Enter at least one word.")
    if not 1 <= args.limit <= 20:
        parser.error("--limit must be between 1 and 20.")

    matches = []
    for kind in (args.kind,) if args.kind else KINDS:
        directory = HERE / "notes" / kind
        if directory.is_symlink() or directory.parent.is_symlink():
            continue
        for path in directory.glob("*.md"):
            if not path.is_file() or path.is_symlink():
                continue
            try:
                match = rank(path, query, args.all)
            except (OSError, UnicodeError) as error:
                parser.exit(1, f"Could not read note ({path.name}): {error}\n")
            if match:
                matches.append(match)

    if not matches:
        print("No matches. Try an identifier or a shorter search.")
    for archived, _, path, title in sorted(matches)[:args.limit]:
        suffix = " (archive)" if archived else ""
        print(f"{path.relative_to(HERE.parent.parent)} — {title}{suffix}")


if __name__ == "__main__":
    main()
