"""Eight-stage R&D curriculum, guardrails, and Quant AI assignment briefs."""

from typing import Dict, Optional, Tuple

from pearleye.domain.enums import (
    ResearchStage,
    Verdict,
    canonical_research_stage,
)
from pearleye.domain.models import RDHypothesis


RD_STAGE_ORDER = [
    ResearchStage.QUESTION.value,
    ResearchStage.DATA.value,
    ResearchStage.CONSTRUCTION.value,
    ResearchStage.FIRST_WINDOW.value,
    ResearchStage.PLACEBO_FRAGILITY.value,
    ResearchStage.SECOND_WINDOW.value,
    ResearchStage.PAPER.value,
    ResearchStage.ADMISSION.value,
]
RD_STAGES = [
    *RD_STAGE_ORDER,
    ResearchStage.REJECTED.value,
    ResearchStage.BLOCKED.value,
    ResearchStage.LEGACY_REVIEW.value,
]
RD_STAGE_DETAILS = [
    {"stage": "question", "number": 0, "title": "The question"},
    {"stage": "data", "number": 1, "title": "Data"},
    {"stage": "construction", "number": 2, "title": "Construction"},
    {"stage": "first_window", "number": 3, "title": "First window"},
    {"stage": "placebo_fragility", "number": 4, "title": "Placebo and fragility"},
    {"stage": "second_window", "number": 5, "title": "Second window"},
    {"stage": "paper", "number": 6, "title": "Paper"},
    {"stage": "admission", "number": 7, "title": "Admission"},
    {"stage": "legacy_review", "number": None, "title": "Legacy / mapping required"},
]

# Closed families established by the 118-test Arsenal record (zero re-skins)
CLOSED_FAMILIES: Dict[str, Tuple[str, ...]] = {
    "ta_price_only": ("bollinger", "rsi", "macd", "chart pattern", "head and shoulders", "supertrend", "ema crossover", "gap fade", "overnight drift"),
    "fitted_price_models": ("hmm", "ornstein-uhlenbeck", "ou pair", "kalman", "hurst", "garch filter", "johansen", "lstm price"),
    "sentiment_text": ("gdelt", "8-k tone", "twitter sentiment", "reddit sentiment", "news tone", "llm text"),
    "ml_fundamentals_xbrl": ("gbm fundamentals", "xbrl median", "buyback actuals", "buyback announcement"),
    "funding_contrarian": ("funding-rate extreme", "contrarian funding"),
    "microstructure_1m": ("1-minute", "1m microstructure", "rest triangular arb", "scalping"),
    "calendar_effects": ("turn-of-month", "halving cycle", "calendar"),
    "index_reconstitution": ("s&p 500 reconstitution", "index addition"),
}


def check_closed_family_guardrail(family: str, title: str, payer_mechanism: str) -> Optional[str]:
    """Return rejection reason if a proposal falls inside a closed Arsenal family, else None."""
    fam_norm = family.strip().lower()
    if fam_norm in CLOSED_FAMILIES:
        return f"Closed family '{family}' is blocked by R&D Foundations (zero re-skins)."
    haystack = f"{title} {payer_mechanism}".lower()
    for closed_key, keywords in CLOSED_FAMILIES.items():
        for kw in keywords:
            if kw in haystack:
                return f"Matches closed family '{closed_key}' via keyword '{kw}'."
    return None


def _has_stage0_power(hyp: RDHypothesis) -> bool:
    """Require 150 independent episodes or 60 monthly cycles with tail bounds."""
    enough_episodes = hyp.expected_trades >= 150
    enough_cycles = hyp.expected_monthly_cycles >= 60 and hyp.tail_bounds_defined
    return enough_episodes or enough_cycles


def validate_stage_transition(current_stage: str, next_stage: str, hyp: RDHypothesis) -> None:
    """Enforce one-step curriculum order and the stage-0 power gate.

    Artifact review remains a documented researcher attestation; the current
    hypothesis record does not yet store each stage's immutable evidence.
    """
    current = canonical_research_stage(current_stage)
    target = canonical_research_stage(next_stage)
    if target not in RD_STAGES:
        raise ValueError(f"Unknown R&D stage: {next_stage}")
    if target == ResearchStage.LEGACY_REVIEW.value:
        raise ValueError("Legacy records need an explicit new pass; they cannot be advanced through the curriculum.")
    if current in {
        ResearchStage.REJECTED.value,
        ResearchStage.BLOCKED.value,
        ResearchStage.LEGACY_REVIEW.value,
    }:
        raise ValueError(f"Terminal R&D stage '{current}' cannot be advanced.")

    if target in {ResearchStage.REJECTED.value, ResearchStage.BLOCKED.value}:
        return
    if current not in RD_STAGE_ORDER:
        raise ValueError(f"Cannot transition from {current_stage} to {next_stage}")

    current_index = RD_STAGE_ORDER.index(current)
    target_index = RD_STAGE_ORDER.index(target)
    if target_index != current_index + 1:
        expected = RD_STAGE_ORDER[current_index + 1] if current_index + 1 < len(RD_STAGE_ORDER) else "a terminal outcome"
        raise ValueError(
            f"R&D stage transition blocked ({current} -> {target}); next stage is {expected}."
        )

    if target == ResearchStage.DATA.value:
        violation = check_closed_family_guardrail(hyp.family, hyp.title, hyp.payer_mechanism)
        if violation:
            raise ValueError(violation)
        if not _has_stage0_power(hyp):
            raise ValueError(
                "Stage 0 power check failed: require 150 independent episodes, or "
                "60 independent monthly carry/options cycles with defined tail bounds."
            )

    if target in {
        ResearchStage.PLACEBO_FRAGILITY.value,
        ResearchStage.SECOND_WINDOW.value,
        ResearchStage.PAPER.value,
        ResearchStage.ADMISSION.value,
    } and hyp.verdict != Verdict.PASS:
        raise ValueError(f"Cannot advance to {target} without a PASS verdict for the completed stage.")


