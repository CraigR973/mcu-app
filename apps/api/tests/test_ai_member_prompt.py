"""AS5 (AI58-01, AI58-05): the assistant is told who is asking and what their access allows,
counts no people and names no owner, and the allowance says what it counts and when it resets.

The member probe (wave 3, R3) asked as a seeded member what the assistant could do: it listed
"the wanted list … formats and price limits" and "adding things to the wanted list", minutes
after it had said, correctly, that it had no tool to add one. Nothing in the prompt said so.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from src.models.profile import UserRole
from src.services.ai.caps import UsageToday, local_day_bounds
from src.services.ai.client import BASE_PROMPT, access_paragraph, system_prompt

TODAY = date(2026, 12, 25)


def _flat(text: str) -> str:
    return " ".join(text.replace("**", "").split())


class TestTheMemberParagraph:
    def test_a_member_is_told_they_add_no_wants_and_who_can(self) -> None:
        prompt = _flat(system_prompt("Member One", TODAY, UserRole.member))

        assert "You are talking to Member One." in prompt
        assert "Member One is a member." in prompt
        assert "You have no tool to add a want for a member" in prompt
        assert "there is no other way for them to add one" in prompt
        assert "someone with full access can add it for them" in prompt
        assert "never offer one adding a want, price limits, deals or listings" in prompt

    def test_a_member_is_told_money_is_hidden_not_missing(self) -> None:
        prompt = _flat(system_prompt("Member One", TODAY, UserRole.member))

        assert "Money is hidden from your tools for a member" in prompt
        assert "An empty money field is hidden, not missing" in prompt
        assert "never that there is no price or no limit" in prompt

    def test_the_paragraph_comes_after_the_person_and_before_the_date(self) -> None:
        prompt = system_prompt("Member One", TODAY, UserRole.member)

        person = prompt.index("You are talking to Member One.")
        access = prompt.index("Member One is a member.")
        day = prompt.index("Today is Friday 25 December 2026.")
        assert person < access < day

    @pytest.mark.parametrize("role", [UserRole.viewer, UserRole.admin])
    def test_full_access_is_told_it_has_wants_and_money(self, role: UserRole) -> None:
        prompt = _flat(system_prompt("Someone", TODAY, role))

        assert "they can add to the wanted list" in prompt
        assert "see prices and values" in prompt
        assert "is a member" not in prompt
        assert "hidden" not in prompt

    def test_every_role_has_a_paragraph(self) -> None:
        for role in UserRole:
            assert access_paragraph("Someone", role).startswith("Someone ")

    def test_without_a_role_the_prompt_says_nothing_of_access(self) -> None:
        """The single-turn ask's callers outside the app (none today) keep the old prompt."""
        assert system_prompt("Someone", TODAY) == "\n\n".join(
            [BASE_PROMPT, "You are talking to Someone.", "Today is Friday 25 December 2026."]
        )


class TestTheBasePrompt:
    def test_it_counts_no_people(self) -> None:
        flat = _flat(BASE_PROMPT).lower()

        assert "exactly two" not in flat
        assert "two people" not in flat

    def test_it_names_no_owner(self) -> None:
        """The app's own name stays; the two owners' names in its first line went (AS5)."""
        flat = _flat(BASE_PROMPT).replace("Mark's Cinematic Universe", "")

        assert "Craig" not in flat
        assert "Mark" not in flat

    def test_it_offers_only_what_a_tool_can_do(self) -> None:
        assert "never offer a person something no tool of yours can do" in _flat(BASE_PROMPT)

    def test_it_says_the_allowance_counts_calls_and_resets_at_uk_midnight(self) -> None:
        flat = _flat(BASE_PROMPT)

        assert "daily allowance of assistant calls (one question can take more than one)" in flat
        assert "Both reset at midnight, UK time" in flat
        assert "UTC" not in flat


def _usage(*, messages: int = 0, cost: str = "0", zone: str = "Europe/London") -> UsageToday:
    return UsageToday(
        messages=messages,
        cost_usd=Decimal(cost),
        message_cap=50,
        cost_cap_usd=Decimal("2.00"),
        resets_at_utc=datetime(2026, 7, 1, 23, 0),
        timezone=zone,
    )


class TestTheAllowance:
    def test_the_call_cap_says_calls_and_uk_midnight(self) -> None:
        assert _usage(messages=50).refusal_message() == (
            "You have used all 50 of today's assistant calls "
            "(one question can take more than one). They reset at midnight, UK time."
        )

    def test_the_spending_cap_says_uk_midnight_not_utc(self) -> None:
        """In summer the old line said "23:00 UTC" for a British midnight."""
        message = _usage(cost="2.00").refusal_message()

        assert message == "Today's spending limit of $2.00 has been reached. It resets at midnight, UK time."
        assert "UTC" not in (message or "")

    def test_another_zone_says_its_own_midnight(self) -> None:
        message = _usage(messages=50, zone="America/New_York").refusal_message() or ""

        assert message.endswith("They reset at midnight (America/New_York time).")

    def test_under_the_caps_there_is_nothing_to_say(self) -> None:
        assert _usage(messages=49, cost="1.99").refusal_message() is None

    def test_the_reset_is_londons_midnight_in_summer(self) -> None:
        """The instant behind the words: 23:00 UTC on 30 Jun is midnight on 1 Jul in London."""
        from zoneinfo import ZoneInfo

        _, end = local_day_bounds(
            datetime(2026, 6, 30, 12, 0, tzinfo=UTC).replace(tzinfo=None),
            ZoneInfo("Europe/London"),
        )
        assert end == datetime(2026, 6, 30, 23, 0)
