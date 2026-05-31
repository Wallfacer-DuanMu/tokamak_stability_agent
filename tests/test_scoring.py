"""scoring 模块测试。"""

from core.physics import compute_physics_snapshot
from core.schema import PlasmaState
from core.scoring import score_state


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


def test_score_state_returns_structured_stage2_result() -> None:
    state = make_state()

    result = score_state(state, compute_physics_snapshot(state))

    assert result["risk_level"] in {"safe", "warning", "risky"}
    assert 0.0 <= float(result["overall_risk"]) <= 100.0
    assert 0.0 <= float(result["confinement_score"]) <= 100.0
    assert 0.0 <= float(result["stability_score"]) <= 100.0


def test_high_risk_case_produces_risky_level() -> None:
    state = make_state(
        Bt=3.0,
        Ip=3.0,
        ne=4.0,
        Te=35.0,
        P_aux=90.0,
        a=1.0,
        q95=2.4,
        mhd_level=0.9,
        rad_fraction=0.5,
    )

    result = score_state(state, compute_physics_snapshot(state))

    assert result["density_risk"] >= 60.0
    assert result["beta_risk"] >= 60.0
    assert result["q95_risk"] >= 60.0
    assert result["mhd_risk"] >= 60.0
    assert result["radiation_risk"] >= 60.0
    assert result["power_risk"] >= 60.0
    assert result["risk_level"] == "risky"


def test_boundary_values_do_not_crash() -> None:
    state = make_state(Bt=0.0, Ip=0.0, a=0.0)

    result = score_state(state, compute_physics_snapshot(state))

    assert result["power_risk"] == 0.0
    assert result["overall_risk"] >= 0.0


def test_safe_case_stays_in_safe_or_warning_zone() -> None:
    state = make_state(ne=8.0, Te=10.0, P_aux=15.0, q95=4.0, mhd_level=0.1, rad_fraction=0.08)

    result = score_state(state, compute_physics_snapshot(state))

    assert result["overall_risk"] < 60.0
    assert result["risk_level"] in {"safe", "warning"}
