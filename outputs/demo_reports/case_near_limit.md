# Demo Report - case_near_limit

## Case summary
- 场景定位：接近不稳定边界
- 目标用途：展示系统如何识别 warning 区间并给出保护性建议
- 预期风险等级：warning

## Representative features
- Greenwald 占比接近 0.9
- beta proxy 偏高
- q95 接近 2.7
- MHD 活动处于中等偏高水平

## Demo talking points
1. 综合风险会进入 `warning` 区间。
2. 规则层通常会输出 `protective_monitoring` 等较保守运行模式。
3. 建议动作会更强调放缓加热节奏、关注密度与稳定性边界。
4. 解释层只能引用已有结构化结论，不能创造新的物理因果链。

## Suggested demo narrative
可用于说明：当工况接近约束边界但尚未进入最高风险区时，系统的价值在于及时给出“不要继续激进爬坡”的结构化提醒，并把原因清楚翻译出来。
