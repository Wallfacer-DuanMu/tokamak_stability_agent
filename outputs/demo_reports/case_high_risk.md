# Demo Report - case_high_risk

## Case summary
- 场景定位：高风险工况
- 目标用途：展示系统如何输出保守运行或安全退出建议
- 预期风险等级：risky

## Representative features
- Greenwald 占比高于 1.0
- q95 低于 2.5
- MHD 活动高于 0.6
- 辐射损失比例高于 0.5

## Demo talking points
1. 综合风险应进入 `risky` 区间。
2. 规则层会优先输出保守模式、停止爬坡、必要时安全停 shot 等建议。
3. 这是展示“规则优先于 AI”的最佳案例。
4. 解释层只能总结高风险来源，不能修改 `overall_risk` 或降低风险等级表述。

## Suggested demo narrative
可用于说明：当多个关键约束同时逼近或超过经验阈值时，系统会优先给出可追踪的安全动作建议，而不是生成看似聪明但不可验证的自由文本结论。
