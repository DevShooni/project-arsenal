# Handoff Manifest Spec

**Version:** v1 (draft).
**Purpose:** Every handoff bundle carries a manifest so the receiver never guesses what is inside. The 713-vs-707 line error and the "archives lack the engine" error both came from a receiving agent inferring contents instead of reading a manifest.

## Format

A file named `MANIFEST.md` at the root of every bundle (tarball, folder, or upload). Human-readable Markdown, machine-checkable fields. One manifest per bundle; the manifest is the authority for that bundle.

## Required sections

1. **Bundle:** name, date (UTC), built by (agent/human), purpose (one line).
2. **Contents:** a table — `path | lines | bytes | SHA-256`. Every file in the bundle appears; no file without a hash. Binary files list `binary` under lines.
3. **Exclusions:** what was deliberately left out and why (e.g. venvs, multi-GB caches, secrets) + how to regenerate it.
4. **Verification:** the exact commands to re-check (`sha256sum -c`, `wc -l`).
5. **Known gaps:** what the bundle does NOT contain that the receiver might expect.
6. **Manifest version:** v1.

## Generation

- File list: `find <dir> -type f` (excluding venvs, caches, `__pycache__`), sorted.
- Per file: `sha256sum` and `wc -l` (text files only).
- Record exclusions explicitly. Never silently omit a file.

## Verification on receipt

- The receiver re-computes SHA-256 for every listed file **before using the bundle** and reports mismatches.
- A mismatch, or a listed file that is missing, means the bundle is not used until corrected.
- Line counts are advisory. SHA-256 is authoritative.

## Adoption

- Applies to all future handoffs in both directions (director → Orca, Orca → director).
- The handoff INDEX entry for a bundle references its `MANIFEST.md`.
- First use: the next return bundle (AG-001 review return) and any new tarball.

## Example (illustrative, abridged — not a real manifest)

```
# MANIFEST.md — arsenal_handoff_addendum2 (illustrative)
Bundle: arsenal_handoff_addendum2.tar.gz
Date: 2026-12-04 15:52 PST
Built by: Moose (director)
Purpose: Orca Muse bootstrap + current state

| path | lines | bytes | sha256 |
| MOOSE_BOOTSTRAP.md | 120 | 8,410 | d344… |
| ORCAMUSE_FIRST_PROMPT.md | 45 | 3,102 | 9a1b… |

Exclusions: venvs, multi-GB raw caches (regeneration in DATA_MANIFEST.md).
Verification: tar -tzf arsenal_handoff_addendum2.tar.gz ; sha256sum -c MANIFEST.sha256
Known gaps: foundation_design.md is in the MAIN tarball, not this addendum.
Manifest version: v1
```
