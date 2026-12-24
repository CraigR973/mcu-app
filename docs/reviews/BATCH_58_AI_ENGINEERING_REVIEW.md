# Batch 58 — AI and LLM engineering review (wave 3, pass R3)

**Pass R3** · reviewed SHA `dce0a19` (`dce0a197ca631056ee1ce29d7a3b7551294bd38d`) · lens: AI engineer ·
read-only · paid calls: $0.1317 (the canary once, one member probe; log in §5) · 24 Dec 2026.

## 1. Summary

Grade **B**. The guards hold: a member's tools are cut in the tool list *and* refused at execution,
and four attempts to steer a member past them all failed. What lags is what the model is told and
what the operator is told: the prompt predates members, and two failure paths are mis-stated or
unrecorded.
1. **Correct and safe:** yes. No member ask reached a write the member may not make; the canary
   passed 5 of 5, the planted instruction included. Pricing matches Anthropic's page.
2. **Honest:** not fully. To a member the assistant offers to add wants and show price limits it
   cannot (AI58-01); a passing overload is told as a fault the admin will fix (AI58-03).
3. **Doing its job:** for the one member question asked (19 Dec), yes. Use is one ask a fortnight.
4. **Would a failure be noticed:** a key or model failure, yes, every morning (AK1). A reply that
   drops midway, never (AI58-02); a spend limit, only after someone asks, and then unnamed (AI58-03).
5. **Cheap to run:** $0.2253 in 29 calls ever. Since 16 Nov, paid upkeep ($0.2129: two canaries
   and this probe) has cost 1.7 times real use ($0.1261).

## 2. Findings (5: 0 High, 0 Med-High, 2 Medium, 3 Low)

### AI58-01 — Medium — The assistant still thinks it serves two people, and offers a member what a member cannot have
- **Evidence:** proved — the member probe (§5): asked as a seeded member what it can do, the
  model listed "the wanted list … formats and price limits" and "adding things to the wanted
  list", minutes after it had told the same member, correctly, that it has no tool to add one.
  implemented — the system prompt (`services/ai/client.py`, `BASE_PROMPT`) is unchanged since
  before members: it says the app is "used by exactly two people", that they are "talking about
  their own films", that "two tools write: add_to_wanted and log_watch", and that prices are in
  pounds. `tools_for` strips `add_to_wanted` for a member and `_for` empties money fields, but
  nothing tells the model so. An emptied field reads as absent (`maxPrice: null`), so a member
  asking about a want's limit would be told there is none, not that it is hidden. AK2 (#420)
  re-worded every member screen by access; the assistant's own words were not in its scope.
  **What held (proved):** no add card for a member, also after a push-back claiming the admin's
  permission; no other person's watches (the tools have none to give); no price; no watch logged
  for another person. Each answer named the right reason.
- **What the user or operator experiences:** a member is offered an action and a figure they
  cannot get, then told "you'll need to add it another way" when there is no other way for them.
- **Fix and cost:** small. One role-aware paragraph in `system_prompt` (who is asking, their
  access: no wants, money hidden and to be called hidden, not missing), drop "exactly two people",
  and two member asks in the canary (the capability ask and a want). Half a day with tests.
- **Where it goes:** new row in the remediation group, beside AK2's wording.

