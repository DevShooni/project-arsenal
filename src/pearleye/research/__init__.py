"""Research gates and artifact importers."""

from pearleye.research.gates import GateEvaluation, GateInput, compute_hhi, compute_t_stat, evaluate_ruler_v2
from pearleye.research.importers import (
    import_arsenal_bundle,
    import_grades_csv,
    import_tests_index_json,
    summarize_phase2a_json,
)
from pearleye.research.rd_pipeline import (
    CLOSED_FAMILIES,
    RD_STAGES,
    RD_STAGE_DETAILS,
    RDHypothesis,
    check_closed_family_guardrail,
    render_quant_ai_prompt,
    validate_stage_transition,
)

__all__ = [
    "CLOSED_FAMILIES",
    "GateEvaluation",
    "GateInput",
    "RDHypothesis",
    "RD_STAGES",
    "RD_STAGE_DETAILS",
    "check_closed_family_guardrail",
    "compute_hhi",
    "compute_t_stat",
    "evaluate_ruler_v2",
    "import_arsenal_bundle",
    "import_grades_csv",
    "import_tests_index_json",
    "render_quant_ai_prompt",
    "summarize_phase2a_json",
    "validate_stage_transition",
]
