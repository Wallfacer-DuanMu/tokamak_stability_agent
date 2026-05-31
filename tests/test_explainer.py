"""explainer 模块测试。"""

from agent.explainer import build_template_explanation, explain_report
from config.llm import LLMConfig
from core.schema import RiskReport


def make_report() -> RiskReport:
    return RiskReport(
        confinement_score=78.0,
        stability_score=71.5,
        risk_level="warning",
        operation_mode="baseline",
        recommended_actions=["降低辅助加热节奏", "避免继续提升密度"],
        physics_flags=["density_near_limit", "beta_elevated"],
        explanation="",
        raw_metrics={
            "scoring_result": {
                "overall_risk": 42.5,
            }
        },
    )


def test_build_template_explanation_contains_core_fields() -> None:
    explanation = build_template_explanation(make_report())

    assert "warning" in explanation
    assert "baseline" in explanation
    assert "42.5" in explanation
    assert "AI 仅负责解释和归纳" in explanation


def test_explain_report_uses_template_when_disabled() -> None:
    report = make_report()
    config = LLMConfig(enabled=False, mode="template")

    explanation = explain_report(report, config=config)

    assert explanation == build_template_explanation(report)


def test_explain_report_falls_back_to_template_without_api_key() -> None:
    report = make_report()
    config = LLMConfig(enabled=True, mode="llm", api_key_env="NON_EXISTENT_TEST_KEY", fallback_to_template=True)

    explanation = explain_report(report, config=config)

    assert explanation == build_template_explanation(report)
