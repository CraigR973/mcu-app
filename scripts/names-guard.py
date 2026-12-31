#!/usr/bin/env python3
"""Does this change add a member's first name to a public file? (AS7, `DECISIONS.md` #468)

This repository is public and the members never chose that, so its records and tests name them
by role. The names come from MEMBER_NAMES, a repository secret in CI, and are looked for in the
lines a change adds. A match is told by file and line number, **never by the name**: the log is
public too.

    MEMBER_NAMES="Name, Name" python3 scripts/names-guard.py [base]

A name that is an everyday word too (EVERYDAY, below) counts only where it is written as a name:
with its capital, and not as part of a longer word or an identifier (AV3, `DECISIONS.md` #480).

`base` is the commit the change began at. Without one, or with one this clone does not hold (a
new branch's push, a run by hand), it is where this branch left origin/main. Run by hand it
reads tracked and staged work too, before any of it is pushed.

Exit 0: no name found, or no MEMBER_NAMES and so nothing checked, which it says.
Exit 1: a name. Exit 2: it could not check, which is not a pass either.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

SECRET = "MEMBER_NAMES"

#: Phrases that hold a name and are not about a member. See the file's own first lines.
ALLOW_LIST = Path(__file__).with_name("names-guard-allow.txt")

#: Written by tools. A name in one is chance, three letters of a checksum.
GENERATED = {"pnpm-lock.yaml", "requirements.lock", "requirements-dev.lock"}

#: First names that are everyday words in English or in code. **A list of the language, not of
#: anybody here:** it is public, so it is never added to because of who has joined, unless with
#: several others.
# fmt: off
EVERYDAY = frozenset([
    "amber", "angel", "art", "ash", "aurora", "autumn", "basil", "bill", "blaze", "bob",
    "brook", "buck", "buddy", "carol", "chance", "chase", "chip", "christian", "chuck",
    "clay", "cliff", "cole", "coral", "crystal", "daisy", "dale", "dash", "dawn", "dean",
    "delta", "destiny", "dick", "don", "dot", "drew", "duke", "earl", "eve", "faith",
    "fern", "finn", "flora", "ford", "forest", "frank", "gene", "ginger", "glen", "grace",
    "grant", "harmony", "harry", "hazel", "heath", "heather", "herb", "holly", "homer",
    "hope", "hunter", "iris", "ivy", "jack", "jade", "jasmine", "jasper", "jay", "jean",
    "jewel", "josh", "joy", "june", "lance", "lane", "lily", "lux", "mark", "marina",
    "mason", "max", "may", "mercy", "miles", "min", "misty", "nick", "norm", "olive",
    "opal", "page", "parker", "pat", "patience", "pearl", "penny", "piper", "poppy", "port",
    "prince", "queen", "ray", "red", "reed", "rich", "river", "rob", "robin", "rocky",
    "rose", "ruby", "rusty", "sage", "sandy", "scarlet", "scout", "serve", "sky", "skip",
    "sonny", "stew", "storm", "sue", "summer", "sunny", "terry", "tom", "trace", "trinity",
    "victor", "viola", "violet", "wade", "ward", "will", "willow", "win", "winter",
])
# fmt: on

_HUNK = re.compile(r"@@ -\S+ \+(\d+)(?:,(\d+))? @@")


class CouldNotCheck(Exception):
    """What went wrong, in words that hold no name."""


def names_in(secret: str) -> list[str]:
    """Every word of two letters or more, however the list is parted: "Ann, Bo Lee" is three."""
    words = (word.strip("\"'.") for word in re.split(r"[\s,;]+", secret))
    return sorted(
        {word.casefold() for word in words if sum(map(str.isalpha, word)) > 1}
    )


def phrases_in(allow_list: str) -> list[str]:
    lines = (line.strip() for line in allow_list.split("\n"))
    return [line for line in lines if line and not line.startswith("#")]


def _whole(line: str, start: int, end: int) -> bool:
    """Not part of a longer word. "wrenPhone" and "isWren" hold Wren; "wrench" does not."""
    before, after = line[start - 1 : start] if start else "", line[end : end + 1]
    begins = not before.isalpha() or (before.islower() and line[start].isupper())
    ends = not after.isalpha() or (after.isupper() and line[end - 1].islower())
    return begins and ends


def _allowed(line: str, start: int, end: int, phrases: list[str]) -> bool:
    """Inside an allowed phrase, letter for letter. A name on its own allows nothing, or one
    line in the allow-list would switch the guard off for that person; in small letters it is
    the everyday word."""
    for phrase in phrases:
        alone = phrase.casefold() == line[start:end].casefold()
        if alone and phrase != phrase.lower():
            continue
        at = line.find(phrase)
        while at != -1:
            stop = at + len(phrase)
            if at <= start and end <= stop and _whole(line, at, stop):
                return True
            at = line.find(phrase, at + 1)
    return False


def _found(line: str, names: list[str]) -> Iterator[tuple[int, int]]:
    """Where a name stands in a line. An everyday word is one only as "Will": never "will",
    "WILL", "isWill", "will_run" or "Willing"."""
    for name in names:
        if name in EVERYDAY:
            for match in re.finditer(
                rf"(?<!\w){re.escape(name.capitalize())}(?!\w)", line
            ):
                yield match.span()
            continue
        for match in re.finditer(re.escape(name), line, re.IGNORECASE):
            if _whole(line, *match.span()):
                yield match.span()


def names_a_member(line: str, names: list[str], phrases: list[str]) -> bool:
    return any(not _allowed(line, *span, phrases) for span in _found(line, names))


def added_lines(diff: str) -> Iterator[tuple[str, int, str]]:
    """(path, line number, text) for each line a `--unified=0` diff adds.

    Added lines are counted off against their hunk's header, so one that itself begins "++ " is
    never taken for the header of another file."""
    path, number, coming = "", 0, 0
    for line in diff.split("\n"):
        if coming and line.startswith("+"):
            yield path, number, line[1:]
            number, coming = number + 1, coming - 1
        elif line.startswith("+++ "):
            # git closes a path that holds a space with a tab, and quotes one that is odder.
            path = line[4:].rstrip("\t").strip('"').removeprefix("b/")
        elif hunk := _HUNK.match(line):
            number, coming = int(hunk[1]), int(hunk[2] or 1)


def _git(*args: str) -> str:
    # Bytes, decoded here: read as text, a lone carriage return would become a new line, and
    # what follows it would no longer look added.
    done = subprocess.run(
        ["git", "-c", "core.quotePath=false", *args], capture_output=True, check=False
    )
    if done.returncode:
        raise CouldNotCheck(f"git {args[0]} stopped with exit code {done.returncode}")
    return done.stdout.decode("utf-8", "replace")


def where_it_began(base: str) -> str:
    """The commit to compare with. The push of a new branch names forty zeros, which is no
    commit at all."""
    if base:
        try:
            return _git("merge-base", base, "HEAD").strip()
        except CouldNotCheck:
            pass
    return _git("merge-base", "origin/main", "HEAD").strip()


def _say(kind: str, message: str, path: str = "", number: int = 0) -> None:
    """One line, marked on the run's page as well when GitHub Actions is reading."""
    if os.environ.get("GITHUB_ACTIONS") != "true":
        print(message)
        return
    where = ""
    if path:
        for mark, code in (("%", "%25"), (":", "%3A"), (",", "%2C")):
            path = path.replace(mark, code)
        where = f" file={path}" + (f",line={number}" if number else "")
    print(f"::{kind}{where}::{message}")


