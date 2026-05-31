"""项目主流程编排模块。"""

from __future__ import annotations

from agent.explainer import explain_report
from core.physics import compute_physics_snapshot
from core.rules import suggest_actions
from core.schema import PlasmaState, RiskReport
from core.scoring import score_state


def run_assessment(state: PlasmaState) -> RiskReport:
    """串联物理计算、评分、规则建议和解释层，生成统一报告。"""

    physics = compute_physics_snapshot(state)
    scoring_result = score_state(state, physics)
    rule_result = suggest_actions(state, physics, scoring_result)

    report = RiskReport(
        confinement_score=float(scoring_result["confinement_score"]),
        stability_score=float(scoring_result["stability_score"]),
        risk_level=str(scoring_result["risk_level"]),
        operation_mode=str(rule_result["operation_mode"]),
        recommended_actions=list(rule_result["recommended_actions"]),
        physics_flags=list(rule_result["physics_flags"]),
        explanation="",
        raw_metrics={
            "input_state": state,
            "physics_snapshot": physics,
            "scoring_result": scoring_result,
            "rule_result": rule_result,
        },
    )
    report.explanation = explain_report(report)
    return report


def run_pipeline(state: PlasmaState) -> RiskReport:
    """兼容旧调用名。"""

    return run_assessment(state)
