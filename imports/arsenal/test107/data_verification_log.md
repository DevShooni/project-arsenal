# Test #107 — Data verification log (Stage D)

Written BEFORE any breadth, signal, or portfolio computation (design §10).
Status: IN PROGRESS — items are marked PASS only when complete. The engine
does not run until every item below reads PASS (or a deviation is recorded
in the design doc first).

Frozen design: `design/institutional_13f_test107_preregistration.md` (2026-12-01).
Probe: `research/institutional_13f_probe.md`.

## Item 12 — Archives-access outcome (the pilot's 403) — RESOLVED, recorded here

What the design's power pilot hit (§10 item 12): `www.sec.gov/Archives/edgar/data/`
returned 403 even for the probe's known-good URL (Berkshire 0001193125-26-463399),
while `data.sec.gov` and the daily master index still returned 200.

Retry record, run phase (2026-12-01, this VM, UA `Project Arsenal devmoose@muse.ai`):
- 10:18 PST: `data.sec.gov/submissions/CIK0001067983.json` → 200.
- 10:18 PST: Archives `.../data/1067983/000119312526463399/index.json` (the probe's
  known-good URL) → 200. The pilot's 403 on this exact path does NOT reproduce.
- 10:18 PST: daily master `.../daily-index/2026/QTR3/master.20260814.idx` → 200.
- 10:20 PST: Archives `.../data/1067983/000119312526463399/infotable.xml` → 404 —
  my guessed filename, not a block (info-table filenames vary; found via
  index.json per the probe). Cover page `.../xslForm13F_X02/primary_doc.xml` → 200.
- 10:20 PST: `https://www.sec.gov/files/investment/13flist2026q3.txt` → 200;
  OpenFIGI `api.openfigi.com/v3/mapping` POST → 200.
- 10:21 PST: quarterly `.../daily-index/2025/QTR4/master.idx` → 403 AccessDenied,
  twice, AND `.../2026/QTR3/master.idx` → 403. Investigated, NOT a block: the
  quarterly directory listing (200) contains only daily `master.YYYYMMDD.idx`
  files — no quarterly `master.idx` exists at that path, and S3 returns 403
  AccessDenied for a missing key. Enumeration therefore uses the daily masters.
  (First pilot run's 300/300 cover 403s were a separate, own bug: master-index
  field 5 is a full path `edgar/data/.../acc.txt`, not a bare accession — the
  URLs built from it were malformed. Fixed; re-pilot 295/300 OK.)
- Conclusion: the pilot's Archives 403 was transient throttling, now cleared.
  No access block stands. Fetch proceeds at ≤10 req/s with pacing/backoff; if
  a persistent 403 reappears mid-fetch, the run BLOCKS per design §10 item 1
  (no partial-universe run) and the retry record is appended here.

## Item 10 — Environment

- Python 3 (system), numpy 1.26.4, pandas 2.1.4, scipy 1.11.4, requests 2.31.0.
- **pyarrow 17.0.0 was MISSING from the system Python** (found 2026-12-03
  when the A0 snapshot fetch reached its first XML-era filing and crashed
  on `to_parquet` — the first run died after 3,000 no_infotable filings;
  the systemd unit restarted it automatically). Installed 2026-12-03 via
  `pip install --break-system-packages pyarrow==17.0.0` (17.0.0 is the
  newest pyarrow compatible with numpy 1.26.4 — the latest pyarrow requires
  numpy >= 2.0; numpy was NOT upgraded because pandas 2.1.4 / scipy 1.11.4
  predate numpy 2 support). Parquet round-trip verified after install.
  The restarted A0 run re-fetches from scratch (resume only skips OK
  accessions; the first run logged 0 OK), so a0_log.json contains duplicate
  entries for the first ~3,000 filings — dedup by accession when counting
  the parse census (item 2).
