# Antigravity Handoffs — Project Director's Assignment Queue

**Roles.** Moose (here) is Project Director: logic design,
brainstorm, decisions, curriculum, pre-registrations — all the
thinking happens here. Antigravity (in `pearleye` on the Mac) is
deployment/engineering: it builds what the assignments specify.
Antigravity is rate-limited, so assignments are batched, complete,
and self-contained — each one must be executable without a
back-and-forth. An assignment that needs a clarifying question to
execute is not ready to hand off.

**How an assignment reaches Antigravity.** Decided by the user
(see MEMORY.md). Until then, assignments are written here and wait
in this folder.

## Conventions

- One assignment = one file, named `AG-NNN-short-name.md`
  (e.g. `AG-001-foundation-core.md`), numbered in order.
- An assignment contains: goal (one paragraph), context (which
  design docs it implements, with paths), scope (what is in,
  what is explicitly out), files to create/change, acceptance
  criteria (commands to run and what must pass), and what NOT
  to do (no live money, no new scope, no re-tuning).
- Nothing in an assignment re-opens a decision the director
  already made. If Antigravity finds a design gap, it reports
  back; it does not redesign.
- `INDEX.md` in this folder tracks every assignment: number,
  title, date handed off, status (queued / handed off / in
  progress / done / returned with questions), and the outcome.

## Status

AG-001 (foundation core, P1) queued 2026-12-04 — the first
assignment. No assignments handed off yet. The curriculum (v1)
is the first design the director has finished since the role was
set; the foundation design and the Phase 2A work are the backlog
it draws from.
