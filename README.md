# Tokamak Stability Agent MVP

![运行截图](./运行截图.png)

一个面向强场托卡马克运行场景的 AI + 物理辅助决策演示项目。

本项目的核心思想很简单：

> 用本地、可追踪的 Python 规则完成物理判断，再用 AI 或模板完成解释与展示。

## 1. 项目做什么
本项目用于接收一组托卡马克运行参数，输出一份结构化的运行评估结果，包含：

- 物理代理特征
- 风险评分
- 风险等级
- 运行模式
- 建议动作
- 面向工程展示的自然语言解释

它适合作为以下场景中的 MVP：

- Demo 演示
- 面试作品展示
- 架构思路说明
- 后续时序分析/预测模块的起点

## 2. 项目不做什么
为保证边界清晰与结果可信，本项目明确不做以下事情：

- 不接入真实托卡马克控制系统
- 不做实时闭环控制
- 不做高保真 MHD 数值求解
- 不让大模型直接生成物理裁决
- 不允许 AI 覆盖 `risk_level`、`overall_risk` 或规则建议

也就是说，它是“运行辅助判断原型”，不是“自动控制系统”。

## 3. 为什么要把物理判断与 AI 解释分层
这是本项目最重要的设计原则。

### 物理判断层负责
- 计算 Greenwald 占比、beta proxy、功率负荷等代理指标
- 根据阈值进行风险评分
- 输出结构化风险等级与规则建议

### AI / 解释层负责
- 把结构化结论翻译成更容易阅读的说明
- 生成工程化摘要
- 辅助展示、汇报与报告包装

### 这样设计的原因
- 可信：所有核心判断都可追踪到 Python 逻辑
- 稳定：外部模型失败时，不影响物理内核运行
- 可扩展：后续可替换模板解释为受约束的大模型解释
- 易讲述：能清楚向别人说明“为什么这样设计”

## 4. 核心架构分层
```text
输入参数 -> 物理约束层 -> 风险评分层 -> 规则建议层 -> 解释与展示层
```

### 4.1 输入层
接收一组托卡马克运行参数，例如：

- `Bt`
- `Ip`
- `ne`
- `Te`
- `P_aux`
- `R`
- `a`
- `q95`
- `Z_eff`
- `mhd_level`
- `rad_fraction`

### 4.2 物理约束层
位于 `core/physics.py`。

职责：
- 计算物理代理特征
- 生成基础物理标记
- 保留可追踪的中间结构化结果

### 4.3 风险评分层
位于 `core/scoring.py`。

职责：
- 计算分项风险
- 聚合综合风险
- 解析 `safe / warning / risky` 风险等级
- 生成约束性能与稳定性评分

### 4.4 规则建议层
位于 `core/rules.py`。

职责：
- 基于结构化评分输出运行模式
- 生成建议动作
- 生成面向工程的风险标签

### 4.5 解释与展示层
位于 `agent/explainer.py` 与 `app.py`。

职责：
- 将结构化报告转成自然语言说明
- 支持模板解释与 LLM 解释切换
- 展示原始结构化结果，避免“只有一段话没有证据”

## 5. 当前目录结构
```text
tokamak_stability_agent/
├─ app.py
├─ requirements.txt
├─ README.md
├─ data/
│  ├─ sample_cases.csv
│  └─ toy_shots.csv
├─ config/
│  ├─ thresholds.py
│  ├─ weights.py
│  └─ llm.py
├─ core/
│  ├─ physics.py
│  ├─ scoring.py
│  ├─ rules.py
│  ├─ schema.py
│  └─ pipeline.py
├─ agent/
│  ├─ prompts.py
│  └─ explainer.py
├─ ui/
│  └─ components.py
├─ tests/
│  ├─ test_physics.py
│  ├─ test_scoring.py
│  ├─ test_rules.py
│  └─ test_explainer.py
└─ outputs/
   └─ demo_reports/
```

## 6. 如何运行
### 6.1 安装依赖
```bash
pip install -r requirements.txt
```

### 6.2 启动界面
```bash
streamlit run app.py
```

启动后可在页面左侧：
- 选择示例工况
- 手动调整参数
- 切换模板解释 / DeepSeek 兼容解释模式

## 7. 示例工况说明
项目内置了 3 个典型演示案例，位于 `data/sample_cases.csv`。

### Case 1：安全运行 `case_safe_window`
典型特征：
- `f_G < 0.8`
- `q95 > 3.0`
- `mhd_level < 0.3`
- `rad_fraction < 0.3`

适合展示：
- 系统如何识别较宽松运行窗口
- 为什么会给出 `baseline` 或较温和建议

### Case 2：接近不稳定 `case_near_limit`
典型特征：
- `f_G ≈ 0.9`
- `beta_proxy` 偏高
- `q95 ≈ 2.7`
- `mhd_level ≈ 0.5`

适合展示：
- 系统如何进入 `warning` 区间
- 为什么建议放缓加热/密度爬升

### Case 3：高风险 `case_high_risk`
典型特征：
- `f_G > 1.0`
- `q95 < 2.5`
- `mhd_level > 0.6`
- `rad_fraction > 0.5`

适合展示：
- 系统如何进入保守模式或安全退出模式
- 规则建议如何优先于解释层表达

## 8. 解释层模式
### 模板模式
- 完全本地生成
- 不依赖外部模型
- 最稳定，适合离线演示

### LLM 模式
- 当前按 OpenAI 兼容接口预留
- 默认兼容 DeepSeek 这类服务
- 只允许读取结构化结果
- 调用失败会自动回退到模板解释

### 解释层硬约束
解释层不得：
- 修改 `risk_level`
- 修改 `overall_risk`
- 编造新公式
- 编造未在结构化结果中出现的物理结论

## 9. 示例输出
如果需要直接用于汇报或展示，可参考 `outputs/demo_reports/` 下的示例报告：

- `case_safe_window.md`
- `case_near_limit.md`
- `case_high_risk.md`

这些文件展示了最终可交付包装的大致形式。

## 10. 测试
在项目根目录运行：

```bash
pytest
```

当前测试覆盖重点包括：
- 物理特征计算
- 风险评分逻辑
- 规则建议输出
- 解释层模板与降级行为

## 11. 后续可扩展方向
- 增加批量 case 评估
- 增加报告导出按钮
- 加入时序趋势分析
- 接入更正式的 LLM 客户端封装
- 引入 toy dataset 对比模型

## 12. 总结
这个项目想展示的不是“AI 替代物理判断”，而是：

- 强约束场景下如何划清职责边界
- 如何让规则内核保持可信
- 如何让 AI 只在解释层发挥价值
- 如何用较小成本做出一个可讲述、可运行、可展示的工程化 MVP
