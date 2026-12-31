"""Remove and erase (AS6, PV59-03): a person leaves, and what the app holds of them goes.

Before AS6 there was no way to leave. Pausing signs a person out and keeps every row; a hand
delete of the profile was refused by a diary question's ``RESTRICT`` key, so a request to be
taken off would have landed on the admin as SQL typed against live data.

**The plan is read from the schema, not from a list.** Every foreign key to ``profiles`` is
in ``Base.metadata``, with what the database does on a delete: ``CASCADE`` deletes the row,
``SET NULL`` keeps it without the person. The dry run counts each, and follows each
``CASCADE`` on to the rows that go with a deleted row (an assistant conversation's messages, a
cinema trip's replies), so a table added later is counted by construction, and a test holds
the database's own constraints to the models'. Nothing is guessed from a table's name.

Four things are done by hand, first, inside the same transaction:

- **Diary questions are deleted, any other question is moved to the admin** (the ``RESTRICT``
  key). A diary question is about the person's own diary; a collection question (which film a
  disc is) belongs to the collection and still wants an answer.
- **Notes they sent the admin are deleted** rather than kept without a name: the words are
  theirs, and can say who wrote them.
- **The daily check's rows about them** (``person:<id>:…``) are deleted: their messages carry
  the person's name and have no foreign key.
- **Their name is replaced** with :data:`ERASED_NAME` where it is held as text: on loans to
  them, and in the audit log's entries about them and those loans (the person's creation
  entry says the name they were given). Only a value equal to the name is replaced, never a
  word inside other text.

**Two things stop an erase:** the person is not paused (pausing is the reversible step, and
signs them out at once), or a disc is lent to them or asked for (erasing the borrower would
lose where the disc is). Each real use is at the owner's word (#452).

**What it cannot reach** is said on the Privacy page: messages already sent to other people
("… invited you to the cinema"), assistant questions already sent to Anthropic, and the weekly
encrypted copies, which age out with the backups.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any, Literal

from sqlalchemy import ColumnElement, Table, and_, delete, func, literal, not_, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

import src.models  # noqa: F401  (every table registers itself on the metadata)
from src.models.admin_action import AdminAction
from src.models.assigned_review import AssignedReview
from src.models.base import Base
from src.models.craig_note import CraigNote
from src.models.health import HealthCheck
from src.models.loan import LOANS_TABLE, Loan, loan_state
from src.models.profile import Profile, UserRole
from src.services.setup_links import display_name_key
from src.services.watchlists import hand_over_all

Effect = Literal["deleted", "reassigned", "renamed", "unlinked"]

#: The order the screen and the audit row list them in.
EFFECTS: tuple[Effect, ...] = ("deleted", "reassigned", "renamed", "unlinked")

PROFILES = "profiles"

#: What stands in for an erased person's name where a name is kept as text.
ERASED_NAME = "Someone who left"

#: A diary question is about the person's own diary, so it goes with them (AI3, #406).
DIARY_KINDS = ("diary_entry", "diary_correction")

#: A loan still open: the disc is with them, or they asked for it.
OPEN_LOAN_STATES = frozenset({"asked_for", "out"})

PAUSE_FIRST = "Pause them first: pausing signs them out at once, and can be undone."
PLAN_CHANGED = "What the app holds of them changed since you looked. Look again."
NAME_MISMATCH = "Type their name as it is shown to erase them."

#: How each line reads: ``(one, many)``. A line with no entry here falls back to its table's
#: name, and a test fails, so a new table is worded when it is added.
LABELS: dict[tuple[str, Effect], tuple[str, str]] = {
    (PROFILES, "deleted"): ("their account", "their account"),
    ("watch_log", "deleted"): ("watch", "watches"),
    ("assigned_reviews", "deleted"): ("diary question", "diary questions"),
    ("assigned_reviews", "reassigned"): ("collection question", "collection questions"),
    ("assigned_reviews", "unlinked"): ("question they closed", "questions they closed"),
    ("letterboxd_syncs", "deleted"): ("Letterboxd sync", "Letterboxd syncs"),
    ("notifications", "deleted"): ("notification", "notifications"),
    ("notification_preferences", "deleted"): ("notification setting", "notification settings"),
    ("push_subscriptions", "deleted"): (
        "phone getting notifications",
        "phones getting notifications",
    ),
    ("ai_conversations", "deleted"): ("assistant conversation", "assistant conversations"),
    ("ai_messages", "deleted"): ("assistant message", "assistant messages"),
    ("ai_tool_calls", "deleted"): ("assistant tool call", "assistant tool calls"),
    ("ai_usage_log", "deleted"): ("assistant usage record", "assistant usage records"),
    ("ai_settings", "deleted"): ("assistant setting", "assistant settings"),
    ("calendar_feed_tokens", "deleted"): ("calendar feed link", "calendar feed links"),
    ("cinema_digest_deliveries", "deleted"): ("cinema digest sent", "cinema digests sent"),
    ("cinema_trips", "deleted"): ("cinema trip they proposed", "cinema trips they proposed"),
    ("cinema_trip_invitees", "deleted"): ("cinema trip invitation", "cinema trip invitations"),
    ("cinema_trip_tickets", "deleted"): ("cinema ticket", "cinema tickets"),
    ("cinema_trip_watches", "deleted"): ("cinema trip viewing", "cinema trip viewings"),
    ("collection_add_requests", "deleted"): ("request to add a disc", "requests to add a disc"),
    ("craig_notes", "deleted"): ("note to the admin", "notes to the admin"),
    ("ebay_accounts", "deleted"): ("eBay connection", "eBay connections"),
    ("ebay_connect_states", "deleted"): (
        "unfinished eBay connection",
        "unfinished eBay connections",
    ),
    ("ebay_targets", "deleted"): ("eBay price alert", "eBay price alerts"),
    ("health_checks", "deleted"): ("Home check about them", "Home checks about them"),
    ("movie_night_sessions", "deleted"): ("movie night they started", "movie nights they started"),
    ("movie_night_participants", "deleted"): ("place in a movie night", "places in movie nights"),
    ("movie_night_suggestions", "deleted"): ("movie night suggestion", "movie night suggestions"),
    ("movie_night_votes", "deleted"): ("movie night vote", "movie night votes"),
    ("movie_list_films", "deleted"): ("film on a movie night's list", "films on movie night lists"),
    ("movie_list_votes", "deleted"): ("upvote on the movie list", "upvotes on the movie list"),
    ("profile_photos", "deleted"): ("photo", "photos"),
    ("refresh_tokens", "deleted"): ("sign-in session", "sign-in sessions"),
    ("setup_links", "deleted"): ("setup link", "setup links"),
    ("smart_collections", "deleted"): ("saved collection", "saved collections"),
    ("loans", "renamed"): ("loan to them", "loans to them"),
    ("admin_actions", "renamed"): ("audit entry naming them", "audit entries naming them"),
    ("admin_actions", "unlinked"): ("audit entry of theirs", "audit entries of theirs"),
    ("barcode_lookups", "unlinked"): ("barcode they confirmed", "barcodes they confirmed"),
    ("cinema_trip_tickets", "unlinked"): ("ticket they answered for", "tickets they answered for"),
    ("cinema_trip_watches", "unlinked"): (
        "viewing they answered for",
        "viewings they answered for",
    ),
    ("collection_items", "unlinked"): ("copy they added", "copies they added"),
    ("completion_exclusions", "unlinked"): ("set exclusion they made", "set exclusions they made"),
    ("deals", "unlinked"): ("deal they dismissed", "deals they dismissed"),
    ("ebay_watch_runs", "unlinked"): ("eBay scan they started", "eBay scans they started"),
    ("identify_doubts", "unlinked"): (
        "Identify doubt they settled",
        "Identify doubts they settled",
    ),
    ("identify_lookups", "unlinked"): ("Identify choice they made", "Identify choices they made"),
    ("identify_runs", "unlinked"): ("Identify run they started", "Identify runs they started"),
    ("item_photos", "unlinked"): ("disc photo they took", "disc photos they took"),
    ("loans", "unlinked"): ("loan they marked returned", "loans they marked returned"),
    ("movie_night_participants", "unlinked"): (
        "movie night answer they gave",
        "movie night answers they gave",
    ),
    ("movie_night_sessions", "unlinked"): ("movie night they settled", "movie nights they settled"),
    ("movie_night_suggestions", "unlinked"): (
        "film they suggested for a night",
        "films they suggested for nights",
    ),
    ("watchlist_members", "deleted"): ("place on a watchlist", "places on watchlists"),
    ("watchlists", "unlinked"): ("watchlist they made", "watchlists they made"),
    ("movie_list_films", "unlinked"): (
        "film they added to the movie list",
        "films they added to the movie list",
    ),
    ("retailers", "unlinked"): ("shop they added", "shops they added"),
    ("setup_links", "unlinked"): ("setup link they made", "setup links they made"),
    ("spec_lookups", "unlinked"): ("disc spec choice they made", "disc spec choices they made"),
    ("spec_runs", "unlinked"): ("disc spec run they started", "disc spec runs they started"),
    ("valuation_runs", "unlinked"): ("valuation they started", "valuations they started"),
    ("wanted_list", "unlinked"): ("want they added", "wants they added"),
}

#: Foreign keys to ``profiles`` handled by hand rather than by the database's own rule.
#: ``assigned_reviews.assigned_to`` is ``RESTRICT``; a note's ``from_user_id`` is ``SET NULL``
#: but the note is deleted; a loan's borrower is ``SET NULL`` but its name is replaced.
BY_HAND = frozenset(
    {
        ("assigned_reviews", "assigned_to"),
        ("craig_notes", "from_user_id"),
        ("loans", "borrower_profile_id"),
    }
)


@dataclass(frozen=True)
class ProfileKey:
    """One foreign key to ``profiles``, with the database's rule on a delete."""

    table: Table
    column: str
    on_delete: str


