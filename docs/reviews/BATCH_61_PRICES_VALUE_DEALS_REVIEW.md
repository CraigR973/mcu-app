# Batch 61 — Prices, value and deals (wave 3, pass R6)

**Pass R6** · reviewed SHA `dce0a19` · lens: a dealer and price analyst in the UK 4K/Blu-ray
collectables market, with a consumer-protection eye · read-only · paid calls: none · shop pages:
none (robots files and legal sources read as documentation). People are named by role only: the
admin, the keeper (full access) and the members (four, since 18–19 Dec).

## 1. Summary
Grade **B−**. AP1 reads three shops' sale pages carefully and its owned-format rule holds on every
live deal, but what reaches the screen is weaker than the run reports said: 264 of the 287 shop
deal cards show a blank poster although every row stores the shop's picture (MK61-01), and each
"was" price is shown struck through with a green percentage whatever it is, including Arrow's RRP
and a Second Sight price unchanged for three months (MK61-02). Tonight an eBay find of a different
film went to the admin and the keeper as a 61% deal (MK61-03).
1. **Correct and safe:** 0 of 23 matched shop deals is a film owned in the same or a better
   format; one wrong-film eBay push (MK61-03); one disc linked to its namesake (MK61-05).
2. **Honest with its user:** "with pictures" was judged on a column the page never draws
   (MK61-01); a percentage off an RRP or a stale compare-at price reads as a sale (MK61-02);
   members see an estimate with no date (MK61-07).
3. **Doing its job:** AP1 adds 256 discs a night; Arrow's are read to the page cap, so a rotating
   120 of a longer sale (MK61-04); the wanted-based half finds nothing because nothing is wanted
   (MK61-06, settled cause).
4. **Would a failure be noticed:** DS57-01 stands; the page cap is hit silently (MK61-04).
5. **Run and changed cheaply:** all fixes are an hour to half a day; no outside cost.

## 2. Findings (7: 0 High, 0 Med-High, 3 Medium, 4 Low)

### MK61-01 — Medium — The shops' pictures are stored but never drawn: 264 of 287 sale cards show a blank poster
- **Evidence:** implemented — the deals API sends `imageUrl` (`routers/deals.py`) and the shared
  schema parses it, but the deal card draws only `<Poster path={deal.posterPath}>`, the TMDB
  poster of a *matched* film, else `/placeholder-poster.svg` (`DealsPage.tsx`, `posterUrl`).
  No web component reads `imageUrl` for a deal; it has been so since Batch 22 (`c190129`).
  observed — live shop deals by matched film: 101 Films 2 of 151, Arrow 20 of 135, Second Sight
  1 of 1; all 287 carry an `image_url`. So 149 of 101 Films' cards and 115 of Arrow's show the
  placeholder. #442 recorded "Posters, not met for 101 Films: 0 of 140 have an `image_url`";
  #443 fixed the reader and read back "256 of 256 with a distinct picture", and STATUS and
  OWNER-ACTIONS §1e were ticked on that count, "Not seen on a phone".
- **What the user or operator experiences:** the Deals page is a column of grey placeholders with
  a shop's product name beside each: the picture that tells a boutique edition from a plain one
  is missing for nine cards in ten. The two fixes to make pictures appear changed nothing anyone
  sees, and the acceptance line says they did.
- **Fix and cost:** draw the stored picture when there is no TMDB poster (lazy, no referrer, the
  placeholder on error); a web test that a shop deal with no film shows its own picture; read
  back on a phone. About an hour. The pictures are the shops' own CDN addresses, shown to two
  people beside a link to the shop; the robots files of both shops allow their sale pages (§5);
  copying the images is not needed. Re-open OWNER-ACTIONS §1e until a phone shows them.
- **Where it goes:** new row in the remediation group, first in the deals package.

