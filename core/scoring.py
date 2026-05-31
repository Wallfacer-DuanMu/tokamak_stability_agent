"""风险评分模块。"""

from __future__ import annotations

from config.thresholds import PHYSICS_LIMITS, RISK_LEVEL_BOUNDARIES
from config.weights import RISK_WEIGHTS, SUBSCORE_WEIGHTS
from core.physics import calc_beta_proxy, calc_greenwald_fraction, calc_power_loading
from core.schema import PhysicsSnapshot, PlasmaState


def clamp_score(value: float) -> float:
    """将风险分数限制在 0 到 100 之间。"""

    return max(0.0, min(100.0, value))


def linear_risk(value: float, warning: float, risky: float) -> float:
    """按告警阈值与危险阈值生成线性风险分数。"""

    if value <= warning:
        if warning <= 0:
            return 0.0
        return clamp_score(30.0 * value / warning)

    if risky <= warning:
        return 100.0

    return clamp_score(30.0 + 70.0 * (value - warning) / (risky - warning))


def inverse_window_risk(value: float, safe_min: float, warning_min: float) -> float:
    """对 q95 这类过低更危险的指标进行评分。"""

    if value >= safe_min:
        return 0.0
    if value <= warning_min:
        return 100.0

    span = safe_min - warning_min
    if span <= 0:
        return 100.0
    return clamp_score(100.0 * (safe_min - value) / span)


def calc_density_risk(state: PlasmaState) -> float:
    limits = PHYSICS_LIMITS["greenwald_fraction"]
    return linear_risk(
        calc_greenwald_fraction(state),
        warning=float(limits["warning"]),
        risky=float(limits["risky"]),
    )


def calc_beta_risk(state: PlasmaState) -> float:
    limits = PHYSICS_LIMITS["beta_proxy"]
    return linear_risk(
        calc_beta_proxy(state),
        warning=float(limits["warning"]),
        risky=float(limits["risky"]),
    )


def calc_q95_risk(state: PlasmaState) -> float:
    limits = PHYSICS_LIMITS["q95"]
    return inverse_window_risk(
        state.q95,
        safe_min=float(limits["safe_min"]),
        warning_min=float(limits["warning_min"]),
    )


def calc_mhd_risk(state: PlasmaState) -> float:
    limits = PHYSICS_LIMITS["mhd_level"]
    return linear_risk(
        state.mhd_level,
        warning=float(limits["warning"]),
        risky=float(limits["risky"]),
    )


def calc_radiation_risk(state: PlasmaState) -> float:
    limits = PHYSICS_LIMITS["rad_fraction"]
    return linear_risk(
        state.rad_fraction,
        warning=float(limits["warning"]),
        risky=float(limits["risky"]),
    )


def calc_power_risk(state: PlasmaState) -> float:
    limits = PHYSICS_LIMITS["power_loading"]
    return linear_risk(
        calc_power_loading(state),
        warning=float(limits["warning"]),
        risky=float(limits["risky"]),
    )


def weighted_average(scores: dict[str, float], weights: dict[str, float]) -> float:
    """按权重计算加权平均。"""

    total_weight = sum(weights.values())
    if total_weight <= 0:
        return 0.0

    weighted_sum = sum(scores[key] * weights[key] for key in weights)
    return weighted_sum / total_weight


def resolve_risk_level(overall_risk: float) -> str:
    """根据综合风险分数解析风险等级。"""

    if overall_risk <= float(RISK_LEVEL_BOUNDARIES["safe_max"]):
        return "safe"
    if overall_risk <= float(RISK_LEVEL_BOUNDARIES["warning_max"]):
        return "warning"
    return "risky"


def score_state(state: PlasmaState, physics: PhysicsSnapshot) -> dict[str, float | str]:
    """根据输入工况与物理特征输出结构化评分结果。"""

    risk_components = {
        "density_risk": calc_density_risk(state),
        "beta_risk": calc_beta_risk(state),
        "q95_risk": calc_q95_risk(state),
        "mhd_risk": calc_mhd_risk(state),
        "radiation_risk": calc_radiation_risk(state),
        "power_risk": calc_power_risk(state),
    }

    overall_risk = weighted_average(
        {
            "density": risk_components["density_risk"],
            "beta": risk_components["beta_risk"],
            "q95": risk_components["q95_risk"],
            "mhd": risk_components["mhd_risk"],
            "radiation": risk_components["radiation_risk"],
            "power": risk_components["power_risk"],
        },
        RISK_WEIGHTS,
    )

    confinement_risk = weighted_average(
        {
            "density": risk_components["density_risk"],
            "radiation": risk_components["radiation_risk"],
            "power": risk_components["power_risk"],
        },
        SUBSCORE_WEIGHTS["confinement"],
    )
    stability_risk = weighted_average(
        {
            "beta": risk_components["beta_risk"],
            "q95": risk_components["q95_risk"],
            "mhd": risk_components["mhd_risk"],
        },
        SUBSCORE_WEIGHTS["stability"],
    )

    return {
        **risk_components,
        "greenwald_fraction": float(physics.greenwald_fraction or calc_greenwald_fraction(state)),
        "beta_proxy": float(physics.normalized_beta or calc_beta_proxy(state)),
        "power_loading": calc_power_loading(state),
        "overall_risk": overall_risk,
        "risk_score": overall_risk,
        "risk_level": resolve_risk_level(overall_risk),
        "confinement_score": clamp_score(100.0 - confinement_risk),
        "stability_score": clamp_score(100.0 - stability_risk),
    }