def profile_keys() -> list[ProfileKey]:
    """Every foreign key to ``profiles`` in the models, sorted. A test holds these to the
    database's own constraints, so the plan's idea of what a delete does is the database's."""
    keys = [
        ProfileKey(table, fk.parent.name, (fk.ondelete or "NO ACTION").upper())
        for table in Base.metadata.sorted_tables
        for fk in table.foreign_keys
        if fk.column.table.name == PROFILES
    ]
    return sorted(keys, key=lambda key: (key.table.name, key.column))


def _cascade_edges() -> dict[str, list[tuple[str, str, str]]]:
    """``{child: [(column, parent, parent's column)]}`` for each ``CASCADE`` key between two
    tables other than ``profiles`` (the person's own rows are the plan's start)."""
    edges: dict[str, list[tuple[str, str, str]]] = {}
    for table in Base.metadata.sorted_tables:
        for fk in table.foreign_keys:
            parent = fk.column.table.name
            if parent != PROFILES and (fk.ondelete or "").upper() == "CASCADE":
                edges.setdefault(table.name, []).append((fk.parent.name, parent, fk.column.name))
    return {child: sorted(found) for child, found in edges.items()}


def deleted_rows(person_id: uuid.UUID) -> dict[str, ColumnElement[bool]]:
    """For each table, which of its rows the erase deletes: the person's own, by a ``CASCADE``
    key or by hand, and the rows that go with those, followed down every ``CASCADE``."""
    tables = dict(Base.metadata.tables)
    direct: dict[str, list[ColumnElement[bool]]] = {}
    for key in profile_keys():
        if key.on_delete == "CASCADE" and (key.table.name, key.column) not in BY_HAND:
            direct.setdefault(key.table.name, []).append(key.table.c[key.column] == person_id)
    reviews = tables["assigned_reviews"]
    direct.setdefault("assigned_reviews", []).append(
        and_(reviews.c.assigned_to == person_id, reviews.c.kind.in_(DIARY_KINDS))
    )
    direct.setdefault("craig_notes", []).append(tables["craig_notes"].c.from_user_id == person_id)
    direct.setdefault("health_checks", []).append(
        tables["health_checks"].c.check_key.startswith(f"person:{person_id}:")
    )
    edges = _cascade_edges()
    built: dict[str, ColumnElement[bool] | None] = {}
    visiting: set[str] = set()

    def rows_of(name: str) -> ColumnElement[bool] | None:
        if name in built:
            return built[name]
        if name in visiting:
            raise RuntimeError(f"A cycle of CASCADE keys through {name}")
        visiting.add(name)
        terms = list(direct.get(name, []))
        for column, parent, parent_column in edges.get(name, []):
            parent_rows = rows_of(parent)
            if parent_rows is not None:
                terms.append(
                    tables[name]
                    .c[column]
                    .in_(select(tables[parent].c[parent_column]).where(parent_rows))
                )
        visiting.discard(name)
        built[name] = or_(*terms) if terms else None
        return built[name]

    found: dict[str, ColumnElement[bool]] = {}
    for name in sorted(tables):
        rows = None if name == PROFILES else rows_of(name)
        if rows is not None:
            found[name] = rows
    return found


