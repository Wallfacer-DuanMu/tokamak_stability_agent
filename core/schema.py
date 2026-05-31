"""项目核心数据结构定义。"""

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class PlasmaState:
    """输入工况的最小结构定义。"""

    Bt: float
    Ip: float
    ne: float
    Te: float
    P_aux: float
    R: float
    a: float
    q95: float
    Z_eff: float
    mhd_level: float
    rad_fraction: float
    shot_id: str = "demo-shot"
    timestamp: str | None = None
    notes: str = ""


@dataclass(slots=True)
class PhysicsSnapshot:
    """物理层产出的结构化特征，阶段 2 再补计算逻辑。"""

    normalized_beta: float | None = None
    greenwald_fraction: float | None = None
    stored_energy_index: float | None = None
    density_margin: float | None = None
    flags: list[str] = field(default_factory=list)


@dataclass(slots=True)
class RiskReport:
    """对外输出的最小风险报告结构。"""

    confinement_score: float
    stability_score: float
    risk_level: str
    operation_mode: str
    recommended_actions: list[str] = field(default_factory=list)
    physics_flags: list[str] = field(default_factory=list)
    explanation: str = "阶段 4 再补解释层内容。"
    raw_metrics: dict[str, Any] = field(default_factory=dict)
