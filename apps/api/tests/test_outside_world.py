"""The fake outside world's own guarantees — Batch 38.

The end-to-end suite and the cron-job cases are only worth running if nothing in them can
reach a real service or a real database. These cases start a Python process the way the suite
does (``apps/e2e/fakes`` on the path, ``MCU_OUTSIDE_WORLD=1``) and try to leave it.

They need no database: the code that arms the fake only reads the *name* of the database URL.
"""

from __future__ import annotations

import json
import subprocess
import sys
import textwrap
from decimal import Decimal
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
FAKES = REPO / "apps" / "e2e" / "fakes"
API = REPO / "apps" / "api"


def run(code: str, tmp_path: Path, database_url: str) -> subprocess.CompletedProcess[str]:
    env = {
        "PATH": "/usr/bin:/bin",
        "PYTHONPATH": f"{API}:{FAKES}",
        "MCU_OUTSIDE_WORLD": "1",
        "OUTSIDE_WORLD_DIR": str(tmp_path),
        "DATABASE_URL": database_url,
    }
    return subprocess.run(  # noqa: S603 - fixed interpreter, code from this file
        [sys.executable, "-c", textwrap.dedent(code)],
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


def logged(tmp_path: Path) -> list[dict[str, object]]:
    path = tmp_path / "log.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


LOCAL = "postgresql://postgres:postgres@localhost:5432/mcu_test"


@pytest.mark.parametrize(
    "url",
    [
        "postgresql://u:p@ep-cool-name-123.eu-west-2.aws.neon.tech/neondb?sslmode=require",
        "postgresql://postgres:p@containers-us-west-1.railway.app:5432/railway",
        "postgresql://u:p@db.example.com:5432/app",
    ],
)
def test_it_refuses_to_arm_against_a_database_that_is_not_a_throwaway(
    tmp_path: Path, url: str
) -> None:
    done = run("print('started')", tmp_path, url)
    assert done.returncode != 0
    assert "started" not in done.stdout
    assert "throwaway" in done.stderr or "refuses database host" in done.stderr


def test_it_arms_against_a_local_database(tmp_path: Path) -> None:
    done = run("print('started')", tmp_path, LOCAL)
    assert done.returncode == 0, done.stderr
    assert "started" in done.stdout


def test_a_call_to_a_host_nobody_faked_fails_and_is_written_down(tmp_path: Path) -> None:
    done = run(
        """
        import asyncio, httpx
        async def go():
            async with httpx.AsyncClient() as client:
                try:
                    await client.get("https://example.invalid/anything")
                except httpx.ConnectError as exc:
                    print("blocked:", exc)
        asyncio.run(go())
        """,
        tmp_path,
        LOCAL,
    )
    assert done.returncode == 0, done.stderr
    assert "blocked" in done.stdout
    assert [e["host"] for e in logged(tmp_path) if e["kind"] == "unfaked"] == ["example.invalid"]


def test_the_model_sdks_own_http_library_is_covered_too(tmp_path: Path) -> None:
    """The ``anthropic`` SDK brings its own ``httpx2``. Patching ``httpx`` alone let a real
    request out to api.anthropic.com during Batch 38's first chat case, so this is pinned."""
    done = run(
        """
        import asyncio, anthropic
        async def go():
            client = anthropic.AsyncAnthropic(api_key="not-a-key")
            reply = await client.messages.create(
                model="claude-sonnet-5", max_tokens=20,
                messages=[{"role": "user", "content": "hello"}],
            )
            print("answer:", reply.content[0].text)
        asyncio.run(go())
        """,
        tmp_path,
        LOCAL,
    )
    assert done.returncode == 0, done.stderr
    assert "answer: You asked: hello" in done.stdout
    hosts = {e["host"] for e in logged(tmp_path) if e["kind"] in {"call", "unfaked"}}
    assert hosts == {"api.anthropic.com"}
    assert not [e for e in logged(tmp_path) if e["kind"] == "unfaked"]


def test_a_second_message_carrying_an_sdk_only_field_is_refused_as_the_api_refuses_it(
    tmp_path: Path,
) -> None:
    """AI45-01: every follow-up failed with a 400 because a replayed text block carried
    ``parsed_output``. The recorded model says the same, so the e2e chat case can fail."""
    done = run(
        """
        import asyncio, anthropic
        async def go():
            client = anthropic.AsyncAnthropic(api_key="not-a-key")
            try:
                await client.messages.create(
                    model="claude-sonnet-5", max_tokens=20,
                    messages=[
                        {"role": "user", "content": "one"},
                        {"role": "assistant", "content": [
                            {"type": "text", "text": "answer", "parsed_output": None}]},
                        {"role": "user", "content": "two"},
                    ],
                )
            except anthropic.BadRequestError as exc:
                print("refused:", exc.status_code)
        asyncio.run(go())
        """,
        tmp_path,
        LOCAL,
    )
    assert done.returncode == 0, done.stderr
    assert "refused: 400" in done.stdout


def test_nothing_gets_out_by_a_raw_socket_or_a_name_lookup(tmp_path: Path) -> None:
    done = run(
        """
        import socket
        for attempt in (
            lambda: socket.create_connection(("192.0.2.1", 80), timeout=1),
            lambda: socket.getaddrinfo("example.invalid", 80),
        ):
            try:
                attempt()
            except OSError as exc:
                print("blocked:", type(exc).__name__)
        """,
        tmp_path,
        LOCAL,
    )
    assert done.returncode == 0, done.stderr
    assert done.stdout.count("blocked:") == 2
    assert len([e for e in logged(tmp_path) if e["kind"] == "unfaked"]) >= 2


def test_a_server_s_name_lookups_go_through_the_fake_whatever_loop_it_would_pick(
    tmp_path: Path,
) -> None:
    """The end-to-end API is uvicorn, which picks uvloop when it can import it; uvloop
    resolves names in libuv, past the fake's lookup backstop. On 19 Nov the real
    www.zavvi.com stopped resolving and the shop job's lookup failed for real."""
    done = run(
        """
        import asyncio
        from uvicorn.config import Config

        factory = Config(app="src.main:app", loop="auto").get_loop_factory()
        loop = factory() if factory is not None else asyncio.new_event_loop()
        print("loop:", type(loop).__module__)
        try:
            import uvloop  # noqa: F401
            print("uvloop: importable")
        except ImportError:
            print("uvloop: barred")
        print("zavvi:", loop.run_until_complete(loop.getaddrinfo("www.zavvi.com", 443))[0][4][0])
        """,
        tmp_path,
        LOCAL,
    )
    assert done.returncode == 0, done.stderr
    assert "uvloop: barred" in done.stdout
    assert "loop: asyncio" in done.stdout
    assert "zavvi: 93.184.216.34" in done.stdout, "the fake's public address, not a real lookup"


def test_recorded_model_tool_ids_are_unique_across_requests(tmp_path: Path) -> None:
    """Two chats must not collide on the real database's unique tool-use constraint."""
    (tmp_path / "scenario.json").write_text(
        json.dumps(
            {
                "anthropic": {
                    "rules": [
                        {
                            "lastUserContains": "tool fixture",
                            "toolUse": {
                                "name": "log_watch",
                                "input": {"title": "The Quiet Engine"},
                            },
                        }
                    ]
                }
            }
        )
    )
    done = run(
        """
        import asyncio, anthropic
        async def go():
            client = anthropic.AsyncAnthropic(api_key="not-a-key")
            ids = []
            for streaming in (False, True):
                for _ in range(2):
                    args = dict(model="claude-sonnet-5", max_tokens=100,
                                messages=[{"role": "user", "content": "tool fixture"}])
                    if streaming:
                        async with client.messages.stream(**args) as stream:
                            message = await stream.get_final_message()
                    else:
                        message = await client.messages.create(**args)
                    ids.extend(block.id for block in message.content if block.type == "tool_use")
            assert len(ids) == 4, ids
            assert len(set(ids)) == 4, ids
            assert all(value.startswith("toolu_e2e_") for value in ids)
            print("four unique tool uses")
        asyncio.run(go())
        """,
        tmp_path,
        LOCAL,
    )
    assert done.returncode == 0, done.stderr
    assert "four unique tool uses" in done.stdout


def test_recorded_model_answers_the_morning_key_check(tmp_path: Path) -> None:
    """AK1: the Models API gives the configured model's card, then the refusal a scenario names.

    The end-to-end job runs the morning check, so an unfaked ``GET /v1/models/<id>`` would be
    a 404 there, which the check reads as Anthropic no longer serving the model.
    """
    done = run(
        """
        import asyncio, json, os, pathlib, anthropic
        async def go():
            client = anthropic.AsyncAnthropic(api_key="not-a-key", max_retries=0)
            card = await client.models.retrieve("claude-sonnet-5")
            print("card:", card.id)
            scenario = pathlib.Path(os.environ["OUTSIDE_WORLD_DIR"], "scenario.json")
            scenario.write_text(json.dumps({"anthropic": {"modelInfo": {"status": 401}}}))
            try:
                await client.models.retrieve("claude-sonnet-5")
            except anthropic.AuthenticationError:
                print("refused: 401")
        asyncio.run(go())
        """,
        tmp_path,
        LOCAL,
    )
    assert done.returncode == 0, done.stderr
    assert "card: claude-sonnet-5" in done.stdout
    assert "refused: 401" in done.stdout
    asked = [entry for entry in logged(tmp_path) if entry["kind"] == "model-info"]
    assert [entry["model"] for entry in asked] == ["claude-sonnet-5", "claude-sonnet-5"]
    assert not [entry for entry in logged(tmp_path) if entry["kind"] in ("model", "unknown")]


def test_a_shops_sale_page_lists_the_scenarios_cards_as_the_sale_reader_reads_them() -> None:
    """AS3: the harness's Deals screenshot seeds sale cards through the app's own sale check,
    so the fake shop's sale page must be markup the real reader reads, picture and RRP too."""
    import httpx

    from src.services.scraping.builtins import applied_scraper_config, deals_config_for
    from src.services.scraping.deals import extract_deals
    from tests.outside_world import shops

    card = {"title": "Harbour Lights (1961) Blu-ray", "price": "12.00", "was": "24.99"}
    sale = {"sales": {"www.zavvi.com": [{**card, "image": "/images/as3/harbour-lights.jpg"}]}}

    class Scenario:
        def scenario(self) -> dict[str, object]:
            return sale

    zavvi = deals_config_for("Zavvi")
    config = applied_scraper_config("Zavvi")
    assert zavvi is not None and config is not None
    url = str(zavvi["url"])
    page = shops.handle(httpx.Request("GET", url), Scenario())
    [deal] = extract_deals(page.text, config, page_url=url)
    assert deal.title == card["title"]
    assert (deal.price, deal.was_price) == (Decimal("12.00"), Decimal("24.99"))
    assert deal.image_url == "https://www.zavvi.com/images/as3/harbour-lights.jpg"
    # A search on the same shop is still a search, and a shop with no sale has no cards.
    search = shops.handle(httpx.Request("GET", "https://www.zavvi.com/search?q=heat"), Scenario())
    assert "No results found." in search.text
    other = deals_config_for("Second Sight")
    assert other is not None
    quiet = shops.handle(httpx.Request("GET", str(other["url"])), Scenario())
    assert extract_deals(quiet.text, config, page_url=str(other["url"])) == []


def test_a_shops_sale_page_can_name_its_multibuy_and_strike_a_price_that_is_no_rrp() -> None:
    """AS4: the Deals pictures need a card of each kind, so the fake Arrow names its multibuy
    in the breadcrumb and the fake 101 Films strikes its own "was", each as its reader reads it."""
    import httpx

    from src.services.scraping.builtins import applied_scraper_config, deals_config_for
    from src.services.scraping.deals import extract_deals, listing_offer
    from tests.outside_world import shops

    card = {"title": "Harbour Lights (1961) Blu-ray", "price": "12.00", "was": "24.99"}

    class Scenario:
        def scenario(self) -> dict[str, object]:
            named = {"breadcrumb": "3 for £45 on selected Blu-rays", "cards": [card]}
            return {"sales": {"www.arrowfilms.com": named, "101-films-store.com": [card]}}

    for shop, offer in (("Arrow Video", "3 for £45"), ("101 Films", None)):
        sale, config = deals_config_for(shop), applied_scraper_config(shop)
        assert sale is not None and config is not None
        url = str(sale["url"])
        page = shops.handle(httpx.Request("GET", url), Scenario())
        [deal] = extract_deals(page.text, config, page_url=url)
        assert (deal.price, deal.was_price) == (Decimal("12.00"), Decimal("24.99")), shop
        assert listing_offer(page.text) == offer


def test_a_letterboxd_diary_is_the_feed_the_sync_reads_and_empty_by_default() -> None:
    """AS5 (UX62-05): the harness syncs a member's diary through the app's own reader. Unless a
    case says otherwise the feed holds nothing, as Letterboxd's does for a private diary, a name
    nobody has, or nothing logged yet."""
    import httpx

    from src.services.letterboxd.feed import feed_url, parse_feed
    from tests.outside_world import letterboxd

    viewing = {"viewing": 9000001, "title": "Heat & Dust", "year": 1983, "watched": "2026-12-20"}

    class Scenario:
        def scenario(self) -> dict[str, object]:
            return {"letterboxd": {"diaries": {"robin_watches": [{**viewing, "rating": 4.0}]}}}

    [entry] = parse_feed(
        letterboxd.handle(httpx.Request("GET", feed_url("robin_watches")), Scenario()).text
    )
    assert (entry.viewing_id, entry.title, entry.year) == ("9000001", "Heat & Dust", 1983)
    assert str(entry.rating) == "4.0"
    empty = letterboxd.handle(httpx.Request("GET", feed_url("someone_else")), Scenario())
    assert empty.status_code == 200 and parse_feed(empty.text) == []
    elsewhere = httpx.Request("GET", "https://letterboxd.com/film/heat/")
    assert letterboxd.handle(elsewhere, Scenario()).status_code == 404