def render_quant_ai_prompt(hyp: RDHypothesis) -> str:
    """Build a copy-pasteable assignment contract aligned to the eight stages."""
    stage = canonical_research_stage(hyp.stage)
    stage_label = next((item["title"] for item in RD_STAGE_DETAILS if item["stage"] == stage), stage)
    legacy_notice = (
        "LEGACY WARNING: This record is historical context, not a pass under the eight-stage curriculum. "
        "Do not continue it as a new pass; create a new hypothesis/config and link this record as prior evidence.\n"
        if stage == ResearchStage.LEGACY_REVIEW.value
        else ""
    )
    power = (
        f"registered target: {hyp.expected_trades} independent episodes, "
        f"{hyp.expected_monthly_cycles} monthly cycles, tail bounds defined: {hyp.tail_bounds_defined} "
        "(minimum: 150 episodes OR 60 cycles with tail bounds)"
    )
    return (
        "ROLE: Quantitative Researcher and Strategy Engineer for Project Pearleye\n"
        "STANDARDS: Follow docs/ALGO_DEVELOPMENT_CURRICULUM.md and docs/RD_FOUNDATIONS.md.\n\n"
        f"ASSIGNMENT ID: {hyp.hyp_id}\n"
        f"TITLE: {hyp.title}\n"
        f"FAMILY: {hyp.family}\n"
        f"RISK TIER: {hyp.tier.value}\n"
        f"CURRENT STAGE: {stage} — {stage_label}\n"
        f"{legacy_notice}"
        f"EXISTING NOTES / EXIT ATTESTATIONS: {hyp.notes or 'None'}\n"
        f"STRUCTURAL PAYER / MECHANISM: {hyp.payer_mechanism}\n"
        f"DATA ROUTE: {hyp.data_route}\n"
        f"GUARDRAIL (WHAT PASSING RULES OUT): {hyp.guardrail}\n"
        f"COST MODEL: {hyp.cost_model}\n"
        f"BENCHMARK: {hyp.benchmark}\n"
        f"POWER TARGET: {power}\n\n"
        "THE EIGHT STAGES (in order):\n"
        "0. Question: mechanism, falsification conditions, spawn guardrail.\n"
        "1. Data: provenance, PIT/census/coverage checks, freshness, verification log.\n"
        "2. Construction: pure signal, identifier profile, frozen config and hash, benchmark and costs.\n"
        "3. First window: one counted run, Ruler v2 tally, concentration, episodes, temporal spread.\n"
        "4. Placebo and fragility: P4/P5/P7, random twins, permutation file, F=0.\n"
        "5. Second window: pre-declared untouched window, same frozen config.\n"
        "6. Paper: at least two protocols, sustained paper results, broker-fill validation.\n"
        "7. Admission: standalone or portfolio-only contributor track, book-level decision and record. For contributors, record correlation before combined return and run the sign-flip bootstrap.\n\n"
        "HARD RULES:\n"
        "1. No closed-family re-skins; stop at any failed stage.\n"
        "2. Verify data before computing signals. Freeze config, windows, seeds, costs and gates before the first counted run.\n"
        "3. Run each pre-registered window once; a changed config or chart is a new pass.\n"
        "4. Long-only equity placebo must isolate selection excess from market beta.\n"
        "5. Paper requires a clean first-window gate, placebo/fragility pass, second-window pass, and two protocols.\n"
        "6. Live capital is outside this assignment and requires a separate decision.\n\n"
        "REQUIRED ARTIFACTS:\n"
        "- Stage 0-2: hypothesis and falsification note, data verification log, identifier profile, frozen preregistration/config hash.\n"
        "- Stage 3: results/numbers.json, results/trades.csv, equity curve, computed gate and concentration diagnostics.\n"
        "- Stage 4: random books/twins, rebuilt placebo permutations, fragility variations and verdict.\n"
        "- Stage 5: linked second-window preregistration, results and verdict.\n"
        "- Stage 6: paper logs under two protocols, fills, slippage reconciliation and governor log.\n"
        "- Stage 7: admission record with standalone/contributor track and book-level finding.\n"
    )
