"""AJ2 (#411): nothing the API says to a person assumes exactly two people.

Pushes, refusals and the assistant's words were written for Craig and Mark: "you both liked
it", "the other person". With members those are wrong. This reads every string in
``src`` (docstrings aside, which describe the history rather than speak to anyone) and fails
on a phrase that only makes sense with two. The web has the same check
(``apps/web/src/two-person-wording.test.ts``).
"""

from __future__ import annotations

import ast
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"

TWO_PERSON = (
    "the other person",
    "both of you",
    "you both",
    "either of you",
    "neither of you",
    "the two of you",
    "two-person",
    "both people",
    "both diaries",
)

# Strings no person reads, each with its reason.
NOT_SPOKEN_TO_ANYONE = {
    # The User-Agent the cinema fetcher sends to the cinemas' own sites (AE5).
    ("services/cinemas/fetch.py", "two-person"),
}


def _docstrings(tree: ast.Module) -> set[int]:
    owners = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
    found: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, owners) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                found.add(id(first.value))
    return found


def _strings(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    skip = _docstrings(tree)
    return [
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in skip
    ]


def _two_person(text: str) -> list[str]:
    lowered = text.lower()
    return [phrase for phrase in TWO_PERSON if phrase in lowered]


def test_no_string_the_api_sends_assumes_two_people() -> None:
    found: list[str] = []
    files = sorted(SRC.rglob("*.py"))
    assert len(files) > 200
    for path in files:
        relative = path.relative_to(SRC).as_posix()
        for text in _strings(path):
            found += [
                f"{relative}: {phrase!r} in {text[:80]!r}"
                for phrase in _two_person(text)
                if (relative, phrase) not in NOT_SPOKEN_TO_ANYONE
            ]
    assert found == []


def test_the_check_would_catch_one(tmp_path: Path) -> None:
    source = tmp_path / "push.py"
    source.write_text(
        '"""Both people get it: a docstring, so not spoken to anyone."""\n'
        'BODY = "You both liked it."\n'
        "def send(name: str) -> str:\n"
        '    return f"{name}: the other person was told"\n',
        encoding="utf-8",
    )
    spoken = [phrase for text in _strings(source) for phrase in _two_person(text)]
    assert spoken == ["you both", "the other person"]
