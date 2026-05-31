"""rules 模块测试。"""

from core.physics import compute_physics_snapshot
from core.rules import suggest_actions
from core.schema import PlasmaState
from core.scoring import score_state


def test_suggest_actions_returns_baseline_for_safe_case() -> None:
    state = PlasmaState(
        Bt=5.3,
        Ip=8.0,
        ne=0.45,
        Te=15.0,
        P_aux=30.0,
        R=6.2,
        a=2.0,
        q95=3.6,
        Z_eff=1.8,
        mhd_level=0.2,
        rad_fraction=0.1,
    )

    physics = compute_physics_snapshot(state)
    scoring_result = score_state(state, physics)
    result = suggest_actions(state, physics, scoring_result)

    assert result["operation_mode"] == "baseline"
    assert "维持当前工况并持续监测关键约束指标。" in result["recommended_actions"]


def test_suggest_actions_returns_safe_exit_for_high_risk_case() -> None:
    state = PlasmaState(
        Bt=4.8,
        Ip=7.2,
        ne=1.1,
        Te=19.0,
        P_aux=55.0,
        R=6.2,
        a=2.0,
        q95=2.3,
        Z_eff=2.3,
        mhd_level=0.78,
        rad_fraction=0.42,
    )

    physics = compute_physics_snapshot(state)
    scoring_result = score_state(state, physics)
    result = suggest_actions(state, physics, scoring_result)

    assert result["operation_mode"] == "terminate_or_safe_exit"
    assert "建议终止爬坡。" in result["recommended_actions"]
    assert "执行安全退出或受控结束流程。" in result["recommended_actions"]
    assert "overall_risk_high" in result["physics_flags"]