@dataclass
class PlanLine:
    table: str
    effect: Effect
    count: int
    #: Of the rows deleted, those that were someone else's: a reply to a trip they proposed.
    others: int = 0

    @property
    def label(self) -> str:
        one, many = LABELS.get((self.table, self.effect), (self.table, self.table))
        return one if self.count == 1 else many


@dataclass
class ErasePlan:
    person_id: uuid.UUID
    access: Literal["admin", "full", "member"]
    lines: list[PlanLine] = field(default_factory=list)
    blockers: list[str] = field(default_factory=list)

    @property
    def total(self) -> int:
        return sum(line.count for line in self.lines)

    @property
    def fingerprint(self) -> str:
        """The plan's counts and blockers in a few characters: the erase refuses when what it
        would do is no longer what the admin was shown."""
        body = json.dumps(
            {
                "person": str(self.person_id),
                "lines": [[ln.table, ln.effect, ln.count, ln.others] for ln in self.lines],
                "blockers": self.blockers,
            },
            sort_keys=True,
        )
        return hashlib.sha256(body.encode()).hexdigest()[:16]

    def counts(self) -> dict[str, dict[str, int]]:
        """``{effect: {table: count}}``, for the audit row: what was done, never to whom."""
        out: dict[str, dict[str, int]] = {}
        for line in self.lines:
            out.setdefault(line.effect, {})[line.table] = line.count
        return out


