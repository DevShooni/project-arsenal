# Test #108 — Buyback ANNOUNCEMENTS (new programs and increases), stocks at breadth

**Status: FROZEN 2026-12-01. No signal computed under this design.**
**Pre-registration for test #108 of Project: Arsenal.**
**Parent documents:** `arsenal/research/buyback_probe.md` (BUILDABLE, both
constructions — this test is construction (a) announcements ONLY),
`arsenal/research/insider_form4_probe.md` (sibling EDGAR probe pattern),
`arsenal/design/ml_fundamentals_test102_preregistration.md` (§4 PIT rule,
§2 universe formation; D-4 shares ban),
`arsenal/design/insider_purchases_test105_preregistration.md` (event-study
template: entry/hold/sizing/concurrency conventions),
`arsenal/lessons_learned_tests_1_100.md` (Lesson 7: random ablation is the
deciding check; Lesson 3: temporal spread at design time; the
timestamp-discipline lesson), `arsenal/design/ruler_v2.md`,
`arsenal/design/ruler_c10_review.md` (revised C10 in force).

## §0 Guardrail — what a positive would rule out

"If this comes back positive, it rules out that buyback announcements carry
no edge — a new event family never tested in any test, with a mechanism
(management signals undervaluation with its own cash) distinct from
fundamentals ranking, insider trades, and price rules."

