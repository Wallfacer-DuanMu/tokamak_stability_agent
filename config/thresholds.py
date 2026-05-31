"""阶段 2：集中管理托卡马克稳定性评估阈值。"""

THRESHOLDS = {
    "Bt": {"min": 3.0, "max": 8.0, "unit": "T", "description": "环向磁场强度"},
    "Ip": {"min": 5.0, "max": 15.0, "unit": "MA", "description": "等离子体电流"},
    "ne": {"min": 5.0, "max": 20.0, "unit": "1e19 m^-3", "description": "电子密度"},
    "Te": {"min": 5.0, "max": 30.0, "unit": "keV", "description": "电子温度"},
    "P_aux": {"min": 0.0, "max": 100.0, "unit": "MW", "description": "辅助加热功率"},
    "R": {"min": 4.0, "max": 8.0, "unit": "m", "description": "大半径"},
    "a": {"min": 1.0, "max": 3.0, "unit": "m", "description": "小半径"},
    "q95": {"min": 2.5, "max": 7.0, "unit": "-", "description": "边界安全因子"},
    "Z_eff": {"min": 1.0, "max": 3.5, "unit": "-", "description": "有效电荷数"},
    "mhd_level": {"min": 0.0, "max": 1.0, "unit": "-", "description": "MHD 活动强度归一化指标"},
    "rad_fraction": {"min": 0.0, "max": 0.6, "unit": "-", "description": "辐射功率占比"},
}

PHYSICS_LIMITS = {
    "greenwald_fraction": {
        "warning": 0.85,
        "risky": 1.00,
        "unit": "-",
        "description": "Greenwald 密度占比",
    },
    "beta_proxy": {
        "warning": 2.5,
        "risky": 4.0,
        "unit": "-",
        "description": "beta 代理指标",
    },
    "q95": {
        "safe_min": 3.0,
        "warning_min": 2.6,
        "unit": "-",
        "description": "边界安全因子窗口",
    },
    "mhd_level": {
        "warning": 0.4,
        "risky": 0.7,
        "unit": "-",
        "description": "MHD 活动强度归一化指标",
    },
    "rad_fraction": {
        "warning": 0.25,
        "risky": 0.40,
        "unit": "-",
        "description": "辐射功率占比",
    },
    "power_loading": {
        "warning": 0.8,
        "risky": 1.2,
        "unit": "MW / (MA*T)",
        "description": "归一化功率负荷代理",
    },
}

RISK_LEVEL_BOUNDARIES = {
    "safe_max": 30.0,
    "warning_max": 60.0,
}

OPERATION_MODE_HINTS = {
    "baseline": "常规稳态窗口，适合作为安全演示工况。",
    "performance": "性能优先窗口，需要进一步结合约束条件评估。",
    "protective": "保护性运行窗口，后续规则层应收紧建议动作。",
}
