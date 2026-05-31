"""阶段 2：集中管理风险评分权重。"""

RISK_WEIGHTS = {
    "density": 0.25,
    "beta": 0.20,
    "q95": 0.15,
    "mhd": 0.20,
    "radiation": 0.10,
    "power": 0.10,
}

SUBSCORE_WEIGHTS = {
    "confinement": {
        "density": 0.45,
        "radiation": 0.30,
        "power": 0.25,
    },
    "stability": {
        "beta": 0.35,
        "q95": 0.30,
        "mhd": 0.35,
    },
}

RULE_PRIORITIES = {
    "hard_limit": 100,
    "warning": 60,
    "advisory": 30,
}