def access_of(person: Profile) -> Literal["admin", "full", "member"]:
    if person.role == UserRole.admin:
        return "admin"
    return "full" if person.role == UserRole.viewer else "member"


def _same_name(value: Any, name: str) -> bool:
    """A JSON value that is the name, as sign-in compares names: never a word inside text."""
    return isinstance(value, str) and display_name_key(value) == display_name_key(name)


def _without_name(value: Any, name: str) -> tuple[Any, bool]:
    """``value`` with every JSON string equal to ``name`` replaced, and whether one was."""
    if _same_name(value, name):
        return ERASED_NAME, True
    if isinstance(value, dict):
        changed = False
        out: dict[str, Any] = {}
        for key, item in value.items():
            out[key], hit = _without_name(item, name)
            changed = changed or hit
        return out, changed
    if isinstance(value, list):
        changed = False
        items = []
        for item in value:
            new, hit = _without_name(item, name)
            items.append(new)
            changed = changed or hit
        return items, changed
    return value, False


async def _loans_to(db: AsyncSession, person_id: uuid.UUID) -> list[Loan]:
    return list(await db.scalars(select(Loan).where(Loan.borrower_profile_id == person_id)))


async def _audit_naming(
    db: AsyncSession, person: Profile, loans: Iterable[Loan]
) -> list[tuple[AdminAction, dict[str, Any]]]:
    """The audit entries about them and their loans whose changes hold their name, each with
    its changes as they will read once the name is replaced."""
    loan_ids = [str(loan.id) for loan in loans]
    about = or_(
        and_(AdminAction.target_table == PROFILES, AdminAction.target_id == str(person.id)),
        and_(AdminAction.target_table == LOANS_TABLE, AdminAction.target_id.in_(loan_ids)),
    )
    rows = await db.scalars(select(AdminAction).where(about, AdminAction.changes.is_not(None)))
    found = []
    for row in rows:
        renamed, hit = _without_name(row.changes, person.display_name)
        if hit:
            found.append((row, renamed))
    return found