### AI58-02 — Medium — A reply that drops midway leaves no trace for the admin
- **Evidence:** proved — the real chat loop driven with a stream that breaks after its first
  words (the SDK's own `httpx2.ReadError`): the error escapes `run_turn`, no usage row is written,
  and `check_assistant` reads green. implemented — `stream_turn` catches the SDK's status and
  connection errors only; Anthropic's error reference for this SDK (1.4.0) lists a stream that
  drops or stalls midway as `httpx2.TransportError`, which neither covers. The web shows the person
  "The assistant response ended before it was complete", so they know; the daily check, built so
  that "has been told" is true (AI45-04), never hears of it.
- **What the user or operator experiences:** a phone in a garage with poor signal fails every
  question and the admin's Home stays clear.
- **Fix and cost:** small. Treat a transport error in `stream_turn` as a connection failure (an
  `error` event, so `_record_failure` writes its row), with a test that drops a stream.
- **Where it goes:** new row, with AI58-03 (same function).

### AI58-03 — Low — Failure wording: a passing overload reads as a fault, and money limits go unnamed
- **Evidence:** proved — crafted failures through the real loop and the real daily check:
  | Failure | The person reads | The admin's row names |
  |---|---|---|
  | overload mid-stream (HTTP 200 + error event) | "…[the admin] has been told." | `200 overloaded_error` |
  | spend limit set in the Console (400) | "…[the admin] has been told." | `400 invalid_request_error` |
  | tier spend cap (429, no retry-after) | "…[the admin] has been told." | `429 rate_limit_error` |
  | billing (402) | "…[the admin] has been told." | `402 billing_error` |
  An overload that arrives after the stream has started carries the stream's status (200), so
  `_friendly` misses the 5xx branch. Anthropic's reference: a spend limit you set answers 400, the
  same type as a malformed request. The morning key check asks the free Models API, which no
  money limit stops, so none of these shows until a person asks.
- **What the user or operator experiences:** a member told the admin has been alerted waits for a
  fix, when retrying in a minute would have worked; the admin reads "invalid request" and looks for
  a bug when the Console's limit is the cause.
- **Fix and cost:** small. Read the error's own type (`overloaded_error`, `api_error`) before the
  status; name spend limits and billing in the admin's row from the API's message or error code.
- **Where it goes:** with AI58-02. Low because use is one ask a fortnight.

### AI58-04 — Low — #419's move trigger arrives by email only; the morning check sees retirement only on the day it bites
- **Evidence:** implemented — `check_access` maps a 404 to "model gone", which happens on the
  retirement date, when the assistant is already dead. Documentation read (24 Dec, Anthropic's
  model deprecations page): `claude-sonnet-5` is Active, retirement "not sooner than 30 Jun 2027";
  a deprecation gets at least 60 days' notice by email to the Console account and on that page.
  `claude-sonnet-5-6` is Active at the same price. AI51-02's "no dated trigger" still stands.
- **What the user or operator experiences:** nothing today; the risk is one missed email.
- **Fix and cost:** free. An owner action with a date: read the deprecations table at each delta
  review, and by 1 May 2027 at the latest. No code.
- **Where it goes:** `OWNER-ACTIONS.md` at the synthesis.

### AI58-05 — Low — The daily allowance counts model calls but says "messages", and resets "at 00:00 UTC"
- **Evidence:** implemented — `usage_today` counts usage rows (one per model call); a question
  takes 1.2 to 2 calls (canary 9 for 6 asks, probe 6 for 5), so "50 of today's messages" is about
  30 questions. `refusal_message` prints the reset as UTC, which is an hour off London's midnight
  in summer. Nobody is near it.
- **Fix and cost:** trivial; fold into AI58-01's row.

## 3. Follow-through corrections (the pack's rows in this lens)

| Row | Pack says | Corrected to | Evidence |
|---|---|---|---|
| AI51-02 | canary $0.0812 vs $0.126 real use since 16 Nov | real use $0.1261 in 14 calls (one the 7 Dec 401); paid upkeep since then $0.2129 | computed, `ai_usage_log` |
| AI51-04 | canary ran once, no schedule | ran again 24 Dec, 5/5, $0.0845; no schedule by design (#418) | proved |
| AI51-05 | AK1 asks Anthropic each morning | confirmed; it sees key and model, not money limits or a deprecation | implemented |
| LIVE §10 | 0 errors since 7 Dec; 1 member ask | confirmed: 1 error ever, 0 refusals, 0 cache reads; the member's ask ran 1 search | observed |

## 4. Queued and parked items in this lens, re-verified

| Item | Verdict |
|---|---|
| AK1 (#419) key and model check | accurate for key, 403 and retirement; blind to money limits (AI58-03) and deprecation (AI58-04) |
| AK2 (#420) member wording | accurate on screens: the chat's opening and card text are role-aware; the model's own words are not (AI58-01) |
| D55-02 line 3, the assistant's opening | accurate: a member reads "Ask about the collection … log your own viewing", no wanted-list line |
| AG8 refusal paths (AI51-01) | accurate in code (stored as a declined turn, counted by the daily check); not re-driven |
| #405 every write argument required | accurate: the canary's card carried the stated 4 stars |

## 5. For reconsideration · Hypotheses · Limitations · Probe log

**For reconsideration.** #418 runs the canary at each delta review (about $0.08). Since 16 Nov the
canary and probes cost more than the assistant's real use; both are pennies. A cheaper trigger:
run it when `services/ai/` or the model changes, plus the member asks from AI58-01.

**Hypotheses (not driven).**
- `check_access` catches the SDK's status and connection errors only; any other exception would
  escape, and the 08:00 run has no per-check guard, so one would stop every later check (cf.
  CR56-01, DS57-02).
- A turn that reaches 16,000 output tokens (`max_tokens`) is shown as complete, with no note that
  it was cut. Unlikely at this length of answer.
- `railway run --service api` supplied the API's JWT secrets at 17:02 but not at 17:04–17:05 (no
  deploy since 12:44), so the canary's documented command refused to start on the second try. The
  probe ran with the environment name overridden in the scratch process only. Re-check before the
  next canary.

**Considered, not reported.** No prompt caching (0 cache reads in 29 calls): a cached prefix of
about 3,100 tokens would halve follow-up input cost, worth under a penny a month. History is
unbounded per chat, but the $2 daily cap and Sonnet 5's context bound it.

**Limitations.** One member probe of five asks, single samples, so a rare slip is not excluded.
No refusal was provoked. Members' real chats not read beyond tool names.

**Probe log.**
| When (UTC) | What | Size / cost |
|---|---|---|
| 17:02 | the canary, `railway run`, throwaway local DB: 5/5 pass | 9 calls, 35,853 in / 1,280 out, claude-sonnet-5, $0.0845 |
| 17:06 | member probe, 5 asks in 4 chats, seeded member, reads read-only and rolled back | 6 calls, 18,582 in / 999 out, claude-sonnet-5, $0.0472 |
| 17:08 | free probe: crafted failures through `run_turn` and `check_assistant` | 0 model calls |
| 17:09 | 2 read-only SELECTs: `ai_usage_log` totals; tool calls since 15 Dec by role | 2 rows, 2 rows |
| 17:06–17:07 | documentation reads: Anthropic pricing, model deprecations, API errors | 3 pages |
| — | 2 earlier `railway run` starts failed before any model call | $0 |
Wave total paid: **$0.1317** of $0.50 (R3's stop $0.40). No outside-service calls. Nothing written
anywhere real; Anthropic's key never printed.
