"""运行模式与建议动作规则模块。"""

from __future__ import annotations

from config.thresholds import OPERATION_MODE_HINTS, PHYSICS_LIMITS
from core.schema import PhysicsSnapshot, PlasmaState


def _get_float(result: dict[str, float | str], key: str, default: float = 0.0) -> float:
    value = result.get(key, default)
    if isinstance(value, str):
        return default
    return float(value)


def _append_unique(items: list[str], value: str) -> None:
    if value not in items:
        items.append(value)


def _build_physics_flags(state: PlasmaState, physics: PhysicsSnapshot, scoring_result: dict[str, float | str]) -> list[str]:
    flags = list(physics.flags)

    greenwald_fraction = _get_float(scoring_result, "greenwald_fraction", physics.greenwald_fraction or 0.0)
    beta_proxy = _get_float(scoring_result, "beta_proxy", physics.normalized_beta or 0.0)
    overall_risk = _get_float(scoring_result, "overall_risk")
    power_loading = _get_float(scoring_result, "power_loading")

    if greenwald_fraction > 0.9:
        _append_unique(flags, "density_control_required")
    if beta_proxy >= float(PHYSICS_LIMITS["beta_proxy"]["risky"]):
        _append_unique(flags, "beta_control_required")
    if state.q95 < 2.5:
        _append_unique(flags, "q95_conservative_window")
    if state.mhd_level > 0.6:
        _append_unique(flags, "mhd_high")
    if overall_risk > 60.0:
        _append_unique(flags, "overall_risk_high")
    if power_loading >= float(PHYSICS_LIMITS["power_loading"]["risky"]):
        _append_unique(flags, "power_loading_high")
    if state.rad_fraction >= float(PHYSICS_LIMITS["rad_fraction"]["risky"]):
        _append_unique(flags, "radiation_high")

    return flags


def _build_recommended_actions(state: PlasmaState, scoring_result: dict[str, float | str]) -> list[str]:
    actions: list[str] = []

    greenwald_fraction = _get_float(scoring_result, "greenwald_fraction")
    beta_proxy = _get_float(scoring_result, "beta_proxy")
    overall_risk = _get_float(scoring_result, "overall_risk")

    if greenwald_fraction > 0.9:
        _append_unique(actions, "暂停密度爬升。")
        _append_unique(actions, "必要时降低燃料注入。")

    if beta_proxy >= float(PHYSICS_LIMITS["beta_proxy"]["risky"]):
        _append_unique(actions, "降低辅助加热功率。")
        _append_unique(actions, "避免继续升压。")

    if state.q95 < 2.5:
        _append_unique(actions, "进入保守运行模式。")
        _append_unique(actions, "避免进一步提升电流或压力梯度。")

    if state.mhd_level > 0.6:
        _append_unique(actions, "建议终止爬坡。")
        _append_unique(actions, "减少激进控制动作。")
        _append_unique(actions, "必要时准备安全停 shot。")

    if state.rad_fraction >= float(PHYSICS_LIMITS["rad_fraction"]["risky"]):
        _append_unique(actions, "关注辐射损失通道，避免杂质累积继续上升。")

    if overall_risk > 60.0:
        _append_unique(actions, "执行安全退出或受控结束流程。")

    if not actions:
        _append_unique(actions, "维持当前工况并持续监测关键约束指标。")
        _append_unique(actions, "如需提性能，建议小步增量调整并观察反馈。")

    return actions


def _resolve_operation_mode(state: PlasmaState, scoring_result: dict[str, float | str]) -> str:
    overall_risk = _get_float(scoring_result, "overall_risk")
    risk_level = str(scoring_result.get("risk_level", "warning"))
    greenwald_fraction = _get_float(scoring_result, "greenwald_fraction")
    beta_proxy = _get_float(scoring_result, "beta_proxy")

    if overall_risk > 60.0:
        return "terminate_or_safe_exit"
    if state.mhd_level > 0.6 or state.q95 < 2.5:
        return "conservative"
    if risk_level == "safe" and greenwald_fraction < 0.85 and beta_proxy < float(PHYSICS_LIMITS["beta_proxy"]["warning"]):
        return "baseline"
    return "protective_monitoring"


def suggest_actions(
    state: PlasmaState,
    physics: PhysicsSnapshot,
    scoring_result: dict[str, float | str],
) -> dict[str, str | list[str]]:
    """根据评分结果返回运行模式与建议动作。"""

    operation_mode = _resolve_operation_mode(state, scoring_result)
    recommended_actions = _build_recommended_actions(state, scoring_result)
    physics_flags = _build_physics_flags(state, physics, scoring_result)

    return {
        "operation_mode": operation_mode,
        "recommended_actions": recommended_actions,
        "physics_flags": physics_flags,
        "operation_hint": OPERATION_MODE_HINTS.get(operation_mode, "当前运行模式暂无额外说明。"),
    }