async def plan_erase(db: AsyncSession, person: Profile) -> ErasePlan:
    """The dry run: what the erase would delete, move, rename or keep without them, per table.
    Reads only."""
    tables = dict(Base.metadata.tables)
    plan = ErasePlan(person_id=person.id, access=access_of(person))
    pid = person.id

    if person.is_active:
        plan.blockers.append(PAUSE_FIRST)
    loans = await _loans_to(db, pid)
    still_open = sum(1 for loan in loans if loan_state(loan) in OPEN_LOAN_STATES)
    if still_open:
        discs = "1 disc is" if still_open == 1 else f"{still_open} discs are"
        plan.blockers.append(
            f"{discs} lent to them or asked for. Close {'it' if still_open == 1 else 'them'} "
            "on Loans first, so the app still knows where each disc is."
        )

    plan.lines.append(PlanLine(PROFILES, "deleted", 1))
    deleted = deleted_rows(pid)
    keys = profile_keys()
    for name in sorted(deleted):
        table = tables[name]
        theirs = [table.c[key.column] for key in keys if key.table.name == name]
        # Someone else's row: none of its people is this person (a reply to their trip).
        others = (
            func.count().filter(and_(*(column.is_distinct_from(pid) for column in theirs)))
            if theirs
            else literal(0)
        )
        count, other = (
            await db.execute(select(func.count(), others).select_from(table).where(deleted[name]))
        ).one()
        if count:
            plan.lines.append(PlanLine(name, "deleted", int(count), int(other or 0)))

    moved = await db.scalar(
        select(func.count()).where(
            AssignedReview.assigned_to == pid, AssignedReview.kind.not_in(DIARY_KINDS)
        )
    )
    if moved:
        plan.lines.append(PlanLine("assigned_reviews", "reassigned", int(moved)))
    if loans:
        plan.lines.append(PlanLine("loans", "renamed", len(loans)))
    naming = await _audit_naming(db, person, loans)
    if naming:
        plan.lines.append(PlanLine("admin_actions", "renamed", len(naming)))

    unlinking: dict[str, list[ColumnElement[bool]]] = {}
    for key in keys:
        if key.on_delete == "SET NULL" and (key.table.name, key.column) not in BY_HAND:
            unlinking.setdefault(key.table.name, []).append(key.table.c[key.column] == pid)
    for name in sorted(unlinking):
        kept = or_(*unlinking[name])
        if name in deleted:
            kept = and_(kept, not_(deleted[name]))
        count = await db.scalar(select(func.count()).select_from(tables[name]).where(kept))
        if count:
            plan.lines.append(PlanLine(name, "unlinked", int(count)))

    plan.lines.sort(key=lambda line: (EFFECTS.index(line.effect), line.table != PROFILES))
    return plan


async def erase(
    db: AsyncSession, person: Profile, admin: Profile, *, fingerprint: str
) -> ErasePlan:
    """Erase ``person`` in the caller's transaction, at the dry run's exact counts, and stage
    one audit row. Raises :class:`EraseRefused` with the reason the screen shows. The caller
    has locked the profile row and commits."""
    plan = await plan_erase(db, person)
    if plan.blockers:
        raise EraseRefused(plan.blockers[0])
    if plan.fingerprint != fingerprint:
        raise EraseRefused(PLAN_CHANGED)
    pid = person.id

    loans = await _loans_to(db, pid)
    for row, renamed in await _audit_naming(db, person, loans):
        row.changes = renamed
    if loans:
        await db.execute(
            update(Loan).where(Loan.borrower_profile_id == pid).values(borrower_name=ERASED_NAME)
        )
    await db.execute(delete(HealthCheck).where(HealthCheck.check_key.startswith(f"person:{pid}:")))
    await db.execute(delete(CraigNote).where(CraigNote.from_user_id == pid))
    await db.execute(
        delete(AssignedReview).where(
            AssignedReview.assigned_to == pid, AssignedReview.kind.in_(DIARY_KINDS)
        )
    )
    await db.execute(
        update(AssignedReview).where(AssignedReview.assigned_to == pid).values(assigned_to=admin.id)
    )
    # Their watchlists go on, looked after by whoever has been on each longest (AV2, #479).
    await hand_over_all(db, pid)
    await db.flush()
    # The database does the rest: every CASCADE key deletes, every SET NULL key lets go.
    await db.execute(delete(Profile).where(Profile.id == pid))

    db.add(
        AdminAction(
            id=uuid.uuid4(),
            user_id=admin.id,
            action_type="delete",
            target_table=PROFILES,
            target_id=str(pid),
            changes={"erased": {"access": plan.access, **plan.counts()}},
        )
    )
    return plan


class EraseRefused(Exception):
    """The erase did not start, for the reason given (shown to the admin as it is)."""
