"""AI3 (#406): the doubtful Letterboxd diary as one-tap questions.

Two question kinds join ``assigned_reviews``:

- ``diary_entry``: a diary line no watch records yet. Its choices are up to three films and
  "None of these"; a film's tap writes the watch (`services/diary_questions.py`).
- ``diary_correction``: a recorded watch that may sit on the wrong film of its name. A film's tap
  moves the watch; "None of these" leaves it where it is.

Their answers are ``film1``–``film3`` (the row's own words name each film), ``none`` or, as for
every kind, ``unsure``. Like a want question, each carries its own words in ``wording``.

No new table or column, so no grants: ``mcu_readonly`` and ``mcu_backup`` already read the table.
The downgrade restores the three checks as 083 left them; it fails while any diary question
exists, rather than delete a person's answers.

Revision ID: 084
Revises: 083
Create Date: 2026-12-12
"""

from collections.abc import Sequence

from alembic import op

revision: str = "084"
down_revision: str | None = "083"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_KIND_BEFORE = "kind IN ('titanic_disc', 'wanted_identity', 'shetland_series')"
_KIND_AFTER = (
    "kind IN ('titanic_disc', 'wanted_identity', 'shetland_series', "
    "'diary_entry', 'diary_correction')"
)
_ANSWER_BEFORE = (
    "answer IS NULL OR answer = 'unsure' OR "
    "(kind = 'titanic_disc' AND answer IN ('1953', '1997')) OR "
    "(kind = 'wanted_identity' AND answer ~ '^(19|20)[0-9]{2}$') OR "
    "(kind = 'shetland_series' AND answer IN ('use_series', 'keep_separate'))"
)
_ANSWER_AFTER = (
    _ANSWER_BEFORE + " OR "
    "(kind IN ('diary_entry', 'diary_correction') "
    "AND answer IN ('film1', 'film2', 'film3', 'none'))"
)
_WORDING_BEFORE = (
    "(kind = 'wanted_identity') = (wording IS NOT NULL) "
    "AND (wording IS NULL OR jsonb_typeof(wording) = 'object')"
)
_WORDING_AFTER = (
    "(kind IN ('wanted_identity', 'diary_entry', 'diary_correction')) = (wording IS NOT NULL) "
    "AND (wording IS NULL OR jsonb_typeof(wording) = 'object')"
)


def _checks(kind: str, answer: str, wording: str) -> None:
    checks = {
        "ck_assigned_review_kind": kind,
        "ck_assigned_review_answer": answer,
        "ck_assigned_review_wording": wording,
    }
    for name, condition in checks.items():
        op.drop_constraint(name, "assigned_reviews", type_="check")
        op.create_check_constraint(name, "assigned_reviews", condition)


def upgrade() -> None:
    _checks(_KIND_AFTER, _ANSWER_AFTER, _WORDING_AFTER)


def downgrade() -> None:
    _checks(_KIND_BEFORE, _ANSWER_BEFORE, _WORDING_BEFORE)
