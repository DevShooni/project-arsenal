# Arsenal research handoff

This is Pearleye's project-facing organization of the Muse handoff artifacts. It is a curated working view; the complete extracted handoff trees are retained separately:

- Addendum 1 source: imports/muse_handoff/
- Addendum 2 source: imports/muse_handoff_addendum2/
- Full source bundle: imports/muse_source_bundle/ (archive SHA-256 `f2cf40efa240641f7e530673f41c48f78d3de2d7d117e70514bf14c2b024ab83`; 105/105 manifest entries verified).

The source archives are not overlaid into Pearleye's application code. The complete Muse source bundle is now preserved at `imports/muse_source_bundle/`; its 105 manifest entries verified successfully. It includes the paper engine, QV panel sources/data, design references, historical records, and index generator. These materials are staged for review only and have not been integrated or executed. Muse-specific files such as AGENTS.md, MEMORY.md, and the test-107 watcher remain in their source tree and are not installed as Pearleye instructions or run by this project.

## Layout

- briefs/gemini_app_brief.md — original strategy/project brief.
- design/foundation_design_2026-12-03.md — recovered 707-line foundation design from Downloads; exact SHA-256 is recorded in the project reconciliation doc.
- registry/ — arsenal_status.json, tests_index.json, findings.json, and grades_v9.csv. The app seed/import path reads this folder.
- phase2a/original/ — original Phase 2A replay report, numbers, and leg diagnosis.
- phase2a/rerun/ — the latest re-run core report and numbers, plus the separate diagnostics script, checkpoint, and log.
- test107/data_verification_log.md — 13F fetch and verification record.
- provenance/ADDENDUM.md and ADDENDUM2.md — package notes from both addenda.

## Phase 2A chronology

The core re-run is a counted run under its frozen pre-registration. It returned +149.58% against the +159.29% RSP benchmark, with monthly t=2.3751 and max drawdown 22.12%; the core book verdict remained FAIL.

The diagnostics appendix in phase2a/rerun/report.md is a separate variation run under the same pre-registration, not a rerun of the core. It records P4 PASS, P5 VOIDED (V-2 and V-3 fire), and P7 F=0. R1-off is a non-binding diagnostic; the registered design keeps R1 on. The placebo void is not rescued by F=0.

## Test 107 status

The latest included handoff reports #107 paused at 126,910 / 148,324 fetched. Its approximately 330 MB A1 snapshot is not included. The watcher script remains only in the raw Muse handoff; it is not copied here or executed.

## Provenance

- arsenal_handoff_addendum.tar.gz — SHA-256 6a34a5d3686721ef98639340a912206324db34a88495b2908ac79bd020c881a4
- arsenal_handoff_addendum2.tar.gz — SHA-256 f27c7e84cf1dcca147f23d29596540e4c2df9b6a60954b1916fce3bc02ab2a1c

The foundation design was recovered from `/Users/maccheese/Downloads/foundation_design.md` and copied byte-for-byte to `design/foundation_design_2026-12-03.md`. The full source bundle is extracted under `imports/muse_source_bundle/` and remains separate from application code. It contains `paper_engine/`, `qv_panel/`, `build_tests_index.py`, and `design/foundation_design.md`; its manifest and foundation-design hash were verified. The file at `/Users/maccheese/Downloads/arsenal_handoff.tar.gz` remains a local duplicate of Addendum 2 by SHA-256, not the full source archive. The human owner has clarified that no Neon draft exists; Pearleye is the implementation under review.

The archived AG-001 remains unchanged under `imports/muse_handoff_addendum2/`. Its current Pearleye-facing replacement is [`docs/assignments/AG-001-foundation-reconciliation.md`](../../docs/assignments/AG-001-foundation-reconciliation.md); the director approved the brief, and Luna completed it here without contacting another agent.

Files in this directory are copies organized by Pearleye use. The original extracted files remain available under the two source directories above.