def _masked(path: str, names: list[str]) -> str:
    """The path as it may be printed: on one line, with no name in it. Only a whole name is taken
    out: "wrench.py" printed as "…ch.py" would tell the name it was hiding."""
    for start, end in sorted(_found(path, names), reverse=True):
        path = path[:start] + "…" + path[end:]
    return "".join(letter if letter.isprintable() else "?" for letter in path)


def main(base: str) -> int:
    secret = os.environ.get(SECRET, "")
    if not secret.strip():
        _say(
            "warning",
            f"Names guard: {SECRET} is not set, so this checked nothing. "
            "A member's name in this change would not be seen.",
        )
        return 0
    names = names_in(secret)
    if not names:
        raise CouldNotCheck(f"{SECRET} is set but holds no name that can be read")
    phrases = phrases_in(ALLOW_LIST.read_text(encoding="utf-8"))

    start = where_it_began(base)
    options = ("--find-renames", "--no-color", "--no-ext-diff", "--no-textconv")
    diff = _git(
        "diff",
        *options,
        "--unified=0",
        "--src-prefix=a/",
        "--dst-prefix=b/",
        start,
        "--",
    )
    new_paths = _git(
        "diff", *options, "--name-only", "-z", "--diff-filter=ACR", start, "--"
    )

    found = lines = 0
    read: set[str] = set()
    for path in filter(None, new_paths.split("\0")):
        if names_a_member(path, names, phrases):
            found += 1
            shown = _masked(path, names)
            _say("error", f"{shown}: a member's first name is in this new path.", shown)
    for path, number, text in added_lines(diff):
        if Path(path).name in GENERATED:
            continue
        read.add(path)
        lines += 1
        if names_a_member(text, names, phrases):
            found += 1
            shown = _masked(path, names)
            _say(
                "error", f"{shown}:{number} adds a member's first name.", shown, number
            )

    looked = (
        f"{len(names)} names looked for in {lines:,} added lines of {len(read):,} files"
    )
    if not found:
        print(f"Names guard: none found ({looked}).")
        return 0
    print(
        f"Names guard: {found} found ({looked}).\n"
        "Write the person's role instead (a member, two members), or an invented name in a test.\n"
        "If the line is about a film, a film person or an everyday word, put the whole phrase in\n"
        "scripts/names-guard-allow.txt, never the name alone.\n"
        "Fix it in a new commit. What is already pushed stays in the history: rewriting that is\n"
        "the owner's decision alone."
    )
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else ""))
    except CouldNotCheck as problem:
        _say("error", f"Names guard could not check: {problem}.")
        sys.exit(2)
