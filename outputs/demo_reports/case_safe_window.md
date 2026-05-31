# Demo Report - case_safe_window

## Case summary
- 场景定位：安全运行窗口
- 目标用途：展示系统在较宽松参数下如何输出基线运行建议
- 预期风险等级：safe

## Representative features
- Greenwald 占比预计低于 0.8
- q95 保持在 3.0 以上
- MHD 活动较低
- 辐射损失比例较低

## Demo talking points
1. 物理层与评分层会先给出低风险结构化结论。
2. 规则层应偏向 `baseline` 或温和监测模式。
3. 解释层只负责把结构化结果翻译成更适合展示的中文说明。
4. 即使切换到 LLM 模式，也不能改动风险等级和建议动作。

## Suggested demo narrative
可用于说明：当密度、q95、MHD 和辐射损失都处在相对舒适区间时，系统不会输出激进动作，而是强调维持当前工况并持续监测关键约束指标。