### MK61-02 — Medium — Every shop "was" price is shown as a saving, including Arrow's RRP and a price unchanged for three months
- **Evidence:** implemented — `deal_backed` returns true for any shop deal ("a shop's own 'was'
  price always is [firm], being the shop's"), so every shop card gets the green `−N%` badge and
  a struck-through "was"; the feed is ordered by `discount_percent`. Arrow's "was" reader is its
  `data-product-price='rrp'` span on two multibuy listings (`builtins.py`), and the multibuy
  itself (3 for £45, 2 for £40) is not stored (#224, #440). observed — all 135 Arrow deals are
  £18 against £24.99/£19.99 or £25/£22 against £29.99. computed — the app's own shop prices
  (`price_checks`, 25 Sep–24 Nov, the per-want search) cover 4 of tonight's live deals:
  | Deal shown | Earlier prices the app recorded |
  |---|---|
  | 4K, £18, was £22 (101 Films) | £22 on 27 checks, 12 Oct–18 Nov: genuine |
  | Blu-ray, £10, was £17 (101 Films) | £17 on 32 checks, £10 on 11 (24 Oct–3 Nov): genuine, recurring |
  | 4K, £25, was £29.99 (Arrow) | £25 on every check, 3–14 Oct: the everyday price against RRP |
  | 4K, £17.99, was £24.99 (Second Sight) | £17.99 on 36 checks, 4 Oct–24 Nov; recorded at £17.99 on 28 Sep (#224) |
  Two of four "savings" are the shop's usual price. Small sample: only discs once on the Wanted
  list have a history; the rest cannot be judged from stored rows.
- **The standard:** the CMA's price-reduction compliance advice (29 Mar 2023, carried into its
  DMCC Act guidance, CMA207) calls a comparison misleading when the lower price has run "for
  some time" (Example 9) and requires the higher price be "a genuine and realistic selling
  price" (Example 10, fn 8); s.226 of the DMCC Act 2024 is the misleading-actions provision. RRP
  comparisons are covered by the CTSI's pricing-practices guide, which was not read (gov.uk
  returned 404 for the address tried): weak on RRP specifically. The app is not the trader:
  s.225(3) makes a trader someone acting for business purposes, and the app shows the shops'
  claims privately to two people. The shops carry the legal risk; the app carries the honesty
  risk to its own users, because it adds the badge and the ranking.
- **What the user or operator experiences:** Arrow's whole offer reads as "28% off" when the
  disc is at Arrow's usual price and the real saving is the multibuy the card never mentions; a
  Second Sight disc has read "−28%" since September. The top of the page is the biggest claimed
  discount, not the best price.
- **Fix and cost:** label an RRP as "RRP £x" (no strike, no green badge); name the multibuy on
  Arrow's cards ("3 for £45: £15 each"); badge a shop "was" only when the app has itself seen
  the higher price at that shop in the last 28 days, otherwise "the shop says was £x"; show "at
  this price since <first seen>" once a deal has been seen unchanged for 28 days. Keeping one
  price a night per sale address is a small table. Half a day with tests.
- **Where it goes:** new row after MK61-01. For reconsideration: AG6 (#399) made eBay's figures
  earn their percentage; shops were exempted by a code comment, not a decision.

### MK61-03 — Medium — A different film went out tonight as a 61% eBay deal
- **Evidence:** observed — 24 Dec 18:23: a listing for "Night of the Living Dead 3D -
  Re-animation" (a later, separate film) was matched to the 1968 film, judged against that
  disc's 5 observed sales (£16.71), stored at −61% with the badge, and pushed to the admin and
  the keeper (two `deals` notifications, both sent), and it is live on the page. proved — the
  eBay matcher's subtitle rule (`ebay/matching._subtitle_after`), run on the real title, returns
  no subtitle because it stops at the first format word and "3D" stands before "Re-animation";
  the same title without "3D" returns the subtitle and would be refused.
- **What the user or operator experiences:** a push that looks like the year's best bargain on
  a classic, for a different film. The title on the card gives it away to a careful reader; no
  money moves. One of 20 deal pushes since 18 Dec; the same failure shape as MK47-01.
- **Fix and cost:** treat "3D" (and any format word immediately followed by a content word) as
  part of the window, not its end, when the film has no 3D release; a test with this title and
  with a genuine "3D Blu-ray" of a film that had one. About an hour. Not fast lane: no money,
  two people, the card shows the title, and the find expires within days.
- **Where it goes:** new row in the deals package.

### MK61-04 — Low — Arrow's sale is read to the five-page cap every night, and the cap is hit silently
- **Evidence:** observed (Railway, the deployment live at 03:00) — 24 Dec: Arrow "pages=10
  found=120 stopped=None"; 23 Dec the same 10 pages and 120. 120 is exactly two listings × five
  pages × twelve cards. implemented — `read_sale_pages` ends the loop at `MAX_SALE_PAGES` with no
  `stop_reason`, so a sale longer than five pages reads as complete. computed — 31 of the 135
  Arrow deals were seen on 23 Dec and not on 24 Dec while 7 were new on 24 Dec: the first 120
  rotate, and each rotated-out disc leaves the page two days later.
- **What the user or operator experiences:** Arrow's offer on the page is a nightly sample of
  the multibuy, not the multibuy; a disc can appear, vanish and return. Nobody is told the read
  stopped at the cap.
- **Fix and cost:** set `stop_reason` ("stopped at the 5-page limit; the sale may be longer")
  when the last allowed page still yielded new cards, and count it in DS57-01's per-shop row;
  whether to raise the cap is the owner's (politeness, #438). Half an hour.
- **Where it goes:** fold into DS57-01's row.

### MK61-05 — Low — A shop title with no year can link a disc to its namesake
- **Evidence:** observed — Arrow's "Candyman Blu-ray" is matched to the 2021 film; the catalogue
  holds the 1992 film too, and Arrow's release is the 1992 one. implemented — `match_to_film`
  applies the year rule only when the title has a year, and among equal-sized matches keeps the
  first the database returns (`best_size` strictly greater). Neither film is owned, so no
  owned-format decision went wrong; with an owned namesake one could.
- **What the user or operator experiences:** the card links to the wrong film page and poster.
- **Fix and cost:** when two catalogued films match equally and the title has no year, keep the
  deal unmatched (as #151 prefers) rather than pick one. A test. Half an hour.
- **Where it goes:** with MK61-03.

### MK61-06 — Low — With Wanted empty, deals find only upgrades, and nothing says so
- **Evidence:** observed — 0 live wants since 24 Nov 18:47 (settled: the agents' test wants
  removed, #396); the nightly per-want shop search has written `attempted 0` for 30 nights, the
  last `price_checks` row is 24 Nov; the eBay scan's candidates are "wanted or upgraded_by"
  (`ebay_watch/scan.py`), so all 107 eBay finds since 10 Dec are upgrades of owned films.
  implemented — sale deals never push (`deals_runner` queues nothing); the 20 deal pushes since
  18 Dec are all eBay.
- **What the owner loses:** a push when a shop or eBay offers a film not yet owned below a set
  price: the only alert that serves "buy something new". It costs nothing idle (no requests).
- **Fix and cost:** keep the code; one line on Deals and Wanted ("Nothing is on Wanted, so only
  upgrades are searched"). Ten minutes. Whether to use Wanted again is the owner's.
- **Where it goes:** with R7's Deals findings, or defer.

### MK61-07 — Low — The members' collection estimate carries no date
- **Evidence:** implemented — `/collection/value/summary` (#428) returns total and coverage but
  drops `checkedFrom`/`checkedTo`, which the full-access response carries; Home shows
  "≈ £x · N of M physical copies priced" and the method text. observed — the stored estimates
  were checked between 29 Oct and 24 Dec (1,321 priced, 496 sales-backed); price paid is
  recorded for 32 of 1,949 copies, which Home states.
- **What a member experiences:** a figure that reads as today's, with no way to tell its age.
  Otherwise the three figures say what they are.
- **Fix and cost:** add "checked 29 Oct – 24 Dec" to the summary and the card. Half an hour.
- **Where it goes:** with MK61-01.

**Holds (checked, no finding):** the owned-format rule — of 23 matched live shop deals, 14 are
upgrades (4K over Blu-ray or download, Blu-ray over download) and 9 unowned; the 2 unmatched
deals naming an owned film are a different film (year rule) and an old Zavvi upgrade. "(BLU)"
and "Dual Format" are read as Blu-ray. Stale rows do not reach the page: `live_deal` hides a
shop deal two days after it was last seen, so Zavvi's 6 left the page in early October and the
31 Arrow rows leave at 03:02 on 25 Dec, each labelled "Seen 23 Dec" until then. CT60-03 does not
touch "already owned": the rule reads each copy's current `formats`. eBay's yardstick (#394)
was read from stored rows only.

## 3. Follow-through corrections
| Row | Pack says | Corrected to | Evidence |
|---|---|---|---|
| §7 item 7 | Zavvi's 6 and 31 Arrow deals still read live | rows have no expiry, but the page hides them two days after last seen; Arrow's 31 show until 25 Dec 03:02 | `live_deal`, `SHOP_DEAL_FRESH_FOR` |
| LIVE §6 "Images missing 0" | every deal carries a picture | carries one in the row; 23 of 287 show one on the page | MK61-01 |
| #443 / STATUS 23 Dec | "256 of 256 with a distinct picture", §5.9 met | column only; OWNER-ACTIONS §1e should re-open | MK61-01 |
| §5 Wanted/shop search | not met since 24 Nov | cause settled (#396); eBay scans upgrades only | MK61-06 |

## 4. Queued and parked items in this lens, re-verified
| Item | Verdict |
|---|---|
| AP2 (HMV as a fourth sale shop) | accurate: three shops read nightly; not needed |
| Zavvi re-enable | accurate; its 6 rows are hidden; nothing to do |
| DS57-01 (sale check can stop green) | accurate; MK61-04 adds the silent page cap to it |
| MK53-04 yardstick (AA10c, #394) | done; not re-argued; only the matcher failed tonight (MK61-03) |

## 5. For reconsideration · Hypotheses · Limitations · Probe log
**For reconsideration:** AG6 (#399) — extend "a percentage must be earned" to shop "was"
prices (MK61-02); today a code comment exempts them.

**Hypotheses:** eBay finds titled "Deception (Blu-ray)" (matched to the 1946 film) and
"Godzilla 4k Bluray" (matched to 2014) name no year; either may be another film of that name.
Arrow's multibuy listings run past five pages (implied by 120 = the cap twice, not seen).

**Limitations:** no shop page read (the sample's earlier prices come from the app's own
records, so only 4 of 287 deals could be judged); eBay Browse and TMDB not read (keys exist only
in Railway's environment): eBay judged from stored rows. CTSI's pricing guide not read, so RRP
rules rest on the CMA examples. No phone seen. 101 Films' robots file carries prose addressed to
automated agents; it was treated as page text and not acted on.

**Probe log:** production read-only, ~22 projected SELECTs (live shop deals by shop/match/
picture; deals extract 293 rows and owned films with formats, to scratch; matched deals with
owned formats and years; namesake films; `price_checks` by shop and joined to live deals; one
film's price series; eBay finds since 10 Dec and live; deal pushes since 24 Dec noon; valuation
coverage; price-paid counts; column lookups; 3 refused for wrong column names). Real functions
driven from scratch (`wave-3/r6/`): the shop matcher's word rules over unmatched deals against
owned films; `ebay.matching._subtitle_after` on the find's title (MK61-03). Railway: 2
`deployment list`, 1 `logs` (cron-scrape, 24 Dec 03:00). Documentation reads (subagent, logged):
gov.uk CMA207 and its examples page, the CMA price-reduction page and open-letter PDF, CMA209
summary, legislation.gov.uk DMCC Act 2024 contents, ss.225, 226, 249 and Sch 20; robots.txt of
arrowfilms.com and 101-films-store.com; one gov.uk 404 and one gov.uk search. Shop pages 0,
eBay 0, TMDB 0, paid $0.
