"""AS8 (CR56-02): no title is compared outside ``title_key``.

X10 gave the app one rule for "is this the same title?" (#280) and AG7 a guard on it, which
looked for one spelling of one call. The disc specs queue grew its own key anyway, out of
``.lower()`` and a pattern, and "Léon" was not "Leon" there. This reads the source's syntax for
the two ways a comparison is written without the module:

- **a title re-spelled**: ``.lower()``, ``.casefold()``, ``.upper()`` or SQL's ``lower()`` on
  something that names a title;
- **two titles compared as they stand**: ``==``, ``!=`` or SQLAlchemy's equals between two things
  that name one.

"Names a title" is an attribute or name with "title" in it, a local built from one, or a
parameter the same file passes one to, so ``_key(name)`` called with ``film.title`` is seen.
**Sorting is not comparing**, and is passed over: a sort key decides an order, never a match.

Each site that is right to do it is in :data:`EXEMPT` with its reason, and one that has gone must
leave the list.

**What this cannot see:** a title under another name (``film.name``, ``row[0]``, a dict's
``"title"`` read into ``text``); one handed to a function in another file under a plain
parameter name; a comparison made in raw SQL; ``in`` and sets; a pattern (``re``) that is a
matching rule of its own; and the web app.
"""

from __future__ import annotations

import ast
from collections.abc import Iterator
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"

RESPELLS = frozenset({"lower", "casefold", "upper"})
SORTS = frozenset({"sorted", "sort", "order_by", "min", "max"})
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)

#: What gives a key, not a title: the module's own functions, and two that only call them (the
#: pair table in ``test_title_key.py`` holds the matcher's; ``words_of`` is the diary rules').
KEYS = frozenset({"title_key", "fold", "bare", "same_title", "words_of", "_canonicalise"})

SAME_FIELD = "asks whether one field changed, or still says what was shown, to the letter"
SELLER_WORDS = "reads a seller's or a shop's listing word by word, which is not a title"
LEAVE = "a rule of its own, left as it was: AS8 changed the disc specs key only"

#: file::function -> why it is right there.
EXEMPT: dict[str, str] = {
    # The same title typed twice, on purpose: anything looser could file a disc under a film it
    # is not, or attach a card to one.
    "routers/collection.py::_held_title": f"{LEAVE}; the title typed before, but for its case",
    "routers/collection.py::add_collection_item": "the lock's name for the same typed title",
    "services/ai/tools.py::_catalogue_matches": f"{LEAVE}; exact, so a card never guesses a film",
    "services/ai/tools.py::_tmdb_match": f"{LEAVE}; exact, so a card never guesses a film",
    "services/letterboxd/backfill.py::plan_backfill": "a cache of one export's own titles",
    # Not the question "is this the same title?".
    "matching/engine.py::score": "skips scoring the original title twice; both go to the key",
    "matching/engine.py::leading_tie": "compares two yes-or-no answers, not titles",
    "routers/movies.py::movie_page": "the Archive's sort columns",
    "services/cinemas/parsers.py::validate_vue_page": "looks for the cinema in a page's heading",
    "services/diary_rules.py::series_first": "whether cutting the title's number left it changed",
    "services/ebay_watch/catalogue.py::title_variants": "drops an article to widen a search",
    "services/needs_you.py::needs_you_items": "the last part of the order Needs you lists in",
    "services/scraping/extract.py::check_shape": "compares a sentence of its own with itself",
    # Words inside a listing or a release page.
    "ebay/matching.py::tokens": SELLER_WORDS,
    "ebay/matching.py::_run_starts": SELLER_WORDS,
    "ebay/matching.py::opening_run": SELLER_WORDS,
    "services/scraping/extract.py::_normalise": SELLER_WORDS,
    "services/specs/candidates.py::parse_release_title": "finds the format at a page title's end",
    "services/specs/candidates.py::settle_by_rule": 'looks for "standard" in a page title',
    "services/specs/candidates.py::_another_name_for": (
        f"{LEAVE}; needs the colon or the possessive that the key takes out"
    ),
    "services/specs/queue_rules.py::plain_or_another_title": (
        'looks for "mastered in 4K" in a page title'
    ),
    # One stored field against itself.
    "services/calendar.py::_write_candidates": SAME_FIELD,
    "services/calendar.py::_write_curated_events": SAME_FIELD,
    "services/cinemas/domain.py::validate": SAME_FIELD,
    "services/cinemas/store.py::promote": SAME_FIELD,
    "services/ebay_watch/runs.py::clear_ended_finds": SAME_FIELD,
    "services/identification.py::identify_film": SAME_FIELD,
    "services/identify/apply.py::_still_as_planned": SAME_FIELD,
    "services/identify/series_pass.py::apply_one": SAME_FIELD,
    "services/scraping/alerts.py::_body": SAME_FIELD,
}


def _parents(tree: ast.AST) -> dict[ast.AST, ast.AST]:
    return {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}


def _names(node: ast.AST, known: frozenset[str]) -> bool:
    """Whether an expression is a title, or is built from one. A call's own name says nothing
    about what it returns ("title_key(x)" is a key already), so only its arguments are read."""
    if isinstance(node, ast.Call):
        method = [node.func.value] if isinstance(node.func, ast.Attribute) else []
        if _called(node) in KEYS or _called(node) == "len":
            return False
        return any(_names(part, known) for part in (*method, *node.args))
    if isinstance(node, ast.Attribute):
        return "title" in node.attr.lower()
    if isinstance(node, ast.Name):
        return "title" in node.id.lower() or node.id in known
    if isinstance(node, ast.BinOp | ast.BoolOp | ast.IfExp | ast.Subscript | ast.Starred):
        return any(_names(part, known) for part in ast.iter_child_nodes(node))
    return False


