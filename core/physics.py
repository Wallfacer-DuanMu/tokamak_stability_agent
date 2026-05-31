"""物理特征计算模块。"""

from __future__ import annotations

from core.schema import PhysicsSnapshot, PlasmaState

BETA_PROXY_COEFFICIENT = 0.30
EPSILON = 1e-9


def safe_divide(numerator: float, denominator: float) -> float:
    """执行安全除法，避免非法分母导致崩溃。"""

    if abs(denominator) <= EPSILON:
        return 0.0
    return numerator / denominator


def calc_greenwald_density_limit(state: PlasmaState) -> float:
    """计算 Greenwald 密度极限。"""

    minor_radius_area = 3.141592653589793 * (state.a**2)
    return safe_divide(state.Ip, minor_radius_area)


def calc_greenwald_fraction(state: PlasmaState) -> float:
    """计算当前密度占 Greenwald 极限的比例。"""

    density_limit = calc_greenwald_density_limit(state)
    return safe_divide(state.ne, density_limit)


def calc_pressure_proxy(state: PlasmaState) -> float:
    """计算压力代理指标。"""

    return state.ne * state.Te


def calc_beta_proxy(state: PlasmaState) -> float:
    """计算 beta 代理指标。"""

    magnetic_term = state.Bt**2
    return BETA_PROXY_COEFFICIENT * safe_divide(calc_pressure_proxy(state), magnetic_term)


def calc_power_loading(state: PlasmaState) -> float:
    """计算归一化功率负荷代理。"""

    current_field_product = state.Ip * state.Bt
    return safe_divide(state.P_aux, current_field_product)


def evaluate_physics_features(state: PlasmaState) -> dict[str, float | list[str]]:
    """评估阶段 2 需要的核心物理特征。"""

    greenwald_fraction = calc_greenwald_fraction(state)
    pressure_proxy = calc_pressure_proxy(state)
    beta_proxy = calc_beta_proxy(state)
    power_loading = calc_power_loading(state)

    flags: list[str] = []
    if greenwald_fraction >= 1.0:
        flags.append("density_limit_exceeded")
    elif greenwald_fraction >= 0.85:
        flags.append("density_near_limit")

    if beta_proxy >= 4.0:
        flags.append("beta_high")
    elif beta_proxy >= 2.5:
        flags.append("beta_elevated")

    if power_loading >= 1.2:
        flags.append("power_loading_high")
    elif power_loading >= 0.8:
        flags.append("power_loading_elevated")

    if state.q95 < 2.6:
        flags.append("q95_low")
    if state.mhd_level >= 0.7:
        flags.append("mhd_active")
    if state.rad_fraction >= 0.4:
        flags.append("radiation_high")

    return {
        "greenwald_fraction": greenwald_fraction,
        "pressure_proxy": pressure_proxy,
        "beta_proxy": beta_proxy,
        "power_loading": power_loading,
        "flags": flags,
    }


def compute_physics_snapshot(state: PlasmaState) -> PhysicsSnapshot:
    """根据输入工况生成物理特征快照。"""

    features = evaluate_physics_features(state)
    greenwald_fraction = float(features["greenwald_fraction"])

    return PhysicsSnapshot(
        normalized_beta=float(features["beta_proxy"]),
        greenwald_fraction=greenwald_fraction,
        stored_energy_index=float(features["pressure_proxy"]),
        density_margin=max(0.0, 1.0 - greenwald_fraction),
        flags=list(features["flags"]),
    )