- **Info-table filename rule, case-sensitivity bug (found 2026-12-04,
  patched, frozen rules untouched):** the fallback rule in
  `fetch_snapshots.py` matched `.xml` case-sensitively, so filings whose
  info table is named e.g. `RWCM_13F_2014Q3.XML` (uppercase extension)
  logged `no_infotable` even though the table exists. Verified live on 4
  filings (CIKs 1319111, 1389191, 1333978 — all have an uppercase-.XML
  info table). 107 modern-era (2014Q3+) filings in the A0 log are
  no_infotable for this reason (spread over 46 quarters, ~0.4% of
  snapshots). Fix: `nm.lower().endswith(".xml")` (the preferred-name
  check on the line above already used `.lower()`). The running A1 fetch
  loaded the old script, so it will log the same filings as no_infotable;
  after it completes, the affected accessions (modern-era no_infotable in
  the A0 + A1 logs) are re-fetched with the patched script — the resume
  logic re-queues non-OK statuses, so no manual list is needed.
- **VM replaced ~23:57 UTC 2026-12-03** (uptime 1 min after the replacement;
  the A0 fetch died at 19,000/27,664 with no error in its log). Transient
  systemd units do NOT survive a VM replacement, and neither do
  `/usr/local` pip installs — pyarrow was gone after the replacement and
  had to be reinstalled (same command as above; round-trip re-verified).
  Checkpoints on disk survive: a0.parquet (154 MB) + a0_log.json intact,
  A0 resumed from 15,895 OK (todo 11,769, including ~6,000 re-tried
  no_infotable filings — the resume logic only skips OK accessions).
  Lesson: after any VM replacement, reinstall pyarrow first, then relaunch
  the fetch; the unit name must be new (a same-minute stamp collides with
  the dead unit's fragment).
- **Duplicate A0 fetch instances 2026-12-04 ~00:00 UTC:** the 23:58 unit's
  Restart=on-failure fired after the pyarrow reinstall (its crashed
  instance restarted on its own) at the same time as a manual relaunch —
  two processes fetched the same todo concurrently for ~10 min, both
  writing a0.parquet/a0_log.json (and doubling the EDGAR rate to ~18/s).
  Caught by duplicate log lines; both units stopped. Damage check: the
  parquet had NO duplicate rows, but 59 OK accessions were missing from
  it (their chunk was overwritten by the concurrent writer). Repair:
  a0_log.json backed up, deduped by accession (25,000 → 18,941 entries),
  the 59 missing accessions' log entries removed so the resume re-fetches
  them; verified after repair that OK-in-log (15,836) == parquet
  accessions (15,836), 0 missing. Relaunched once (todo 11,828).
  Lesson: after a crash+reinstall, check `pgrep` for a restarted instance
  BEFORE launching a manual replacement; a restarted unit and a manual
  launch are the same fetch twice.
- Seeds: primary 42; A1 {42, 7, 123, 2024, 555}; placebo 42; bootstrap 42.
- EDGAR pacing: token-bucket 9.0 req/s, 10 workers, UA `Project Arsenal devmoose@muse.ai`.
- OpenFIGI: unauthenticated, exchCode US filter (probe rule).

## Item 1 — EDGAR fetch completeness

- [x] Daily-master census (`scripts/fetch_masters.py`, 726 s, 0 master errors):
  **360,145 13F-HR/A filings, 14,028 distinct CIKs, 2010-01-04..2026-10-30**
  (after the two fixes below). Per-quarter filing counts in
  `data/census_summary.json` (2010Q1: 3,185 … 2025Q4: 8,577, 2026Q3: 9,851).
  - Fix 1 (date-filter bug): the first run filtered with the string comparison
    `filing_date <= "2026-10-31"` on YYYYMMDD strings, which dropped ALL 2026
    filings and kept 81 ancient backfilled rows (2000–2009 filings surfacing
    in 2011–2012 daily indexes). Repaired by `scripts/fix_census_2026.py`
    (proper date parse, window 2010-01-01..2026-10-31): +32,658 2026 rows,
    81 pre-2010 rows dropped.
  - Fix 2 (empty SEC listings): the quarterly directory listings for 2013Q3,
    2013Q4, 2014Q2 return 200 with ZERO daily files listed. 2013Q3/Q4
    recovered by direct date-constructed daily-file fetch
    (`scripts/fix_census_gaps.py`: 126/126 trading days OK; the 6 403s were
    market holidays — no file exists those days): +3,803 (2013Q3) + 3,679
    (2013Q4) filings. **2014Q2 NOT recoverable that way**: all 65 weekdays
    403 persistently after 4 retries each with backoff, and the retry of
    master.20140401.idx still 403s — an SEC-side gap for that quarter, not
    throttling (2013Q3/Q4 recovered fine in the same run).
  - efts validated and REJECTED as a census source: 2014Q1 efts search-index
    returns only 263/4,038 filings (6.5% coverage; 0 efts-only, 100% overlap
    on what it returns — it is accurate but incomplete). Not used.
  - 2014Q2 repair via submissions endpoint (`scripts/fetch_submissions_2014q2.py`,
    data.sec.gov, 14,028 CIKs at 5/s): RUNNING. On completion its rows merge
    into the census and get a cover top-up run. Impact statement: 2014Q2
    filings feed only U_2014Q3 (not an OOS signal quarter — OOS starts with
    the 2014Q4 signal, which needs 2014Q3 AUM/snapshots, all present); the gap
    does NOT block the OOS run, it only completes the literal 2010–2026 window.
- [x] Cover fetch (`scripts/fetch_covers.py`): DONE, converged 2026-12-04 ~01:56 UTC.
  Census 375,057 (final, after the merges below).
  Final per-accession status (deduped, keep last): OK 355,187;
  OK_parse_partial 19,820; http_404 50 (final, see adjudication below).
  Usable covers (status OK*): **375,007 of 375,057 = 99.987%**.
  Missing value_total among OK*: 4,833 (filing years 2002, 2010–2013
  mostly, plus a scattering 2014–2025 — those filers drop out of their
  quarters' AUM tables, counted in item 6). Missing report_date among OK*:
  18,706, ALL filing years 2002–2004 and 2010–2013 (pre-2013 text covers
  whose report date does not parse — no OOS impact; OOS needs 2014Q3+).
  - 2014Q2 merge: `filings_2014q2_submissions.csv` (4,012 rows, submissions
    endpoint, 14,028/14,028 CIKs) merged into the census 2026-12-03
    (backup `data/filings_census_pre_2014q2_merge.csv`; 0 accession overlap);
    cover top-up DONE (4,011 OK + 1 OK_parse_partial, all 4,012 with a
    report_date). Census 364,157 after the merge.
  - Census gaps #2 (found 2026-12-03 auditing the universe table):
    Jul–Nov 2011 (8 filings) and Jan–Feb 2013 (1 filing) were SEC
    directory-listing holes of the same kind as 2013Q3/Q4/2014Q2 — the daily
    masters exist and are rich (master.20110815.idx: 806 13F rows;
    master.20130214.idx: 1,106). Repaired by
    `scripts/fix_census_gaps2.py`: +10,900 rows, census **375,057**;
    2011Q3: 3,498; 2011Q4: 3,486; 2013Q1: 3,917. The 9 failed days are all
    market holidays (no file exists). Cover top-up for the new accessions
    was launched while the A0 snapshot fetch was already running (transient
    systemd unit test107-covers-topup2-20261203_2229; todo 10,950) and then
    STOPPED 2026-12-03 ~22:35 UTC after ~5 min: two sec.gov fetchers at
    ~9 req/s each is ~18 req/s aggregate, above the design's ≤10 req/s.
    The unit was stopped cleanly (checkpointed per 2,000-row chunk; the
    unflushed in-memory chunk is re-fetched on resume — no rows were
    flushed, unique accessions still 364,157). No 403s observed during the
    overlap. The top-up then completed via the fetch watch (run todo 3,066,
    DONE in 1,173 s) plus a 79-accession re-run clearing 27 transient
    502/504s, and a final run (todo 50, DONE in 19 s). form_universe.py was
    re-run after the top-up; the A1 draws diffed: **0 changed keys** (all
    47 signal-quarter draws identical; A1 needed set identical, 148,324).
  - **ADJUDICATION — design §10 item 1: PROCEED on 375,007 covers**
    (recorded 2026-12-04, before any signal). The fetch has CONVERGED:
    the final run re-attempted all 50 remaining accessions and got 50
    http_404s in 19 s; the 50 have 8–30 attempts each (median 16) across
    multiple days and runs, all 404. No fetch process is running and the
    watch is retired — no further covers relaunches will come.
    The 50 characterised: 20 distinct CIKs; 30 of the 50 come from 3 CIKs
    (1614187: 13, 1666370: 9, 1630629: 8) that have ZERO OK covers — every
    filing from those managers 404s. Verified live for CIK 1614187
    (Dynamic Technology Lab Pte Ltd): its index.json 404s, its
    primary_doc.xml 404s, and its submissions endpoint returns 200 with 0
    filings — a genuine EDGAR-side absence (documents removed/withdrawn),
    not a fetch bug, throttle, or URL error. The 50 include test filing
    9999999997-11-003191. Filing-date quarters span 2011–2026 (47/50 dated
    ≥2014-07-01; largest cluster 2014Q3 with 11 — 2014Q2 reports filed Aug
    2014). Forms: 47 13F-HR, 3 13F-HR/A.
    Why PROCEED, not BLOCK: (a) §10 item 1's test is "the full 500-manager
    universe is fetched and verified" — it IS: every defined quarter has
    n_u = 500 (all OOS quarters), verified in the re-formed universe. The
    50 are 50 individual (manager, quarter) pairs (0.017% of the 293,853
    latest pairs), not a quarter's universe. (b) The BLOCK rationale is
    bias from fetch-completion-order selection — it does not apply: the 50
    are missing because EDGAR returns 404 for those specific documents,
    not because the fetch stopped early, and no fetch order retrieves
    them. (c) The gap is unclosable: 8–30 attempts each, all 404, across
    days; BLOCK would mean the test can never run. (d) Impact is bounded
    and negligible: at most one manager per affected quarter is replaced
    by the next-ranked filer (the 501st); the 3 fully-absent managers are
    unobservable in every quarter (no AUM anywhere), so they cannot bias
    any quarter's ranking. The 50 are recorded here as permanently missing
    (EDGAR 404), not as a data gap to close.
  - Cover-fetch run-phase fix (2026-12-03, §10 note in the design): the
    .txt fallback for pre-2013 filings (22k distinct 404s → fixed, validated
    on two live 2012 filings). Frozen rules untouched.
- [x] Universe formation (`scripts/form_universe.py`): DONE 2026-12-03
  (re-run after the filing_date bug fix below; the first run's outputs were
  overwritten before any snapshot fetch). Timely filings 292,918; latest per
  (manager, quarter) 289,058; **late (after deadline) excluded 52,263**;
  latest-is-amendment quarters 2,640. A0 snapshots needed 27,664; A1
  snapshots needed 148,324. `data/universe.json` (67 quarters; U defined
  for 66 — 2010Q1 undefined, no 2009Q4 AUM in window, as designed).
  OOS-relevant quarters (2014Q3+) all n_u = 500. Pre-OOS anomalies from the
  census holes (U_2011Q3 = 1, U_2013Q1 = 7 before the repair) are resolved
  by the gaps #2 repair; the universe is re-formed after the cover top-up.
  - BUG FOUND AND FIXED 2026-12-03 (run-phase fix, design §10 note):
    form_universe.py parsed filing_date with bare `pd.to_datetime(...)`,
    which reads YYYYMMDD strings as epoch nanoseconds (all filing dates →
    1970-01-01), so the deadline filter passed everything ("late excluded:
    0"). Fixed with `format="%Y%m%d"` and re-run; the independent late
    count (52,256, vectorised datetime64 compare) agrees with the script's
    52,263 (difference: 7 month-name report dates parsed by different
    paths). Also in the same pass: report_date normalisation for 69
    text-format covers (month-name → quarter-end map); 203 report_dates
    unparseable (garbage like "2329-31-30", all 2010–2013) dropped and
    counted; 3,232 report_dates valid but outside 2010–2026 (mostly 2009
    and earlier backfills) dropped by the quarter-end filter.
- [x] Snapshot fetch (`scripts/fetch_snapshots.py`): A0 COMPLETE 2026-12-04
  01:07 UTC (transient unit test107-snap-a0-20261204_000842; DONE ok=24527/
  30769 in 3507s for the final resumed run). Final census (deduped by
  accession): 27,664 needed filings, all covered — OK 24,527, no_infotable
  3,132, index_http_404 5. a0.parquet: 24,675,748 rows, 24,447 unique
  accessions, 0 duplicate (accession, cusip) rows. The 80 OK accessions
  with no parquet rows are all n_positions=0 (their info tables contain
  only zero-value rows, dropped by the frozen zero-drop rule) — legitimate
  empties, not lost data. The 5 index_http_404s are one manager (CIK
  0001960050), report quarters 2024Q3–2025Q3 — its submission indexes
  404 at fetch time; that manager is simply absent from those quarters'
  snapshot sets (negligible; no rule change).
  - A0 delta top-up DONE 2026-12-04 01:35 UTC (unit
    test107-snap-a0delta-20261204_013039; all 2,261 delta filings
    no_infotable, pre-2013 .txt as expected). Final A0 census: 29,920
    needed, all covered — OK 24,527, no_infotable 5,393, index_http_404 5.
  - A1 fetch RUNNING 2026-12-04 01:39 UTC (transient unit
    test107-snap-a1-20261204_013908; todo 134,228 after seeding 14,096
    accessions from the A0 overlap: a1.parquet seeded with 14,214,407
    rows / 14,054 accessions, a1_log.json with 14,160 entries). A1 needed
    set identical after the universe re-formation (148,324, delta 0).

## Item 2 — Parse verification (TEST parser, not the probe's)

- [x] Probe's on-disk XMLs re-parsed by the test parser
  (`scripts/fetch_snapshots.py::parse_infotable`), 2026-12-03: all 4
  on-disk info tables match the probe's `sample_positions.csv` EXACTLY
  (per-CUSIP value and shares, after applying the test parser's frozen
  rules to the sample): Berkshire 2026-11-16 (30 positions), FMR
  2026-11-10 (5,546), Scion 2025-11-03 (8), Vanguard 2026-01-29 (4,329).
  Raw differences are exactly the frozen zero-drop rule (§1.1): FMR has
  32 zero value/share rows ($38 total) and Vanguard 1 ($1), dropped by the
  test parser and kept in the probe's raw sample. Aggregation collapse
  2.64x–4.09x (probe's ~3x). PRN dropped: FMR 495, others 0.
- [x] Remaining 7 sample filings — 3 verified against the fetched
  snapshots in a0.parquet (2026-12-04, accessions from the probe's
  managers.json): Berkshire 2026-08-14 (29/29 CUSIPs exact, 89 raw rows),
  FMR 2026-08-13 (5,360/5,360 exact; PRN 472, zero 20), Vanguard
  2025-11-07 (4,344/4,344 exact; zero 1). Per-CUSIP value and shares match
  EXACTLY after the frozen rules (PRN drop, zero-drop, aggregate by
  CUSIP). The other 4 probe filings (Berkshire 2026-05-15, FMR
  2026-05-15, Scion 2025-08-14, Scion 2025-05-15) are NOT A0 snapshots —
  superseded by later timely amendments for the same (manager, quarter) —
  so they are verified against a1.parquet once the A1 fetch completes
  (A1 holds every timely filing, including superseded originals).
- [ ] Aggregation collapse (~3x), zero-row drops, PRN exclusions — counted
  in snapshot logs (a0_log.json / a1_log.json) at fetch completion.

## Item 3 — Value-units check per filer (§3 item 6)

- [ ] Pending info tables. Rule (frozen): implied price vs Yahoo quarter-end
  close on ≥5 sampled names per filer-quarter; median ratio within 5% of 1 →
  dollars as reported; ~1,000x → ×1,000 correction for AUM ranking only;
  neither → filer excluded that quarter and counted.
- Pre-check (pilot, counts only): Berkshire cover total 304,196,581,325 ==
  probe's parsed info-table value sum exactly → cover total is the filer's
  own sum, in dollars for Berkshire.

## Item 4 — Equity filter

- [x] SEC 13(f) lists: ALL 67 quarters present (`data/lists13f/cusips_<q>.csv`).
  TXT leg 25/67 quarters (2020q1–2026q3 except 2025q3, 2026q2);
  PDF archive leg (`scripts/fetch_lists_pdf.py`) 42/42 quarters (2010q1–2019q4,
  2025q3, 2026q2 — the last two from /files/investment/, which 404s under the
  archive path). PDF parser validated against the TXT reference: 2025q4 TXT
  set ⊆ PDF set (0 missing); PDF adds 10,032 option CUSIPs (the PDF is the
  full official list incl. options; the TXT was equities-mostly until 2026q1,
  when it doubled to 22,659 CUSIPs with CALL/PUT rows).
  - Note: 2026q1+ lists are ~2x larger (22,659 vs ~12,282 CUSIPs) — the SEC
    added CALL/PUT option rows for the same underlyings. Membership is what the
    filter uses, so this does not change the filter; recorded, not adjusted.
    The operative option exclusion is the OpenFIGI leg (below).
- [ ] OpenFIGI mapping census — RUNNING (transient systemd unit
  test107-openfigi-20261204_021134; batch=10, see note below). Snapshot
  CUSIP set still growing as the A1 fetch adds new CUSIPs (82,978 at
  launch; the mapping re-runs to cover the final set). First 300 CUSIPs:
  mapped 15, invalid-format 189, no_identifier_found 57,
  us_row_not_common_stock 28, no_us_row 11 — the alphabetically-first
  CUSIPs are disproportionately junk (malformed/placeholder CUSIPs from
  old filings); the mapped rate rises past that prefix region.
  - **Mapping run-phase fix 2026-12-04 (script bugs, frozen rules
    untouched):** (1) the first run used BATCH=100 — OpenFIGI's
    unauthenticated tier allows at most 10 mapping jobs per request
    (a 20-job batch returns HTTP 413 "Request may only contain 10 mapping
    jobs"); all batches 0–5 timed out on proxy read timeouts at 120 s.
    Fixed to BATCH=10 (a 10-batch returns in ~1 s with a session).
    (2) Worse, the response parser never unwrapped the per-job
    `{"data": [...]}` envelope — `pick()` received the dict, saw a
    non-list, and logged every CUSIP as a false `no_identifier_found`
    (573 poisoned entries, 0 actually mapped). The run was stopped, the
    parser fixed to unwrap `data` (and record `{"error": ...}` entries),
    the 573 false entries deleted, and the fix verified live (02005N100 →
    ALLY mapped, 037833100 → AAPL mapped, bogus CUSIP →
    no_identifier_found). (3) Transient failures (proxy timeouts /
    disconnects, HTTP 429/5xx) are now retried 3× with backoff and, if
    still failing, are NOT logged — a later run re-tries them instead of
    the resume skipping them forever. The proxy still drops connections
    intermittently (batch 33 hit one; the retry covered it).
  - **Rule (parent, 2026-12-04):** the mapping retries with backoff, and
    if the proxy keeps failing the failure is noted here — the engine does
    NOT silently proceed with unmapped tickers. The mapping census must
    read complete (every snapshot CUSIP in the log or the mapping) before
    the engine runs.

## Item 5 — Deadline freeze + amendments

- [x] Deadline freeze enforced in `form_universe.py` (after the filing_date
  bug fix): 52,263 filings with filingDate after their report quarter's
  45-day deadline excluded from that quarter's snapshot (late filings and
  late amendments do not revise history). 2,640 quarters where the latest
  TIMELY filing is an /A amendment. Count of filings after each quarter's
  deadline is the 52,263 total (per-quarter breakdown in the universe build
  output, recorded in the run log). Spot-check of 3 amended snapshots
  against raw XMLs: pending snapshot fetch (the amended snapshots are in
  the A0 todo; checked at parse verification, item 2).

## Item 6 — Manager universe

- [x] `data/universe.json`: 67 quarters (2010Q1–2026Q3); U defined for 66
  (2010Q1 undefined — no 2009Q4 AUM in window, as designed). n_u = 500 for
  every OOS-relevant quarter (2014Q3+); mean 477.4 over defined quarters
  (early quarters lower where pre-2013 covers are thin — resolved for
  2011Q3/2011Q4/2013Q1 by the gaps #2 repair; universe re-formed after the
  cover top-up). Filers per prev-quarter: 1–8,695 (grows over the window).
  n_u managers with no q filing (comparable-pair exclusions): 3,845 total
  across quarters (max 499 in the hole quarters, ≤ 171 in OOS quarters —
  2026Q3's 438 reflects the window end, not missing data: Q3 filings are
  still arriving). AUM cutoff 2014Q4: $4,989,955; top-1 $420.3B.
  Cutoff 2026Q2: $8.55B; top-1 $5,723.5B. No padding, no substitution (design
  §2); realised |U_q| reported per quarter in universe.json.

## Item 7 — PIT leakage check

- [ ] Pending engine build. Rules enforced in code: no snapshot used before its
  quarter's deadline; no reportDate keying anywhere; entry dates strictly
  after deadlines.

## Item 8 — Yahoo prices

- [x] SPY bars fetched 2010-01-04..2026-10-30 (4,233 bars, query1 chart API,
  raw closes). Anchor: SPY 2020-01-02 = $324.86999512 vs $324.87 (|diff|
  $0.00001 — PASS).
- [x] AAPL anchor: #102's AAPL.csv (4,233 bars, 2010-01-04..2026-10-30)
  2020-01-02 close $75.08750153 vs $75.09 (|diff| $0.0025, rounds to the
  anchor — PASS). Per-name coverage is re-verified at the price-fetch
  stage (fetch_prices.py copies #102 files only if the last bar is
  >= 2026-10-01, else re-fetches).
- [ ] Per-name coverage — pending eligible-ticker set (price fetch stage).

## Item 9 — Per-quarter universe

- [ ] Pending breadth build. (Breadth distribution deciles only — no returns —
  until the log is complete.)

## Item 11 — Scale

- [ ] Pending fetch completion (raw bytes, snapshot counts, timings).

## Design-estimate note (not a rule deviation)

Design §13 estimates the universe fetch at "~68k requests ≈ 2 hrs", but
forming the top-500 by prior-quarter AUM requires one cover-page fetch per
13F-HR/A filing (~350k requests, ~10.5 h at fair-access pacing) — the ranking
cost was not counted in the design. The A1 random subsets need their own
snapshots too (~96k (manager, quarter) pairs ≈ 192k requests ≈ 5.8 h; the
pairs are shared across adjacent signal quarters). All frozen rules are
followed exactly; only the time estimate was off. Total fetch budget ≈
350k (covers) + ~67k (A0 snapshots) + ~192k (A1 snapshots) + ~4.3k (masters)
≈ 613k requests ≈ 19 h background. If EDGAR access degrades persistently
during the A1 fetch, the fallback is a recorded deviation (A1 pool restricted
to managers with fetched snapshots) or BLOCK — decided before any A1 numbers
are computed, never silently.

## Concurrent-run duplicate rows in a1.parquet (2026-12-04, recorded for the continuation coordinator)

On 2026-12-04 ~12:46–12:57 UTC the A1 snapshot fetch ran TWICE concurrently: the stage watcher relaunched it (unit test107-snap-a1-20261204_124827, PID 5599) while the old unit (test107-snap-a1-20261204_121827) also auto-restarted itself via systemd Restart=on-failure (PID 5643). Both ran the identical command with no file lock and checkpoint-wrote to the same data/snapshots/a1.parquet. The duplicate was stopped from the main session (old unit stopped 12:57 UTC; single process PID 5599 confirmed).

Verified damage: a1.parquet holds 30,745,484 rows; 174,841 (accession, cusip) pairs appear exactly twice, byte-identical across all columns (value, shares) — the signature of the same accessions fetched twice, not legitimate voting-authority splits. ~616 accessions affected (~0.57% of rows). Do NOT edit the parquet while the fetch runs. Required before the engine runs: deduplicate data/snapshots/a1.parquet on (accession, cusip) keeping one copy, and re-verify the row count against the log (already_done). Root cause: two relaunch mechanisms (systemd auto-restart + watcher relaunch) can both fire. Fix applied to hooks/scripts/test107_stage_watch.sh the same day: the watcher now checks for an existing active/activating test107-snap-a1-* unit before relaunching, so it will not launch a second copy while one is alive or auto-restarting.
