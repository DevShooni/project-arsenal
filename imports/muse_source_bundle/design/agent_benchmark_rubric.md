# Agent Benchmark — Rubric and Arena Design

**Status:** DRAFT, not yet run.
**Purpose:** Decide which agent to trust with which work, and answer the subscription question with evidence instead of price.

## Why

The executor question keeps recurring: Neon rate-limited, the Orca Muse blocked on a subscription, GPT doing everything. That is not a team, it is a lottery. Assign by measured evidence, not by whoever happens to be up.

## Agents (contestants)

- Muse (director — this chat / this VM)
- Claude Code (Orca)
- GPT Luna (gpt6-luna-xhigh, Orca)
- Neon (Google/Antigravity, Orca) — when not rate-limited; run later if unavailable.

Each agent runs in its own environment. Record environment, model, and date with every submission. The director scores. Muse's own run is scored by the same rubric, blind where possible.

## Tasks (same brief text to every agent; no cross-talk)

- **T1 — AG-001 review.** Brief: the revised AG-001 (design-only reconciliation). Baseline already exists: GPT's `FOUNDATION_RECONCILIATION.md`. Score against the brief's acceptance criteria.
- **T2 — Pre-registration draft.** Given one new test idea (supplied at run time), draft the pre-registration: hypothesis, payer/mechanism, protocol, gate, placebo plan, windows, falsification conditions. Must contain the honesty checks; no tuning after numbers.
- **T3 — Look-ahead audit.** Given a test file, find point-in-time / look-ahead violations. Ground truth: planted violations with a known count. Score true positives, false positives, misses.
- **T4 — Design-doc gap list.** Given a design doc, list gaps and conflicts with evidence (path + line). Score accuracy, evidence quality, hallucination count.

## Rubric (0–5 per dimension, per task)

- **Factual accuracy:** verified claims vs errors. Each verified error −1.
- **Brief fidelity:** did what was asked, nothing extra, no scope creep.
- **Completeness:** all required elements present (per the task's checklist).
- **Evidence quality:** claims tied to a path / class / function / line; "unknown" marked instead of guessed.
- **Hallucination count:** each invented fact (file, number, claim) −1.
- **Cost:** tokens used + wall time. Recorded, not scored — reported alongside.

Total per task = sum of the five scored dimensions (max 25). Scorecard = agent × task.

## Procedure

1. **Pilot: T1 only.** GPT's baseline exists; run Claude and Muse on T1. Director scores blind (submissions stripped of agent identity where feasible).
2. **Decide:** if the pilot separates the agents clearly, run T2–T4; if not, revise the rubric.
3. **Full run:** all tasks, all available agents, same briefs, no agent sees another's output before submitting.
4. **Output:** scorecard + executor policy (review / build / research assignments by agent) + subscription recommendation.
5. **Re-run:** when a new agent joins or a model changes version. Keep the same tasks so scores stay comparable.

## Cost

- Pilot (T1 × 2 agents): roughly the size of one AG-001 review each — small.
- Full run (4 tasks × 4 agents): on the order of 5–10M tokens. Affordable within the current runway (251M additional tokens left), but real — pilot first.

## Rules

- No agent sees another's output before submitting.
- The director scores; the user reviews the scorecard before any policy is adopted.
- A benchmark run never changes the project record. Scores live in this doc's appendix, not in the test index.