def _called(node: ast.Call) -> str:
    return node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")


def _inside(node: ast.AST, parents: dict[ast.AST, ast.AST]) -> Iterator[ast.AST]:
    while node in parents:
        node = parents[node]
        yield node


def _in_a_sort(node: ast.AST, parents: dict[ast.AST, ast.AST]) -> bool:
    """Whether the node is in what a sort is given, or in a ``sort_key``. ``x.where(a == b)
    .order_by(c)`` holds the comparison in what is sorted, not in how."""
    child = node
    for parent in _inside(node, parents):
        if isinstance(parent, ast.Call) and _called(parent) in SORTS and child is not parent.func:
            return True
        child = parent
    return False


def offences(source: str) -> list[tuple[str, str]]:
    """Each (function, expression) in ``source`` that compares a title by a rule of its own."""
    tree = ast.parse(source)
    parents = _parents(tree)
    functions = {n.name: n for n in ast.walk(tree) if isinstance(n, FUNCTIONS)}

    def within(node: ast.AST) -> str:
        return next((n.name for n in _inside(node, parents) if isinstance(n, FUNCTIONS)), "")

    # What each function's own names hold: parameters handed a title, and locals built from one.
    known: dict[str, set[str]] = {name: set() for name in ["", *functions]}
    grew = True
    while grew:
        size = sum(map(len, known.values()))
        for node in ast.walk(tree):
            here = within(node)
            held = frozenset(known[here])
            if isinstance(node, ast.Call) and (to := functions.get(_called(node))) is not None:
                params = [a.arg for a in to.args.args if a.arg not in ("self", "cls")]
                handed = [*zip(params, node.args, strict=False)]
                handed += [(k.arg, k.value) for k in node.keywords if k.arg]
                known[to.name] |= {param for param, given in handed if _names(given, held)}
            elif isinstance(node, ast.Assign) and _names(node.value, held):
                known[here] |= {t.id for t in node.targets if isinstance(t, ast.Name)}
            elif isinstance(node, ast.comprehension | ast.For) and _names(node.iter, held):
                if isinstance(node.target, ast.Name):
                    known[here].add(node.target.id)
        grew = sum(map(len, known.values())) > size

    found: list[tuple[str, str]] = []
    for node in ast.walk(tree):
        here = within(node)
        held = frozenset(known[here])
        if isinstance(node, ast.Call) and _called(node) in RESPELLS:
            sql = isinstance(node.func, ast.Attribute) and ast.unparse(node.func.value) == "func"
            of = node.args if sql or not isinstance(node.func, ast.Attribute) else [node.func.value]
            hit = any(_names(part, held) for part in of)
        elif isinstance(node, ast.Compare) and isinstance(node.ops[0], ast.Eq | ast.NotEq):
            hit = _names(node.left, held) and _names(node.comparators[0], held)
        else:
            continue
        sorting = _in_a_sort(node, parents)
        if hit and not sorting:
            found.append((here, ast.unparse(node)))
    return found


def _sites() -> dict[str, list[str]]:
    sites: dict[str, list[str]] = {}
    for path in sorted(SRC.rglob("*.py")):
        name = path.relative_to(SRC).as_posix()
        if name == "services/title_key.py":
            continue
        for function, expression in offences(path.read_text(encoding="utf-8")):
            sites.setdefault(f"{name}::{function}", []).append(expression)
    return sites


def test_no_title_is_compared_outside_title_key() -> None:
    sites = _sites()
    new = {site: found for site, found in sites.items() if site not in EXEMPT}
    assert new == {}, "use title_key.same_title, or title_key at a named level"
    assert set(EXEMPT) - set(sites) == set(), "exempt, and no longer there"


def test_the_specs_key_as_it_was_is_seen() -> None:
    """The one the older guard missed (CR56-02): nothing in it says "title" but its callers."""
    was = """
def _key(name):
    return _NOT_WORDS.sub("", _SPACES.sub(" ", name.lower())).strip()

def _unarticled(name):
    return _ARTICLE.sub("", _key(name))

def settle(pages, disc):
    return [p for p in pages if _unarticled(p.title) == _unarticled(disc.title)]
"""
    assert ("_key", "name.lower()") in offences(was)


def test_each_way_of_comparing_two_titles_is_seen() -> None:
    def found(line: str) -> list[str]:
        return [what for _, what in offences(f"def f(film, title, rows):\n    {line}\n")]

    assert found("return film.title == title")
    assert found("return film.title != rows[0].original_title")
    assert found("return film.title.casefold() in rows")
    assert found("name = film.title.strip()\n    return name.upper()")
    assert found("return select(M).where(func.lower(M.title) == title).order_by(M.id)")
    assert found("return [t for t in film.titles if t.lower() in rows]")


def test_what_is_not_a_comparison_of_titles_is_let_by() -> None:
    def found(line: str) -> list[str]:
        return [what for _, what in offences(f"def f(film, title, rows):\n    {line}\n")]

    assert found("return same_title(film.title, title, WORDS)") == []
    assert found("return title_key(film.title, WORDS) == title_key(title, WORDS)") == []
    assert found("return sorted(rows, key=lambda r: r.title.lower())") == []
    assert found("return select(M).order_by(func.lower(M.title))") == []
    assert found("return film.format.lower() == rows[0].format") == []
    assert found("return film.title == 'Heat'") == []
