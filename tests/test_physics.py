"""physics 模块测试。"""

from core.physics import (
    calc_beta_proxy,
    calc_greenwald_density_limit,
    calc_greenwald_fraction,
    calc_power_loading,
    calc_pressure_proxy,
    compute_physics_snapshot,
    evaluate_physics_features,
)
from core.schema import PlasmaState


def make_state(**overrides: float) -> PlasmaState:
    base = {
        "Bt": 5.3,
        "Ip": 8.0,
        "ne": 11.0,
        "Te": 15.0,
        "P_aux": 30.0,
        "R": 6.2,
        "a": 2.0,
        "q95": 3.5,
        "Z_eff": 1.8,
        "mhd_level": 0.2,
        "rad_fraction": 0.1,
    }
    base.update(overrides)
    return PlasmaState(**base)


def test_physics_functions_compute_expected_positive_values() -> None:
    state = make_state()

    assert calc_greenwald_density_limit(state) > 0.0
    assert calc_greenwald_fraction(state) > 0.0
    assert calc_pressure_proxy(state) == 165.0
    assert calc_beta_proxy(state) > 0.0
    assert calc_power_loading(state) > 0.0


def test_evaluate_physics_features_returns_required_metrics() -> None:
    state = make_state()

    features = evaluate_physics_features(state)

    assert set(features) == {
        "greenwald_fraction",
        "pressure_proxy",
        "beta_proxy",
        "power_loading",
        "flags",
    }
    assert isinstance(features["flags"], list)


def test_compute_physics_snapshot_populates_stage2_fields() -> None:
    state = make_state()

    snapshot = compute_physics_snapshot(state)

    assert snapshot.greenwald_fraction is not None
    assert snapshot.normalized_beta is not None
    assert snapshot.stored_energy_index == calc_pressure_proxy(state)
    assert snapshot.density_margin is not None


def test_high_risk_case_sets_expected_flags() -> None:
    state = make_state(Bt=2.0, ne=3.0, a=1.0, Te=30.0, P_aux=80.0, q95=2.4, mhd_level=0.8, rad_fraction=0.45)

    features = evaluate_physics_features(state)

    assert "density_limit_exceeded" in features["flags"]
    assert "beta_high" in features["flags"]
    assert "power_loading_high" in features["flags"]
    assert "q95_low" in features["flags"]
    assert "mhd_active" in features["flags"]
    assert "radiation_high" in features["flags"]


def test_zero_denominator_related_inputs_do_not_crash() -> None:
    state = make_state(Bt=0.0, Ip=0.0, a=0.0)

    features = evaluate_physics_features(state)

    assert features["greenwald_fraction"] == 0.0
    assert features["beta_proxy"] == 0.0
    assert features["power_loading"] == 0.0
