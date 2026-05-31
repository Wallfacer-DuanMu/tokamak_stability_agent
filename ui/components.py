"""Streamlit 展示组件。"""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path

import pandas as pd

from core.schema import PlasmaState, RiskReport

DISCLAIMER_TEXT = "AI 仅负责解释和报告表达，不参与托卡马克物理裁决或控制决策。"

RISK_BADGE_MAP = {
    "safe": "绿色 / Safe",
    "warning": "黄色 / Warning",
    "risky": "红色 / Risky",
    "unknown": "灰色 / Unknown",
}

RISK_STYLE_MAP = {
    "safe": {"bg": "#e8f7ee", "border": "#1f9d55", "text": "#17663a", "dot": "#22c55e"},
    "warning": {"bg": "#fff7e6", "border": "#f59e0b", "text": "#9a6700", "dot": "#f59e0b"},
    "risky": {"bg": "#fdecec", "border": "#dc2626", "text": "#991b1b", "dot": "#ef4444"},
    "unknown": {"bg": "#f3f4f6", "border": "#9ca3af", "text": "#4b5563", "dot": "#9ca3af"},
}


def get_status_badge(risk_level: str) -> str:
    """返回简单的风险标签文本表示。"""

    return RISK_BADGE_MAP.get(risk_level, RISK_BADGE_MAP["unknown"])


def build_status_badge_html(risk_level: str) -> str:
    """返回带颜色反馈的风险标签 HTML。"""

    level = risk_level if risk_level in RISK_STYLE_MAP else "unknown"
    style = RISK_STYLE_MAP[level]
    label = get_status_badge(level)
    return (
        "<div style=\"display:flex;align-items:center;gap:10px;"
        f"padding:10px 14px;border-radius:12px;background:{style['bg']};"
        f"border:1px solid {style['border']};color:{style['text']};font-weight:600;\">"
        f"<span style='display:inline-block;width:12px;height:12px;border-radius:999px;background:{style['dot']};'></span>"
        f"<span>状态标签：{label}</span>"
        "</div>"
    )


def load_sample_cases(data_path: str | Path) -> pd.DataFrame:
    """读取示例工况数据。"""

    return pd.read_csv(data_path)


def build_state_from_row(row: pd.Series) -> PlasmaState:
    """将示例数据行转换为 PlasmaState。"""

    return PlasmaState(
        Bt=float(row["Bt"]),
        Ip=float(row["Ip"]),
        ne=float(row["ne"]),
        Te=float(row["Te"]),
        P_aux=float(row["P_aux"]),
        R=float(row["R"]),
        a=float(row["a"]),
        q95=float(row["q95"]),
        Z_eff=float(row["Z_eff"]),
        mhd_level=float(row["mhd_level"]),
        rad_fraction=float(row["rad_fraction"]),
        shot_id=str(row.get("shot_id", "sample-shot")),
    )


def report_to_display_dict(report: RiskReport) -> dict[str, object]:
    """提取适合页面展示的报告字段。"""

    return {
        "confinement_score": round(report.confinement_score, 2),
        "stability_score": round(report.stability_score, 2),
        "risk_level": report.risk_level,
        "operation_mode": report.operation_mode,
        "recommended_actions": list(report.recommended_actions),
        "physics_flags": list(report.physics_flags),
    }


def serializable_raw_metrics(report: RiskReport) -> dict[str, object]:
    """将原始结果转换为可展示字典。"""

    raw_metrics = dict(report.raw_metrics)
    if "input_state" in raw_metrics:
        raw_metrics["input_state"] = asdict(raw_metrics["input_state"])
    if "physics_snapshot" in raw_metrics:
        raw_metrics["physics_snapshot"] = asdict(raw_metrics["physics_snapshot"])
    return raw_metrics