**Honest headwinds, stated before running:** the bare phrase screen is
~48% precise, so the signal lives or dies on the classifier (§3) — a
classifier that degrades in the full build silently trades noise; 8 of the
13 probe NEW events sit inside earnings filings, so the earnings control
(§4) throws away ~60% of events before the test starts; the test is
long-only, so market drift is the standing alternative explanation and the
placebo (§9.3) is built to catch exactly that — a pass must beat drift by
2× on the placebo median to survive void trigger V-2; and the PEAD lens is
CLOSED (test #91), so any result that rides on earnings announcements is a
re-test of a closed lens, not a new test (§4 exists to prevent that). The
claim rests on (a) a new event family no prior test touched, plus (b) a
mechanism with a real literature prior (Ikenberry, Lakonishok & Vermaelen
1995; Peyer & Vermaelen 2009: buyback announcements earn positive abnormal
returns around the announcement and drift upward over the following months;
the effect is strongest for initiations and for value-like announcers).
The design isolates what the announcement signal adds over chance with the
A1 random ablation (§9.2) — the deciding check (Lesson 7) — and over
drift/selection with the placebo (§9.3).

**What this test is not:** not a rescue of any withdrawn result; not a
variation on a closed lens; not construction (b) actual repurchases (a
different signal with different timing, tested separately as #109). The
unit is an event study at breadth (follow buyback authorizations), not a
cross-sectional ranker and not a price rule.

## §1 Data sources (all free, no key, verified from this VM)

| Source | Use | Status |
|---|---|---|
| EDGAR full-text search (`efts.sec.gov/LATEST/search-index`) | Phrase screen `"share repurchase program"` in Form 8-K — the candidate filing set | Verified by probe: pagination via `from` works; `ciks` param returns 500 and `entity_filter` is ignored (no per-CIK filtering from this API); hit totals 746 / 614 distinct filings Oct–Nov 2026; 3,373 in Nov 2025–Oct 2026; 2,446 in 2015; 2,259 in 2020; 1,316 in 2010 |
| EDGAR submissions (`data.sec.gov/submissions/CIK….json`) | Filing list per issuer; the `primaryDocument` for the 8-K body | Verified by probe pattern (#102/#105): submissions live under `filings.recent`, not `recent`; the `primaryDocument` MUST come from submissions — efts hits carry no document path |
| EDGAR Archives `index.json` per filing (`www.sec.gov/Archives/edgar/data/{CIK}/{accession}/index.json`) | File list per filing — the exhibit filenames (D-2: `type` is the icon type, not the exhibit type; the complete-submission `.txt` is 403 from this VM, so it is not used) | Verified by probe: 200 throughout. **Known trap (probe bug #1): index.json carries no exhibit description — filenames are the only exhibit key.** Exhibit selection is by filename regex, else all exhibit `.htm` files (§3.1, D-2) |
| EDGAR Archives documents (8-K body + EX-99.1) | The classifier's input text | Verified by probe: 30/30 sampled filings fetched and read |
| SEC `company_tickers.json` | CIK → ticker mapping (for the Yahoo join and the universe) | Verified by #102/#105: current tickers only — a name that died and is unmappable is lost (residual survivorship bias, quantified per year in the log, §10) |
| Wikipedia S&P 500 changes table + current constituents list | Historical S&P 500 membership by date (roster reconstruction, same source and method as #100/#102/#105) | Verified by #100 (414 rows, 361 in-window) and #102/#105 |
| Yahoo chart API (`/v8/finance/chart`) | Daily raw closes, 2010–2026; entry/exit prices; prior-day close for share-count amount conversion (§3.5) | Verified by #102/#104/#105: ~500 names covered; Yahoo v7 quote endpoint is 401 from this VM and is NOT used |
| SPY (Yahoo) | Trading-day calendar; market proxy for the EW-B&H diagnostic (check 3) | Same anchor as all prior tests |

**Environment:** Python venv `buyback_announcements_test108/.venv` with numpy,
pandas, scipy, requests (versions recorded in the data verification log). No
ML library is used — this test has no model. User-Agent for EDGAR:
`Project Arsenal devmoose@muse.ai`, ≤10 req/s, 0.15 s sleep between calls
(probe-measured pacing). **Fetch scale (probe §1):** ~35k phrase hits over
2010–2026 → ~28k distinct filings → ~55k requests (8-K body + EX-99.1 each)
at fair-access pacing, roughly 1.5–2 hours. The fetch is run as a resumable
background job with a checkpoint per year (§12); the classifier runs on the
fetched text, not on the live index.

## §2 Universe — formed per date, survivorship-aware

- **Base:** S&P 500 constituents at each entry date, reconstructed by walking
  back from the current constituents list using the Wikipedia changes table
  (additions / removals with effective dates), exactly as #100/#102/#105. The
  reconstruction is re-verified in the data verification log (§10) before any
  signal: spot-check 5 known changes against Wikipedia and against #100's
  `events.csv`.
- **Filters at each entry date** (all stated pre-signal; a name failing any
  filter is excluded that day and the exclusion is counted in the verification
  log):
  1. CIK mapped. Fallback chain if `company_tickers.json` has no entry:
     `company_tickers_exchange.json`, then EDGAR browse by ticker. If no CIK is
     found by any route, the name is excluded (counted as `excluded_no_cik`).
     *Known limitation, stated now:* the CIK list is current, so a name that
     died and is unmappable is lost — a residual survivorship bias, quantified
     per year in the log. Names with a mappable CIK keep their full EDGAR +
     Yahoo history even after delisting (probe §4 pattern: LNKD verified for
     Form 4; the same CIK-based property holds for 8-Ks).
  2. Yahoo price history through the prior trading day (needed for entry/exit
     prices, §6). Names that just listed are excluded until they have it.
- **No market-cap filter.** S&P 500 membership is the size/liquidity screen
  (same as #102 post-D-4, #105). **No shares-based filter anywhere in this
  test (D-4):** share counts could not be made clean after three rounds in
  #102 — no % of market cap filter, no shares-outstanding filter. The only
  size filter is the dollar floor in §5.3.
- **No other selection.** Nothing is selected on returns, on any price, or on
  any filing count. The probe's Oct–Nov 2026 window is NOT the universe (a
  two-month window, fine for a probe, forbidden for the test).

## §3 The classifier — frozen rules (the signal is the classifier)

The bare phrase screen is a screen, not a signal: 13/30 = 43% unweighted,
48% weighted precision for NEW in the probe. The signal is the rule-based
classifier below, applied to the fetched document text (8-K body + EX-99.1
press release). The classifier is implemented in
`buyback_announcements_test108/scripts/classify_buyback.py` and validated on
a fresh hand-checked sample (§3.7) BEFORE any signal is computed.

### §3.1 Input and normalisation

- **Input per filing:** the 8-K body text (the filing's `primaryDocument`
  from submissions) and the exhibits text — the EX-99.1 press release
  when its filename carries a 99-1 marker (regex
  `(ex[-_]?99[-_]?1|exhibit[-_]?99[-_]?1|ex991)` on the `index.json`
  names), otherwise ALL non-body, non-report `.htm` files in the filing
  directory concatenated (the press release is among them; files
  excluded: `R*.htm` report files, index files, XBRL/css/js/image/zip
  artifacts). See deviation D-2 for why the exhibit route is built this
  way. If neither body nor exhibits can be fetched, the filing is recorded
  as `unfetchable` and excluded (counted).
- **Normalisation (frozen):** strip `<script>`/`<style>` blocks, strip all
  HTML tags, unescape HTML entities, collapse whitespace to single spaces.
  Matching is case-insensitive on the normalised text; the original case is
  kept only for the date extraction in §3.4.
- **Sentences (D-3):** block-level HTML tags (`</p>`, `</li>`, `</tr>`,
  `</td>`, `</div>`, headings, `<br>`, lists, tables) insert a sentence
  boundary before tags are stripped, and bullet markers (`•`, `◦`, `▪`)
  split sentences — headlines, bullets, and table cells no longer merge
  into mega-sentences (round-1 §1.1: all 5 false positives came from such
  merges). The normalised text is otherwise split into sentences on `.` /
  `!` / `?` followed by whitespace and a capital letter or digit.

### §3.2 The NEW test — an authorization sentence (all four conditions)

A sentence is an **authorization sentence** iff it contains ALL of:

1. **A repurchase noun phrase:** `share repurchase` / `repurchase program` /
   `repurchase authorization` / `repurchase plan` / `buyback` / `repurchase
   of … common stock` / `repurchase of … common shares` (D-3: the `…`
   span widened from 60 to 80 characters) / `repurchase up to` (D-3).
2. **An authorization verb:**
   - (a) a **past-tense** board/company verb: `authorized` / `approved` /
     `adopted` / `announced` / `increased` / `increases` (D-3: headline
     present tense announcing a completed board action) / `expanded` /
     `extended` / `renewed` / `established` / `initiated` / `refreshed` /
     `refresh` (D-3) — e.g. "the Board authorized a new $250 million
     share repurchase program", "approved an additional $2.5 billion",
     "authorized a $5 billion share repurchase program in addition to the
     $1.3 billion remaining"; OR
   - (b) a **present-tense** verb (`approves` / `authorizes` / `announces`)
     **only together with the word `new`** in the same sentence — e.g.
     "Board approves new $20 billion share repurchase authorization" — or,
     for `announces` / `approves` only, together with an increase marker
     (`increase` / `increased` / `additional`) — e.g. "Announces $5
     Billion Increase in Share Repurchase Authorization". The `new`
     requirement is the guard against the probe's "authorizes" trap:
     present-tense "authorizes" without "new" finds *descriptions of
     existing programs* ("the program authorizes the company to
     repurchase…"), which the probe verified contain 0 of 13 NEW events;
     the trap is specific to "authorizes" (D-1), so `announces` /
     `approves` may also qualify on an increase marker; OR
   - (c) the **plan form:** `plan to repurchase up to $…` / `plan to
     repurchase up to … shares` — e.g. "plan to repurchase up to $150M /
     1.0M shares" (DXP, probe NEW).
3. **A dollar amount or a share count in the same sentence** (§3.5 for
   extraction).
4. **No (unsuppressed) disqualifier in the same sentence (D-3):**
   `as previously` / `previously disclosed` / `as part of` are HARD
   disqualifiers — they attach to the authorization event itself, and a
   sentence carrying one describes an old authorization or an execution
   under an existing one, not a new authorization — e.g. GEO's ASR
   sentence ("as part of the Company's existing $1.25 billion share
   repurchase authorization … approved by the Company's…") and GEO's
   "As previously disclosed, the Board authorized and approved an
   increase … from $500 million to $1.25 billion" (D-1).
   `existing` / `previously authorized` / `previously approved` /
   `previously announced` are PROGRAM-scope: they do NOT disqualify when
   every occurrence of the phrase in the sentence is followed within 4
   words by `program` or `plan` — the word modifies the program
   receiving new dollars, not the authorization (SKY: "approved an
   increase of $50.0 million to the Company's existing share repurchase
   program"; PXLW: "approved to increase Company's previously announced
   stock repurchase program by $5 million"; ESTC: "authorized a new $500
   million repurchase program … under the existing program").
   **Exception (D-1):** `existing` does NOT disqualify a sentence that
   also contains `replac…` ("replaces / replacing the existing
   authorization") — that phrasing announces a new program superseding
   the old one. Candidates considered and REJECTED as disqualifiers:
   `under its` / `under the` / `pursuant to` / `remaining under` /
   `remaining available under` — they appear inside genuine NEW sentences
   (NXP: "authorized a $5 billion share repurchase program in addition
   to the $1.3 billion remaining under the prior authorization").
5. **Proximity (D-3):** the auth verb and the repurchase noun must sit
   within **25 words** of each other in the same sentence, and the
   amount within **30 words** of the verb/noun span (the plan form
   counts as its own span). Round-1's false positives combined a verb,
   a noun, and a stray amount across 19–590 words in merged
   headline/bullet/table sentences; genuine authorization sentences
   keep them within ~12 words.

**The filing is NEW iff at least one authorization sentence exists in the
8-K body or the EX-99.1.** The first qualifying sentence (in document
order: EX-99.1 first, then the 8-K body — the press release is the usual
carrier) supplies the amount, the subtype, and the authorization date. A
filing carrying both a NEW authorization and an ASR/execution (e.g.
CoreCivic: +$500M increase AND a $500M ASR entered) is NEW — the
authorization is the event; the ASR does not cancel it.

### §3.3 Subtype — initiation vs increase (recorded, pooled verdict primary)

From the qualifying authorization sentence:

- **Increase** if the sentence contains `additional` / `increase` /
  `increased` / `increases` (D-3) / `increasing` / `expanded` / `expansion` /
  `refresh` (D-3) / `in addition to`
  — e.g. "approved an additional $2.5 billion", "program increased $250M
  to $400M".
- **Initiation** otherwise, including `new` ("new $20B program", "new $1.0B
  program") and renewals/extensions carrying a fresh amount ("renewed …
  $10M" — a renewal with new dollars is a fresh authorization period, so
  it counts as an initiation-family event; the NCIB renewal is excluded
  separately by §3.6).

Both subtypes are traded, pooled, under one verdict (§5.2 for the
justification). The subtype is recorded per event for the census only.

### §3.4 Authorization-date extraction and the stale rule (S1)

- **Extraction:** search the authorization passage (the qualifying sentence
  plus the one sentence on either side) for dates in the forms `Month D,
  YYYY` / `Month D YYYY` / `D Month YYYY` / `YYYY-MM-DD` / `Month YYYY` /
  `Month` alone (month names abbreviated or full). **Only sentences
  carrying authorization language (`authoriz` / `approv` / `board`)
  contribute dates** (D-1) — quarter-end and period dates in neighbouring
  sentences ("for the third quarter, which ended September 27, 2026") are
  not authorization dates; taking them would false-STALE genuine events.
  Take the **latest** date found that is ≤ the filing date (the
  authorization is the recent event in the passage). Resolve partial dates
  to the **least-stale date consistent with the text**: `Month YYYY` → last
  day of that month; bare `Month` → last day of the most recent such month
  on or before the filing date, capped at the filing date. If none is found,
  the authorization date is the filing date (no S1 trigger).
- **S1 — stale by text date:** if the extracted authorization date is more
  than **30 calendar days** before the filing date, the filing is class
  **STALE**, not NEW — e.g. UAMY: "In August 2026, the Board authorized a
  $100 million share repurchase program", filed November 12 (even the
  latest consistent August date, Aug 31, is 73 days before filing). The
  30-day bar is 10× the observed genuine lag (board → filing is 0–3 days:
  Cadence board Oct 23, filed Oct 26) and well below the smallest observed
  stale lag, so the separation is wide and the threshold choice is not
  marginal. The latest-consistent-date convention makes S1 conservative
  against false STALE — a missed stale mention is caught by the dedupe
  (S2, §5.4), while a false STALE would wrongly drop a real event.
- **Note:** a filing whose authorization date is extracted as the filing
  date itself (no date in the passage) is NEW if it passes §3.2 — most
  press releases are dated the filing date, and that is the normal case.

### §3.5 Amount extraction

- **Dollar amount:** the FIRST dollar amount in the qualifying sentence,
  normalised: `$N million` → N×10⁶, `$N billion` → N×10⁹, `$N thousand` →
  N×10³, bare `$N` → N dollars. The first-amount rule is grounded in the
  probe's examples: "authorized a new $250M program" → $250M; "approved an
  additional $2.5B" → $2.5B; "program increased $250M to $400M" → $250M
  (the increment, stated first); "new $20B authorization; completed $6B
  program" → $20B (the new authorization, stated first). Where an increase
  states only the new total ("increased … to $400M"), the first amount is
  the total — an overstatement of the increment, accepted: the amount is
  used only for the §5.3 floor and the census, never for sizing.
- **Share count:** if the sentence carries no dollar amount but carries
  `up to N shares` (e.g. Sierra Bancorp: "new program up to 1,000,000
  shares"), the amount is N × the prior-trading-day Yahoo close (§6). If
  no prior close exists, the amount is unresolvable and the filing is class
  **AMOUNT_MISSING** (excluded, counted) — the floor in §5.3 cannot be
  checked without an amount, and no amount is imputed.
- **No amount at all** in any qualifying sentence → the sentence does not
  qualify under §3.2 condition 3 (it is not an authorization sentence).
  A filing with authorization language but no extractable amount anywhere
  is AMOUNT_MISSING, excluded, counted.

### §3.6 NCIBs — OUT (pre-registered)

A filing whose text contains `normal course issuer bid` or `NCIB`
(case-insensitive) anywhere is class **NCIB** and is excluded from the
signal, even if it also carries NEW authorization language. Reason: a
Canadian normal-course issuer bid is a different regime — TSX rules, a
12-month bid window, daily purchase limits, different disclosure — not
the same authorization event as a US board program. The probe's single
NCIB case (TerrAscend: NCIB renewal/replenishment $10M) is excluded by
this rule. The NCIB check runs BEFORE the NEW test (§3.7 order), so an
NCIB renewal can never enter as NEW.

### §3.7 Classification order and the non-NEW classes (diagnostics)

Order of application (frozen — first match wins):

1. **NCIB** (§3.6) → excluded.
2. **NEW** (§3.2 + §3.5), then **STALE** via S1 (§3.4) if the text date is
   >30 days before filing → NEW, else STALE.
3. Non-NEW classes, for the census only (the signal needs only NEW vs
   not-NEW; the subclasses are diagnostics, and the validation bar in
   §3.8 is on the binary NEW decision):
   - **EXECUTION** — accelerated share repurchase or private purchase under
     an existing authorization: `accelerated share repurchase` / `ASR` with
     an agreement verb (`entered into` / `agreement` / `pursuant to`), or
     `privately negotiated` + `repurchase … from` a named stockholder, or
     `agreed to repurchase … shares` from a selling stockholder. (GEO $500M
     ASR under an existing $1.25B authorization; Sinclair $257M private
     purchase, "23rd such".)
   - **UPDATE** — execution update: `repurchase update` / `weekly update` /
     `monthly update` / `through [date], the company has repurchased`.
     (Empery Digital weekly repurchase update.)
   - **MENTION** — past activity reported: `repurchased $…` / `repurchased
     … shares` + a period (`during the quarter` / `in Q3` / `year-to-date`
     / `nine months`), or `share repurchases commenced`, with no
     authorization sentence. (US Foods $191M Q3; Nano Dimension ~7.0M
     shares in Q3; Darling $75.9M in Q3; BitGo $24.7M in quarter.)
   - **BOILERPLATE** — risk factors / forward-looking / use-of-proceeds /
     underwriting reps: `risk factor` near the repurchase mention, or
     `may repurchase` / `from time to time` / `at management's discretion`
     with no authorization verb + amount, or `use of proceeds`. (TWFG
     risk-factor language; offering use-of-proceeds "may include
     repurchase"; underwriting-agreement reps.)
   - **FALSE_POSITIVE** — employee/credit-agreement repurchase rights:
     `right to repurchase` / `repurchase rights` with `RSU` / `restricted
     stock` / `termination` / `credit agreement`, with no program
     authorization. (RSU/termination repurchase rights in a credit
     agreement.)
   - **UNCLASSIFIED** — no pattern above matches. Excluded, counted. A high
     UNCLASSIFIED rate in validation is a finding, not a reason to re-tune
     on the same sample (§3.8).

### §3.8 Validation — fresh sample, pre-registered bar, one pass

- **Sample:** 40 filings, fresh random sample (seed 7) from the probe's
  Oct–Nov 2026 phrase-screen file
  (`research/buyback_probe/efts_8k_phrase_octnov2026.json`, 614 distinct
  filings), stratified 20 earnings (items contain 2.02) / 20 non-earnings,
  **excluding the probe's 30 classified filings** — do not re-validate on
  the probe's sample. The sample is drawn and the bar below is frozen in
  this design BEFORE the validation runs.
- **Procedure:** fetch each filing's 8-K body + exhibits text, run the classifier
  (§3.1–§3.7), then hand-check each filing against the same written rules
  by reading the fetched text, and record the ground-truth class. The
  rules are written before the validation texts are read; the hand-check
  is the ground truth. **Unfetchable filings:** a sampled filing whose body
  AND exhibits are both unfetchable (non-200 on every document fetch) is
  excluded from the validation sample and replaced by the next filing drawn
  from the same stratum (continuing the same seeded random sequence); the
  replacement count is reported. A filing with only one document fetchable
  is validated on the fetchable document(s) — partial fetch is not a
  reason to replace.
- **Bar (pre-registered, binding): precision ≥ 80% AND recall ≥ 50% for
  NEW** on the validation sample, where precision = TP/(TP+FP) and recall
  = TP/(TP+FN) on the binary NEW vs not-NEW decision (subclass agreement
  is a diagnostic, not the bar). Precision is the binding number — a
  classifier below 80% precision trades mostly noise; recall at 50% keeps
  the traded set from being a thin, possibly biased subset of real events.
- **One validation pass.** If precision or recall is below the bar, the
  test **BLOCKS** — the raw phrase screen is NOT traded, and the rules are
  NOT tuned on the validation sample and re-validated on the same sample.
  A revision requires a fresh sample drawn under a new seed, recorded as a
  deviation in this design before it runs.
- **Recorded in the data verification log (§10):** sample size, stratum
  counts, precision, recall, the bar, pass/fail, the per-filing
  predicted-vs-hand-checked table, and the UNCLASSIFIED rate.

## §4 The earnings control — exclusion (the most important design decision)

**Decision: (a) EXCLUDE events whose filing carries Item 2.02 entirely.**
Every classified NEW event whose filing's item list includes Item 2.02 is
removed from the event set before any signal is computed — even if the
authorization itself sits in an Item 8.01 section of the same filing
(e.g. CoreCivic, Millrose, Cadence in the probe sample). Filing-level
exclusion, no exceptions, no post-hoc split by earnings vs non-earnings.

**Reasoning, stated pre-signal.** 8 of the 13 probe NEW events (62%) sit
in filings carrying Item 2.02 — the announcement day IS the earnings day.
The PEAD lens is CLOSED (test #91): post-earnings-announcement drift does
not clear the bar in this project's record. If this signal kept earnings-day
announcements, any positive result could be PEAD wearing a buyback costume
— a re-test of a closed lens, not a new test — and no post-hoc split could
settle which mechanism carried it, because the split itself would be chosen
after seeing numbers. Option (b) — keep all events with a pre-registered
earnings-only control arm — was rejected for this test: an earnings-only
benchmark arm is itself an earnings-announcement portfolio, i.e. a PEAD
test by another name, and comparing the buyback arm against it would still
leave the verdict reading as "buybacks beat earnings-only days", which is
not a clean statement about buyback announcements. Exclusion is the clean
cut: the traded set contains only announcements made outside earnings
releases, so a positive result cannot be an earnings-day artefact.

**Cost, stated now.** Exclusion removes ~60% of NEW events. The probe's
coverage (~1,000–1,700 NEW/year) leaves ~400–680/year — still ample power
(§8), and the remaining events are the cleanly-identified ones. The
excluded-earnings census (count of NEW events removed by the Item 2.02
rule, and their share of all classified NEW) is recorded in the
verification log (§10) by the run worker, so the cost is visible, not
hidden. **The exclusion is a property of the filing, decided before any
signal — it is not a subgroup analysis and it is never revisited after
seeing numbers.**

## §5 Signal — announcements, entry, hold, sizing

- **Signal:** a classified NEW event (§3) that survives the earnings
  exclusion (§4), the dollar floor (§5.3), the stale dedupe (§5.4), and the
  universe filter (§2) at its availability date (§5.1). ASR/private
  purchases are executions, not authorizations — excluded (§3.7). NCIBs
  are excluded (§3.6). **No other signal is added after seeing numbers.**
  If the realised event count is too thin to power the test, the verdict is
  INCONCLUSIVE-scale (§8) — the signal is NOT widened (no earnings
  filings, no MENTION/EXECUTION classes, no construction (b) actuals) to
  inflate the count.
- **Initiations vs increases: BOTH, pooled.** Justification: both are new
  dollars authorized — an increase authorizes fresh repurchase capacity
  exactly as an initiation does, and 5 of the 13 probe NEW events are
  increases; excluding them would discard ~40% of the signal on a
  literature prior (strongest for initiations) that is a matter of degree,
  not of kind. The pooled verdict is primary. **NO subgroup verdicts** (no
  initiation-only or increase-only verdict) are computed after seeing
  numbers — the subgroup split is a census field only (§3.3).
- **Entry:** at the CLOSE of the availability date (filing date + 1 trading
  day, §5.1). The +1 day already handles the information lag; entering at
  the close (rather than the open) is the project's close-based convention
  and is conservative — if the market moved on the filing day, that move
  is not captured. Stated as a conservative bias, not hidden.
- **Hold: 20 trading days, frozen.** Exit at the close of the entry date +
  20 trading days. Justification (pre-signal): the buyback-announcement
  effect in the literature is concentrated in the days around the
  announcement with drift over the following weeks (Ikenberry et al. 1995;
  Peyer & Vermaelen 2009) — 20 trading days (~1 calendar month) captures
  the announcement window plus the short drift, while a 60- or 90-day hold
  would make the steady-state open book (~2 events/day × 60–90 days ≈
  120–180 positions) unholdable on a $10,000 book at any feasible
  per-position notional and concurrency cap. 20 days is the one frozen
  value; no other hold is tried after seeing OOS.
- **One open position per name.** If a NEW event arrives while a position
  in that name is already open, it is logged as "merged/skipped — position
  already open" and does NOT open a new position and does NOT alter the
  open position (no size change, no hold-clock reset). The trade list stays
  one row per position. The count of skipped-while-open events is reported.
- **Sizing:** $200 notional per position, max 50 concurrent positions (the
  #100/#105 convention, rescaled for this test's event rate). Book $10,000;
  cash sits idle when fewer than 50 positions are open, and the pooled
  return is computed on the $10,000 book. Steady-state open at ~2 events/
  day × 20 trading days is ~35–45 positions, so the 50 cap binds only in
  announcement clusters — the cap is a guardrail, not the queue. If more
  than 50 events are pending on the same entry date, take the 50 with the
  earliest filing date (information-arrival order), tie-break by ticker
  alphabetical. Deterministic, stated pre-signal. No performance-based
  sizing anywhere (Lesson 4, hard ban). Sizing is fixed per position, set
  by the signal — never by any sleeve's or the strategy's own recent P&L.
- **Window-end force-close:** positions open at the window end (2026-10-31)
  force-close at that close, pay the 0.05% cost, and are excluded from
  month/quarter close shares (F-13 convention).
- **Delisting / missing prices during a hold:** if the name has no Yahoo bar
  on the scheduled exit date, exit at the last available bar on or before
  the exit date. If there is no bar after the entry date at all (delisted
  immediately), exit at the entry price (0% return, cost still charged).
  The count of such forced exits is reported. No price is ever substituted
  from another source. An event whose name has no Yahoo bar on the ENTRY
  date is skipped entirely (counted as `skipped_no_price`), not entered
  late.

### §5.1 Point-in-time rule (frozen; the leakage control)

A NEW event is usable only once filed. **Availability date = EDGAR filing
date + 1 trading day.** The board-action date is NEVER the availability
date (Cadence: board Oct 23, filed Oct 26 — the action is not public until
the release). Trading days are SPY's Yahoo bar dates (the same calendar the
price checks use). The stale-mention rule (§5.4) is the second half of the
timestamp discipline: a re-reported authorization keys to its ORIGINAL
announcement date, never to the reporting filing.

### §5.2 (numbering note)

§5.2 is the initiations-vs-increases paragraph above (both, pooled). No
separate §5.2 body — the numbering is kept so cross-references in §3.3 and
§4 stay stable.

### §5.3 Dollar floor — $10M minimum authorized dollars

**Exclude any NEW event whose extracted amount (§3.5) is < $10,000,000.**
Justification: below $10M the authorization is under 1% of even the
smallest S&P 500 member's market capitalisation (~$1B+) — economically
negligible as a management signal of undervaluation — and the probe's
sub-$10M NEW cases are exactly the micro-cap noise the breadth test
should not trade (ACCESS Newswire $250k additional program; Core
Molding's $6.5M increase is stale in any case). The floor is a dollar
floor, not a % of market cap — no shares-based filter exists in this test
(D-4, §2). The count excluded by the floor is reported in the
verification log. No other dollar threshold is tried after seeing numbers
— $10,000,000 is the frozen value.

### §5.4 Stale-mention dedupe (S2) — no event fires twice

- **S2 — same event, later filing:** after classification, group classified
  NEW events by CIK. Within a CIK, if two NEW events carry the same amount
  (within ±10%, or the same share count for share-converted amounts) and
  their filing dates are within **180 calendar days** of each other, they
  are the SAME event: keep only the earliest filing date (the original
  announcement) and discard the later one as a duplicate (counted as
  `dedupe_duplicate`). The 180-day window covers the observed stale lags
  (UAMY ~90 days, Core Molding ~240 days — the latter is caught by S1's
  text date as well; FirstCash's October increase re-reported November 2
  is caught here if its original October filing is in the set).
- **S1 + S2 together:** S1 (§3.4) catches re-reports whose text states the
  old date; S2 catches re-reports whose text does not (same CIK, same
  amount, close in time). An authorization whose original announcement
  predates the window (or was never captured by the phrase screen) and is
  re-reported without a text date is caught by S1 only if its text date is
  extractable; otherwise it enters once, keyed to the reporting filing —
  a stated residual risk, bounded by the fact that the phrase screen
  covers the full window from 2010, so an original announcement inside the
  window is in the set for S2 to find.
- **Dedupe runs on the full 2010–2026 classified set before the OOS
  boundary is applied** (§7), so early-2015 events are deduped against
  2014 originals. No event fires twice, in either window.

## §6 Portfolio construction, costs, and trade accounting

- **Formation:** positions open on their entry dates (§5) as NEW events
  arrive; there is no monthly formation. The book is event-driven, not
  calendar rebalanced.
- **Sizing:** $200 notional per position (§5), max 50 concurrent. No
  leverage (max gross $10,000 = 100% of book). No performance-based sizing
  anywhere (Lesson 4, hard ban).
- **Costs:** 0.05% round-trip on position notional (Protocol W realistic
  equities cost). **Charged at exit:** each position carries 0.05% of its
  exit value when it closes (the #102/#105 convention — one round-trip per
  completed position, exact, auditable). Turnover (positions entered +
  exited per month) is reported monthly. The zero-cost pooled return is
  reported as a diagnostic alongside (Lesson 5: the flat-cost line is
  visible, so a reader can see whether costs drove the outcome).
- **P&L basis:** price-only, raw closes (round-11 rule — adjclose is never
  a trade price). **Dividends excluded by design** (same accepted
  simplification as #87/#88/#102/#105). For a 20-day hold this understates
  long returns by roughly the dividend yield over the hold (~0.15% per
  position at current yields) — a conservative bias that works AGAINST a
  pass, stated here rather than corrected.
- **Per-trade record (the ruler's unit):** one position = one trade.
  Recorded per trade: name, CIK, filing date, authorization date,
  subtype (initiation/increase), authorized amount $, entry date, exit
  date, entry price, exit price, gross $, cost $, net $, net %, exit
  reason (scheduled / window-end force-close / delisting last-bar).
  Expected low-thousands of trades (§8).
- **Equity curve:** daily (trading-day) portfolio net value from the
  $10,000 book, marking open positions at close. Max drawdown is read off
  this curve (bar ≤ 15%).

## §7 Window — filings 2010–2026, OOS entries 2015-01 → 2026-10

- **Filings fetched and classified:** 2010-01-01 → 2026-10-31 (the full
  window; the 2010–2014 filings are needed so that the stale dedupe (§5.4)
  and the earnings-exclusion census (§4) are verified on the full history,
  and so that no formation-date boundary is special).
- **OOS:** entries on or after 2015-01-01 through 2026-10-31. A position
  entered before 2015-01-01 is excluded entirely (not counted, not in the
  trade list) even if it is still open in early 2015 — the OOS boundary is
  on entry date, cleanly. There is no model warm-up in this test (no
  model); 2010–2014 is history for classification, dedupe, and
  verification, not a training set.
- **Blocks (Protocol W, 9 blocks):** the 142 OOS months (Jan 2015 – Oct
  2026) are split into 9 contiguous spans; sizes differ by at most 1; the
  earliest blocks get the extra month (7 blocks of 16 months, 2 blocks of
  15 months — the #102/#105 split). A trade belongs to the block its ENTRY
  date falls in. Block consistency: net return > 0 in ≥ 5 of 9 blocks.

## §8 Power — stated pre-signal (Lesson 8)

- **Expected count:** the probe's coverage (~1,000–1,700 NEW/year) minus
  the ~60% earnings exclusion (§4) leaves **~400–680 NEW/year**, i.e.
  **~4,800–8,160 gross OOS events** (2015–2026), before the universe,
  price, floor, dedupe, and concurrency filters. After those filters the
  realised trade count is expected in the low thousands. The run worker
  reports the realised count; the design does not change on it. **If the
  realised pooled OOS trade count is < 150, the verdict is INCONCLUSIVE
  (ruler §6), not NULL** — the sample cannot settle the question, and the
  signal is not widened to inflate it (§5).
- **Detectable edge:** per-trade σ for a 20-trading-day single-name hold is
  ~9% (monthly single-name σ ≈ 9%, #102). At 80% power
  (δ ≈ 2.8 × σ / √n): n = 3,000 → δ ≈ **0.46%/trade**; n = 5,000 → δ ≈
  **0.36%/trade**. The literature's announcement abnormal return is
  ~2–3% over the announcement window — so this test is powered for the
  documented effect size at the expected count, and a NULL here rules out
  a ≥ ~0.4%/trade edge (depending on realised n), not a small one. Stated
  honestly now, not discovered later.
- **Cross-sectional correlation caveat (stated pre-signal, not discovered
  later):** buyback announcements cluster in time — authorizations bunch
  in earnings season even outside Item 2.02 filings, and many names
  authorize in the same weeks — so positions entered in the same weeks
  share market exposure, and the per-trade t treats them as independent
  when they are not. Two guards are reported alongside and are part of the
  verdict's reading: (a) the A1 ablation (§9.2) — if following buyback
  announcements does not beat buying random names on shuffled dates, the t
  is meaningless; (b) a **monthly-portfolio t** (t on the monthly portfolio
  net returns) reported as a diagnostic. The per-trade t remains the
  binding test (the #87/#88/#102/#105 convention for portfolio tests), but
  a pass whose monthly t is < 2.0 is flagged in the report as
  "position-level significance only" and earns no stronger reading than
  that.

## §9 Judging — Protocol W + Ruler v2, plus the random ablation and the placebo

### §9.1 Gate mapping (all nine ruler rows; tally rule frozen — Lesson 12)

The gate score counts **all nine rows** of the Ruler v2 table. Check 7 is
ONE check. A not-read check (denominator guard binds) is NOT a pass. Pass =
all 8 binding checks pass AND the placebo does not void (§9.3).

| # | Check | Bar | Binding? | How it is read for this test |
|---|---|---|---|---|
| 1 | Pooled OOS return > 0% | > 0% | Yes | Portfolio net return, entries Jan 2015 – Oct 2026, on $10k |
| 2 | Beats random | A0 pooled return > A1 seed-42 pooled return; 5-seed median reported | Yes | A1 = random entry-date shuffle (§9.2). This IS the random twin for an event signal — the #88 failure mode, made binding |
| 3 | Beats benchmark | Reported, never a fail | No | Equal-weight S&P 500 price B&H (long-only directional, ruler §3). Cash 0% also reported as a diagnostic |
| 4 | Avg gross / trade > cost | > 0.05% | Yes | Mean per-trade GROSS return vs the 0.05% round-trip cost |
| 5 | Trade count | ≥ 30 pooled OOS trades | Yes | Expected low-thousands (§8); < 150 → INCONCLUSIVE label |
| 6 | Max drawdown | ≤ 15% | Yes | On the daily net equity curve (§6) |
| 7 | Concentration | HHI ≤ 0.08 AND largest month-close share ≤ 25% AND largest quarter-close share ≤ 40% (both ex window-end forced closes; denominator guard §2.2; marginal-exceedance adjudication §2.3) | Yes | HHI on per-trade net $ (winners only, ruler §2). Literal C10 (largest episode share, maximal simultaneously-open set) is a reported diagnostic only. Month/quarter-close shares read as temporal-concentration checks — the operative risk here, since announcements cluster in earnings season (Lesson 3, §11) |
| 8 | Block consistency | Net return > 0 in ≥ 5 of 9 blocks | Yes | Blocks per §7, trades assigned by entry date |
| 9 | Significance | t ≥ 2.0 on the mean per-trade NET OOS return | Yes — binding and primary | t = mean / (sd/√n), sample sd (ddof=1), on the per-trade net return series (§6). Bootstrap 95% CI (10,000 resamples, seed 42) reported, not binding |

**Verdict labels (ruler §6):** powered fail (≥150 pooled trades) = NULL;
thin fail (<150) = INCONCLUSIVE. A pass is a pass subject to fragility
(§9.4) and validation (§12). A gate pass voided by the placebo is VOID —
the void supersedes the gate verdict (the #86/#90/#93 precedent).

### §9.2 Ablation A1 — random ablation (the deciding check, Lesson 7)

- **Construction:** the IDENTICAL pipeline (same classified events, same
  tickers, same hold, same sizing, same concurrency cap, same costs) with
  the announcement timing destroyed: each OOS event's entry date is
  assigned by a random permutation of the OOS entry dates across events
  (a fresh permutation per seed), keeping the event count, the tickers,
  and the per-date event counts exactly. The portfolio buys the same
  announcing names on random dates — it keeps the name selection of the
  signal and destroys only *when* the announcements happened.
- **Seeds:** seed 42 is the binding comparison (check 2); seeds {7, 123,
  2024, 555} are also run and the 5-seed median is reported. Five full
  portfolio simulations.
- **Reading (pre-registered):** A0 must beat A1-seed-42 on pooled OOS
  return (check 2). If A0 fails check 2, following buyback announcements
  adds nothing over buying the same names on random dates — whatever the
  t-stat says — and the verdict cannot be a pass. This is the #88 failure
  mode, and it is binding here by design.
- **Secondary ablation (reported, not binding):** name-shuffle — keep the
  entry dates, shuffle the event→ticker assignment (the same construction
  as the placebo, §9.3, but 5 seeds instead of 200 perms). Reported
  alongside A1 so that a selection-driven result is visible if the timing
  is not the carrier.

### §9.3 Placebo — signal→name shuffle (binding void, rebuild, never permuted nets)

- **Construction:** for each of 200 permutations (seed 42), permute the
  signal→name assignment across the OOS events (a fresh permutation per
  perm — same construction as the A1 secondary ablation), rebuild the
  portfolios from the shuffled assignments, and trade the REAL next-20-day
  returns with the real cost rule (§6). The placebo return is a real
  distribution, not a permuted net (Lesson 1, #99 template). No
  re-fetching is involved (the classified events and prices are reused;
  only the signal→name assignment is shuffled).
- **Void triggers (the #100 §9 definitions, applied verbatim):**
  - **V-1:** real pooled return ≤ placebo median pooled return.
  - **V-2:** median placebo pooled return ≥ 50% of the true pooled return.
  - **V-3:** placebo t ≥ 2.0 in ≥ 5% of the 200 permutations.
  A void on ANY trigger discards the test as an artefact (neither pass nor
  fail) and supersedes the gate verdict.
- **What the placebo tests:** selection, not timing — whether *which* names
  announced buybacks beats random name selection given the realised return
  distribution and the realised (clustered) entry dates. The clustered
  entry dates are kept, so a market-drift artefact (announcements bunching
  into rising weeks) is present in the placebo too — the placebo must beat
  the real signal on selection to void, and a pass whose return is mostly
  drift is caught by V-2 by design (stated as a headwind in §0: the test
  must beat drift by 2× on the placebo median to survive V-2).
- **Reported:** permutation count, seed, median/p5/p95 placebo return and
  t, share of perms with t ≥ 2.0, median placebo DD.

### §9.4 Fragility — Protocol R, variations V1–V6 (F reported with the verdict)

V1 cost stress 0.30% (re-score the same trade list with 0.30% exit cost —
the positions do not change, the signal does not depend on costs); V2 half
costs (0.025%); V3 DD 25%; V4 tighter concentration (HHI ≤ 0.06, month ≤
20%, quarter ≤ 32%); V5 6 blocks (re-bucket the 142 OOS months into 6 spans,
≥ 4/6 positive); V6 random median of A1 seeds {42, 7, 123} (A0 must beat
the median too, else the variation flips). F = number of variations that
flip the verdict. A pass with F > 0 is FRAGILE and earns Protocol L
validation, not admission (Lesson 11). A robust pass needs base pass AND
F = 0.

## §10 Data verification log — written BEFORE any signal is computed

The verification log (`buyback_announcements_test108/data_verification_log.md`)
is written and complete before any signal is computed. It verifies, in
order:

1. **Classifier validation (§3.8):** sample size (40), stratum counts
   (20 earn / 20 non-earn), precision and recall for NEW, the bar
   (≥80% / ≥50%), pass/fail, the per-filing predicted-vs-hand-checked
   table, and the UNCLASSIFIED rate. **If this fails, the test BLOCKS.**
2. **efts pagination verification:** hit totals re-queried for 2010, 2015,
   2020, Nov 2025–Oct 2026, and Oct–Nov 2026, compared against the probe's
   (1,316 / 2,446 / 2,259 / 3,373 / 746 hits, 614 distinct filings);
   pagination overlap check (page 0 vs page 100, distinct adsh, zero
   overlap expected on the probe's method).
3. **S&P 500 roster reconstruction:** 5 known membership changes
   spot-checked against Wikipedia and #100's `events.csv`; roster size per
   year reported.
4. **EDGAR fetch completeness:** phrase-screen hits per year; distinct
   filings fetched; 8-K body + EX-99.1 fetch success rate per year; raw
   bytes on disk; per-year fetch checkpoint log (resumable fetch, §12).
5. **Classification census (full window):** counts by class (NEW /
   initiation / increase / STALE / MENTION / BOILERPLATE / EXECUTION /
   UPDATE / FALSE_POSITIVE / NCIB / AMOUNT_MISSING / UNCLASSIFIED /
   unfetchable); the implied precision on the full window is NOT computed
   (no ground truth exists there — the validation sample in item 1 is the
   precision evidence).
6. **Earnings-exclusion census:** count of NEW events removed by the Item
   2.02 rule (§4) and their share of all classified NEW; counts by year.
7. **Dollar-floor census:** count excluded by the $10M floor (§5.3), and
   the amount distribution of excluded vs included events.
8. **Stale-dedupe census:** count excluded by S1 (text date) and by S2
   (same CIK + amount within 180 days); spot-check 5 S2 duplicates against
   the raw texts (the later filing must read as a re-report of the earlier
   authorization).
9. **PIT leakage check:** 0 violations (no event with availability date
   after its entry date; no board-date keying anywhere in the pipeline;
   authorization dates extracted from text are never used as entry dates
   — they are used only for the S1 stale test).
10. **Yahoo prices:** coverage per name; anchors checked (AAPL 2020-01-02
    = $75.09, SPY = $324.87); raw closes used as trade prices (Lesson 6
    trap checklist: split-adjusted closes, window CIK, denominator guard,
    window-end convention). #102/#104/#105's on-disk Yahoo bars may be
    reused IF coverage is re-verified per name — reuse is not assumed.
11. **Per-date universe:** names per entry date; exclusion counts by reason
    (no CIK, no price history); `excluded_no_cik` per year (the residual
    survivorship-bias quantification, §2).
12. **Environment:** numpy/pandas/scipy/requests versions; seeds (7
    validation sample; 42 primary; A1 seeds {42, 7, 123, 2024, 555};
    placebo seed 42); EDGAR pacing (0.15 s sleep, ≤10 req/s) and
    User-Agent.
13. **Scale:** raw EDGAR bytes, classified filing counts, build timings
    (fetch, classify, join).
14. **Known traps, recorded as already-known (probe bugs):** (i) index.json
    carries no exhibit description — filenames are the only exhibit key;
    (ii) the `primaryDocument` must come from submissions, not from efts;
    (iii) the "authorizes" query finds existing-program descriptions, not
    announcements (0 of 13 probe NEW) — it is not used as a screen or a
    classifier input anywhere in this test.

No signal computation happens before this log is complete. If any check
fails, the test BLOCKS until the design is amended (deviation recorded
here) or the data problem is fixed without touching the frozen rules.

## §11 Episode structure — temporal spread at design time (Lesson 3)

The edge (if any) depends on announcements that arrive unevenly:
authorizations bunch in earnings season even outside Item 2.02 filings
(companies announce buybacks with results, and non-earnings 8-K
announcements cluster in the weeks after earnings), so entries cluster
and the portfolio can be heavily exposed to a single market move. Check 7's
month/quarter-close shares enforce temporal spread, and the
largest-entry-month diagnostic is reported (share of pooled P&L from
positions entered in a single calendar month). **Honest caveat, stated now:**
the 20-day holds overlap heavily within an announcement cluster, so trades
entered in the same weeks are NOT independent bets. The effective number of
independent bets is far below the trade count, and the monthly-portfolio t
(§8) is the guard against over-reading the per-trade t. The per-year trade
counts and the per-block returns are reported so a pass carried by one
announcement-season window is visible, as in #100/#105.

## §12 Paper path — the bar is unchanged

A pass earns Protocol L second-window validation (three non-overlapping
sub-windows of the OOS period, or a forward window if one exists by then);
the walk-forward itself is NOT a second window. The second protocol for
the paper bar is named pre-signal: **Gate C on the pooled trade list**
(the #100/#102/#105 validation's naming). Paper trading only after passing
under ≥2 protocols AND surviving second-window validation. Paper only —
live trading is not decided and not in scope.

## §13 Build stages (for the coordinator's execution)

1. **Stage D (data, full fetch + classify):** resumable per-year fetch of
   the phrase screen (efts pagination) + 8-K body + EX-99.1 for the full
   2010–2026 window at ≤10 req/s with per-year checkpoints; classify under
   the frozen §3 rules; apply the earnings exclusion (§4), dollar floor
   (§5.3), and stale dedupe (§5.4); join the S&P 500 roster (§2) and Yahoo
   prices; write the full data verification log (§10). **The test runs ONLY
   when the full window is fetched, classified, and verified. If the full
   fetch cannot complete at fair-access pacing, the test BLOCKS — no
   partial-window run** (a window selected by fetch-completion order would
   be biased, and the validation sample alone cannot power the test, §8).
   **No returns are computed in Stage D.**
2. **Stage E (engine):** portfolio simulation from the event table (A0),
   A1 (5 seeds), name-shuffle secondary ablation, placebo (200 perms),
   fragility re-scores, gate + numbers + report. Run ONCE. No tuning after
   seeing numbers, no re-scores, no parameter variations, no hold-period
   changes after seeing OOS.
3. **Landing:** ARSENAL.md entry as Test #108; report back with verdict,
   full numbers, and file paths. The parent adds the index row and
   regenerates the frontier.

## §14 Decision log (every decision, dated)

- 2026-12-01 — Probe verdict BUILDABLE accepted; test dispatched as #108
  (parent's task; user's standing instruction: keep iterating, choose when
  a decision is needed).
- 2026-12-01 — Primary construction: (a) announcements ONLY. Construction
  (b) actual repurchases is a different signal with different timing,
  tested separately as #109 — not a fallback arm of this test.
- 2026-12-01 — Earnings control: EXCLUDE Item 2.02 filings entirely
  (option (a)). Rejected: (b) keep-all with an earnings-only control arm —
  the arm would itself be a PEAD test, and the verdict would still read as
  "buybacks beat earnings-only days", not a clean statement about buyback
  announcements. Rejected: post-hoc split — choosing the split after
  seeing numbers. Cost (~60% of events) accepted; ~400–680/year remain.
- 2026-12-01 — Initiations vs increases: BOTH, pooled. Increases are new
  dollars authorized (5/13 probe NEW); the literature prior for
  initiations is a matter of degree, not kind. Pooled verdict primary; NO
  subgroup verdicts after seeing numbers.
- 2026-12-01 — NCIBs: OUT. Canadian normal-course issuer bids are a
  different regime (TSX rules, 12-month bid, daily purchase limits).
- 2026-12-01 — Dollar floor: $10M minimum authorized dollars. Below $10M
  is <1% of even the smallest S&P 500 member and matches the probe's
  micro-cap noise cases. No shares-based filter (D-4).
- 2026-12-01 — Stale dedupe: S1 text-date (>30 days before filing →
  STALE) + S2 same CIK + same amount (±10%) within 180 days → duplicate,
  keep earliest. No event fires twice.
- 2026-12-01 — Hold: 20 trading days, one frozen value (announcement
  window + short drift; 60/90-day holds would make the steady-state open
  book unholdable on $10k). Rejected: 60 td (steady-state ~120 open
  exceeds any feasible cap) and 90 td (same, worse).
- 2026-12-01 — Sizing: $200/position, max 50 concurrent, queue by
  earliest filing date then ticker (the #100/#105 convention rescaled for
  ~2 events/day × 20-day holds ≈ 35–45 steady-state open; the cap binds
  only in clusters).
- 2026-12-01 — Entry at the close of filing date + 1 trading day
  (project's close-based convention; conservative — filing-day moves not
  captured). Board date never the availability date (Cadence).
- 2026-12-01 — Universe: S&P 500 at entry date (Wikipedia changes table,
  #100/#102/#105 method). No market-cap filter. Prices Yahoo raw closes;
  dividends excluded with the conservative bias stated (§6).
- 2026-12-01 — Classifier: rule-based, written in full in §3 before
  validation; the bare phrase screen is a screen, not a signal. Validation
  bar pre-registered: precision ≥80% AND recall ≥50% for NEW on a fresh
  40-filing sample (seed 7, excluding the probe's 30), one pass — below
  the bar the test BLOCKS, no re-tuning on the same sample.
- 2026-12-01 — A1: random entry-date shuffle (timing destroyed, names
  kept), 5 seeds (42 binding). Placebo: 200 perms of the signal→name
  shuffle (selection destroyed, dates kept), rebuilt, V-1/V-2/V-3 verbatim.
  Rejected: a month-shuffle placebo (entry dates are the timing claim's
  carrier — shuffling them would test timing, not selection, and the
  clustered dates must stay in the placebo so drift cannot void
  spuriously).
- 2026-12-01 — Power: expected ~400–680 NEW/year after earnings
  exclusion → low-thousands of OOS trades; detectable edge ~0.36–0.46%/
  trade at 80% power depending on realised n; <150 trades → INCONCLUSIVE,
  signal not widened.
- 2026-12-01 — Second protocol for the paper bar named pre-signal: Gate C
  on the pooled trade list.
- 2026-12-01 — Build order: classifier + validation first (this phase),
  then the full fetch; the test runs only on the full verified window,
  else BLOCKS.
- 2026-12-01 — Design FROZEN. No signal computed under it.

---

**Deviation log (pre-run; no signal computed under this design):**

- **D-1 — Disqualifier list and date extraction corrected (2026-12-01,
  found by the classifier smoke test on probe filings, corrected before
  validation).** (i) The §3.2 condition-4 list as first written included
  `under its` / `under the` / `pursuant to` / `remaining under` /
  `remaining available under`. The smoke test on the probe's NXP filing
  showed the list kills a genuine NEW sentence: "authorized a $5 billion
  share repurchase program in addition to the $1.3 billion remaining
  under the prior authorization" contains both `remaining under` and
  `under the`. Those five phrases are removed; the remaining
  disqualifiers are `existing` / `previously authorized` / `previously
  approved` / `as part of`, with an `existing` exception when the
  sentence also contains `replac…` (a new program replacing the existing
  one is NEW). (ii) `previously disclosed` / `previously announced` /
  `as previously` were ADDED: the smoke test on the probe's GEO filing
  showed "As previously disclosed, the Board authorized and approved an
  increase … from $500 million to $1.25 billion" would otherwise classify
  as NEW (it describes the earlier authorization that the ASR sits
  under); with the addition the filing classifies EXECUTION, matching the
  probe's hand check. (iii) Authorization-date extraction was corrected:
  dates are taken only from sentences carrying authorization language
  (`authoriz` / `approv` / `board`), latest date ≤ filing date, bare
  month capped at the filing date — the first version took the earliest
  date in a ±2-sentence passage, which returned NXP's quarter-end date
  (September 27) instead of the authorization month (October). GEO's ASR
  sentence is still disqualified (`existing` + `as part of`). (iv) Rule (b)
  for present-tense verbs was refined: `announces` / `approves` now also
  qualify on an increase marker (`increase` / `increased` / `additional`),
  while `authorizes` still requires `new` — the probe's trap finding is
  specific to "authorizes" describing an existing program, and the NXP
  headline ("Announces $5 Billion Increase in Share Repurchase
  Authorization") is an announcement, not a description; without this
  the classifier took NXP's subtype from a later CEO-quote sentence
  (initiation instead of increase). Subtype is census-only (pooled
  verdict primary), but the headline is the better evidence. These are
  rule corrections against the probe's own hand-checked examples, made
  before the validation sample is drawn — no signal exists yet.
  **Smoke-test note (same date):** the first smoke run used the adsh
  prefix as the CIK for UAMY (0001104659) and GEO (0001193125) and got
  404s — those prefixes are the filing AGENT's CIK (Toppan Merrill,
  Donnelley). The Archives path needs the ISSUER CIK, which is the efts
  `ciks[0]` field (UAMY 0000101538, GEO 0000923796). The validation
  fetch uses `v["cik"]` from the probe's efts file (the issuer CIK) —
  this was a smoke-test error, not a design error, and it is recorded
  here so the run worker does not repeat it.
- **D-2 — Exhibit location method corrected (2026-12-01, found by the
  classifier smoke test, corrected before validation).** §3.1 as first
  written located EX-99.1 via `index.json` type prefix `EX-99.1`. Verified
  on this VM: `index.json`'s `type` field is the icon type (`text.gif`
  for every item), not the exhibit type — the type-prefix route cannot
  work. The probe's working method (classify_sample3.py) is: body from
  submissions `primaryDocument` (authoritative), EX-99.1 by filename regex
  `(ex[-_]?99[-_]?1|exhibit[-_]?99[-_]?1|ex991)` on the `index.json`
  names. That regex fails when the press-release filename carries no 99-1
  marker (GM: `gmq32026pressreleaseandfin.htm`). The probe's fallback for
  those filings was the complete-submission `.txt` — verified 403 (Akamai
  Access Denied) from this VM on 2026-12-01, as is `-index.html` (also
  403); document `.htm` files fetch fine (200). The frozen method is
  therefore: body = submissions `primaryDocument`; exhibits = filename
  regex when it matches, otherwise ALL non-body, non-report `.htm` files
  in the filing directory concatenated (excludes `R*.htm` report files,
  index files, XBRL/css/js/image/zip artifacts). The classifier's input
  is body + exhibits text. The `.txt` route is NOT used anywhere in this
  test. This is a fetch-method correction, made before validation — no
  signal exists yet.
- **D-3 — Classifier revision round 2 (2026-12-01, after round-1
  validation FAILED at precision 17/22 = 77.3% vs the ≥80% bar; recorded
  BEFORE any validation on a new sample).** Implements the revision
  hypothesis recorded in the verification log §1.1/§1.2, which diagnosed
  two single failure modes. (i) **Structure-aware segmentation (§3.1):**
  block-level HTML tags (`</p>`, `</li>`, `</tr>`, `</td>`, `</div>`,
  headings, `<br>`, lists, tables) now insert a sentence boundary
  before tags are stripped, and bullet markers (`•`, `◦`, `▪`) split
  sentences — headlines, bullets, and table cells no longer merge into
  mega-sentences. (ii) **Proximity constraints (§3.2):** the auth verb
  and the repurchase noun must sit within **25 words** of each other in
  the same sentence, and the amount within **30 words** of the verb/noun
  span (the plan form counts as its own span). (iii) **Disqualifier
  scoping (§3.2 condition 4):** `as previously`, `previously disclosed`,
  and `as part of` remain hard disqualifiers (they attach to the
  authorization event itself — GEO's "As previously disclosed, the Board
  authorized…" stays non-NEW). `existing`, `previously authorized`,
  `previously approved`, `previously announced` are now program-scope:
  they do NOT disqualify when the phrase is followed within 4 words by
  `program` or `plan` (it modifies the program receiving new dollars,
  not the authorization — SKY "increase … to the Company's existing
  share repurchase program", PXLW "increase Company's previously
  announced stock repurchase program", ESTC "authorized a new $500
  million repurchase program … under the existing program"). The D-1
  `replac…` exception for `existing` is retained. (iv) **Verb list:**
  `refreshed` / `refresh` and `increases` added (SKY "the Board …
  refreshed the share repurchase authorization"; GEO headline "INCREASES
  SHARE REPURCHASE AUTHORIZATION TO $1.25 BILLION" — previously the
  headline verb was not in the list, so the amount read was the $950M
  asset-sale price). (v) **Noun pattern:** `repurchase of … common
  stock` widened from 60 to 80 characters and to `common (stock|shares)`,
  and `repurchase up to` added as a noun phrase — the operative noun in
  two genuine round-1 TPs was otherwise invisible to the regex (Ellington
  "may repurchase up to $20 million … common shares"; "authorized the
  repurchase of up to $300 million … Class A common stock"), so the
  splitter in (i) would otherwise separate their noun from their verb.
  (vi) **Subtype markers (§3.3):** `increases` and `refresh` added
  (census-only; POWW/GEO "INCREASES" subtype errors in round 1).
  **Parameter justification (measured, not tuned to a verdict):** on
  round-1's 17 true-positive auth sentences, verb–noun gaps are ≤ 12
  words once the noun-pattern fix in (v) is applied (the raw max of 38
  was an artefact of the regex missing the operative phrase); on the 5
  false positives the gaps are 19–590 words, except AVAX (8) and TFX
  (19), which the splitter in (i) removes — proximity alone does not fix
  those two, the splitter does. Windows 25/30 sit between the genuine
  (≤ 12) and the residual mega-sentence gaps (≥ 35 where proximity is
  the operative guard). **Pre-commitment:** these thresholds are frozen
  in this deviation; a smoke check that the revised code runs on the
  round-1 sample is implementation verification only (no validation
  claim, no threshold changes whatever it shows); the verdict on this
  revision comes solely from a fresh sample under a new seed (seed 99),
  excluding both the probe's 30 and round-1's 40, one pass, same
  ≥80% precision / ≥50% recall bar. If it fails, the test BLOCKS again
  with no further revision in this round.
