"""实验记录与配置文件存储工具。"""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any


from core.schema import PlasmaState

BASE_DIR = Path(__file__).resolve().parent
EXPERIMENTS_DIR = BASE_DIR / "outputs" / "experiments"


DEFAULT_EXPERIMENT_STATE = PlasmaState(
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
    shot_id="new_experiment",
)


def ensure_experiments_dir() -> Path:
    EXPERIMENTS_DIR.mkdir(parents=True, exist_ok=True)
    return EXPERIMENTS_DIR


def _now_stamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def experiment_path(experiment_id: str) -> Path:
    return ensure_experiments_dir() / f"{experiment_id}.json"


def list_experiments() -> list[dict[str, Any]]:
    ensure_experiments_dir()
    records: list[dict[str, Any]] = []
    for path in sorted(EXPERIMENTS_DIR.glob("*.json"), reverse=True):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        payload["_path"] = str(path)
        records.append(payload)
    return records


def load_experiment(experiment_id: str) -> dict[str, Any] | None:
    path = experiment_path(experiment_id)
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _state_to_dict(state: PlasmaState) -> dict[str, Any]:
    return asdict(state)


def create_experiment(
    name: str,
    description: str = "",
    state: PlasmaState | None = None,
    source: str = "manual",
) -> dict[str, Any]:
    ensure_experiments_dir()
    state = state or DEFAULT_EXPERIMENT_STATE
    experiment_id = f"exp_{_now_stamp()}"
    record = {
        "experiment_id": experiment_id,
        "name": name,
        "description": description,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "source": source,
        "status": "draft",
        "state": _state_to_dict(state),
        "last_report": None,
    }
    save_experiment(record)
    return record


def save_experiment(record: dict[str, Any]) -> None:
    ensure_experiments_dir()
    experiment_id = str(record["experiment_id"])
    path = experiment_path(experiment_id)
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")


def update_experiment_result(
    record: dict[str, Any],
    state: PlasmaState,
    report_summary: dict[str, Any],
) -> dict[str, Any]:
    updated = dict(record)
    updated["status"] = "completed"
    updated["updated_at"] = datetime.now().isoformat(timespec="seconds")
    updated["state"] = _state_to_dict(state)
    updated["last_report"] = report_summary
    save_experiment(updated)
    return updated


def delete_experiment(experiment_id: str) -> bool:
    path = experiment_path(experiment_id)
    if not path.exists():
        return False
    path.unlink()
    return True


def reset_sample_history() -> None:
    """重置为三条默认历史记录。"""

    ensure_experiments_dir()
    for path in EXPERIMENTS_DIR.glob("*.json"):
        try:
            path.unlink()
        except Exception:
            continue

    samples = [
        {
            "experiment_id": "exp_case_safe_window",
            "name": "安全运行窗口",
            "description": "展示低风险 baseline 工况",
            "created_at": "2026-05-23T00:00:00",
            "source": "history",
            "status": "completed",
            "state": {
                "Bt": 5.3,
                "Ip": 8.0,
                "ne": 0.42,
                "Te": 15.0,
                "P_aux": 28.0,
                "R": 6.2,
                "a": 2.0,
                "q95": 3.5,
                "Z_eff": 1.8,
                "mhd_level": 0.18,
                "rad_fraction": 0.12,
                "shot_id": "case_safe_window",
            },
            "last_report": None,
        },
        {
            "experiment_id": "exp_case_near_limit",
            "name": "接近不稳定边界",
            "description": "展示 warning 区间",
            "created_at": "2026-05-23T00:00:00",
            "source": "history",
            "status": "completed",
            "state": {
                "Bt": 5.1,
                "Ip": 7.7,
                "ne": 0.88,
                "Te": 15.8,
                "P_aux": 40.0,
                "R": 6.2,
                "a": 2.0,
                "q95": 2.7,
                "Z_eff": 2.0,
                "mhd_level": 0.5,
                "rad_fraction": 0.28,
                "shot_id": "case_near_limit",
            },
            "last_report": None,
        },
        {
            "experiment_id": "exp_case_high_risk",
            "name": "高风险工况",
            "description": "展示 risky 与受控退出建议",
            "created_at": "2026-05-23T00:00:00",
            "source": "history",
            "status": "completed",
            "state": {
                "Bt": 4.8,
                "Ip": 7.2,
                "ne": 1.12,
                "Te": 19.5,
                "P_aux": 58.0,
                "R": 6.2,
                "a": 2.0,
                "q95": 2.3,
                "Z_eff": 2.4,
                "mhd_level": 0.75,
                "rad_fraction": 0.56,
                "shot_id": "case_high_risk",
            },
            "last_report": None,
        },
    ]

    for sample in samples:
        save_experiment(sample)
