"""Tokamak Stability Agent MVP Streamlit 演示入口。"""

from __future__ import annotations

import experiment_store as exp_store
from dataclasses import asdict
from pathlib import Path

from agent.explainer import chat_with_current_experiment, explain_report_with_metadata
from config.llm import DEFAULT_LLM_CONFIG, LLMConfig
from core.physics import compute_physics_snapshot
from core.rules import suggest_actions
from core.schema import PlasmaState, RiskReport
from core.scoring import score_state
from ui.components import (
    DISCLAIMER_TEXT,
    build_state_from_row,
    build_status_badge_html,
    load_sample_cases,
    report_to_display_dict,
    serializable_raw_metrics,
)

try:
    import streamlit as st
except ImportError:  # pragma: no cover
    st = None

BASE_DIR = Path(__file__).resolve().parent
SAMPLE_CASES_PATH = BASE_DIR / "data" / "sample_cases.csv"


def build_demo_state() -> PlasmaState:
    """构造默认示例输入。"""

    return exp_store.DEFAULT_EXPERIMENT_STATE


def build_report_with_explanation(state: PlasmaState, llm_config: LLMConfig) -> tuple[RiskReport, dict[str, object]]:
    """执行物理评估并根据解释层配置生成报告。"""

    physics = compute_physics_snapshot(state)
    scoring_result = score_state(state, physics)
    rule_result = suggest_actions(state, physics, scoring_result)

    report = RiskReport(
        confinement_score=float(scoring_result["confinement_score"]),
        stability_score=float(scoring_result["stability_score"]),
        risk_level=str(scoring_result["risk_level"]),
        operation_mode=str(rule_result["operation_mode"]),
        recommended_actions=list(rule_result["recommended_actions"]),
        physics_flags=list(rule_result["physics_flags"]),
        explanation="",
        raw_metrics={
            "input_state": state,
            "physics_snapshot": physics,
            "scoring_result": scoring_result,
            "rule_result": rule_result,
        },
    )

    explanation, metadata = explain_report_with_metadata(report, config=llm_config)
    report.explanation = explanation
    return report, metadata


def build_chat_context_payload(state: PlasmaState, report: RiskReport) -> tuple[dict[str, object], dict[str, object]]:
    """构造聊天所需的实验参数和规则结果上下文。"""

    state_payload = asdict(state)
    report_payload = {
        "risk_level": report.risk_level,
        "operation_mode": report.operation_mode,
        "confinement_score": report.confinement_score,
        "stability_score": report.stability_score,
        "recommended_actions": list(report.recommended_actions),
        "physics_flags": list(report.physics_flags),
        "raw_metrics": serializable_raw_metrics(report),
    }
    return state_payload, report_payload


def build_llm_config_from_ui(use_llm: bool, api_key: str) -> LLMConfig:
    """根据页面开关与输入密钥生成解释层配置。"""

    return LLMConfig(
        enabled=use_llm,
        mode="llm" if use_llm else "template",
        provider=DEFAULT_LLM_CONFIG.provider,
        model=DEFAULT_LLM_CONFIG.model,
        base_url=DEFAULT_LLM_CONFIG.base_url,
        api_key_env="DEEPSEEK_UI_API_KEY",
        timeout=DEFAULT_LLM_CONFIG.timeout,
        max_tokens=DEFAULT_LLM_CONFIG.max_tokens,
        temperature=DEFAULT_LLM_CONFIG.temperature,
        system_prompt_version=DEFAULT_LLM_CONFIG.system_prompt_version,
        endpoint_path=DEFAULT_LLM_CONFIG.endpoint_path,
        fallback_to_template=DEFAULT_LLM_CONFIG.fallback_to_template,
        default_api_key=api_key,
    )


def _sample_case_state_map() -> dict[str, PlasmaState]:
    sample_cases = load_sample_cases(SAMPLE_CASES_PATH)
    mapping: dict[str, PlasmaState] = {}
    for _, row in sample_cases.iterrows():
        state = build_state_from_row(row)
        mapping[state.shot_id] = state
    return mapping


def _state_from_dict(data: dict[str, object]) -> PlasmaState:
    return PlasmaState(
        Bt=float(data["Bt"]),
        Ip=float(data["Ip"]),
        ne=float(data["ne"]),
        Te=float(data["Te"]),
        P_aux=float(data["P_aux"]),
        R=float(data["R"]),
        a=float(data["a"]),
        q95=float(data["q95"]),
        Z_eff=float(data["Z_eff"]),
        mhd_level=float(data["mhd_level"]),
        rad_fraction=float(data["rad_fraction"]),
        shot_id=str(data.get("shot_id", "new_experiment")),
    )


def _history_display_map() -> dict[str, dict[str, object]]:
    records = exp_store.list_experiments()
    display_to_record: dict[str, dict[str, object]] = {}
    for record in records:
        exp_id = str(record.get("experiment_id", ""))
        if not exp_id:
            continue
        display_name = f"实验记录｜{record.get('name', exp_id)}"
        display_to_record[display_name] = {"id": exp_id, "record": record}
    return display_to_record


def render_sidebar() -> tuple[str | None, PlasmaState, LLMConfig, bool, bool, dict[str, object] | None, bool]:
    """渲染左侧输入栏。"""

    history_map = _history_display_map()
    experiment_options: list[str] = list(history_map.keys())

    if "creating_experiment" not in st.session_state:
        st.session_state.creating_experiment = False

    with st.sidebar:
        st.header("实验管理")
        if st.button("新增实验", use_container_width=True):
            st.session_state.creating_experiment = True
            st.session_state.last_report = None
            st.session_state.last_metadata = {}
            st.session_state.last_experiment_record = None
            st.session_state.chat_messages = []
            st.session_state.chat_error_message = ""
            st.rerun()

        st.divider()
        st.caption("历史实验")
        selected_experiment = None
        selected_record: dict[str, object] | None = None

        pending_selected_experiment = st.session_state.pop("pending_selected_experiment", None)
        if pending_selected_experiment and pending_selected_experiment in experiment_options:
            st.session_state.selected_experiment = pending_selected_experiment

        if experiment_options:
            default_index = 0
            current_selected = st.session_state.get("selected_experiment")
            if current_selected in experiment_options:
                default_index = experiment_options.index(current_selected)
            selected_experiment = st.selectbox(
                "选择实验记录",
                options=experiment_options,
                index=default_index,
                key="selected_experiment",
            )
            selected_meta = history_map.get(selected_experiment, {})
            selected_record = dict(selected_meta.get("record", {})) if selected_meta else None
        else:
            st.caption("当前还没有历史实验记录。")

        if st.session_state.creating_experiment:
            st.subheader("新增实验表单")
            experiment_name = st.text_input("实验名称", value="未命名实验", key="new_experiment_name")
            experiment_desc = st.text_area("实验目的", value="", key="new_experiment_desc")
            default_state = build_demo_state()
            show_delete = False
        elif selected_record and "state" in selected_record:
            default_state = _state_from_dict(selected_record["state"])
            experiment_name = str(selected_record.get("name", default_state.shot_id))
            experiment_desc = str(selected_record.get("description", ""))
            show_delete = True
        else:
            default_state = build_demo_state()
            experiment_name = "未命名实验"
            experiment_desc = ""
            show_delete = False

        if show_delete and selected_record:
            if st.button("删除当前历史记录", type="secondary", use_container_width=True):
                exp_store.delete_experiment(str(selected_record.get("experiment_id", "")))
                st.session_state.last_report = None
                st.session_state.last_metadata = {}
                st.session_state.last_experiment_record = None
                st.session_state.chat_messages = []
                st.session_state.chat_error_message = ""
                st.rerun()

        use_llm = st.toggle("启用 DeepSeek 解释", value=True)
        deepseek_api_key = st.text_input(
            "DeepSeek API Key",
            value="sk-a47e5e21722e4cfdb188fb9af5f6e70f",
            type="password",
            help="默认已填入当前项目使用的 DeepSeek Key，可直接运行。",
        )
        if use_llm:
            st.caption(
                f"当前按 OpenAI 兼容接口调用 {DEFAULT_LLM_CONFIG.provider} / {DEFAULT_LLM_CONFIG.model}。"
            )
            st.caption("发送解释和聊天消息时会自动使用这里填写的 Key。")
        else:
            st.caption("当前使用本地模板解释，不依赖外部模型。")

        Bt = st.number_input("Bt 环向磁场强度 (T)", min_value=0.0, value=default_state.Bt, step=0.1)
        Ip = st.number_input("Ip 等离子体电流 (MA)", min_value=0.0, value=default_state.Ip, step=0.1)
        ne = st.number_input("ne 线平均电子密度 (1e19 m^-3)", min_value=0.0, value=default_state.ne, step=0.05)
        Te = st.number_input("Te 电子温度 (keV)", min_value=0.0, value=default_state.Te, step=0.1)
        P_aux = st.number_input("P_aux 辅助加热功率 (MW)", min_value=0.0, value=default_state.P_aux, step=0.1)
        R = st.number_input("R 大半径 (m)", min_value=0.0, value=default_state.R, step=0.1)
        a = st.number_input("a 小半径 (m)", min_value=0.0, value=default_state.a, step=0.1)
        q95 = st.number_input("q95 边界安全因子代理", min_value=0.0, value=default_state.q95, step=0.1)
        Z_eff = st.number_input("Z_eff 有效电荷/杂质代理", min_value=0.0, value=default_state.Z_eff, step=0.1)
        mhd_level = st.slider("mhd_level MHD 活动代理 (0~1)", min_value=0.0, max_value=1.0, value=default_state.mhd_level, step=0.05)
        rad_fraction = st.slider(
            "rad_fraction 辐射损失比例代理 (0~1)",
            min_value=0.0,
            max_value=1.0,
            value=default_state.rad_fraction,
            step=0.05,
        )
        shot_id = st.text_input("shot_id 放电编号", value=default_state.shot_id)

        st.divider()
        if st.session_state.creating_experiment:
            save_clicked = st.button("保存实验", use_container_width=True)
            run_clicked = False
        else:
            run_clicked = st.button("模拟运行", use_container_width=True)
            save_clicked = False

    state = PlasmaState(
        Bt=Bt,
        Ip=Ip,
        ne=ne,
        Te=Te,
        P_aux=P_aux,
        R=R,
        a=a,
        q95=q95,
        Z_eff=Z_eff,
        mhd_level=mhd_level,
        rad_fraction=rad_fraction,
        shot_id=shot_id,
    )

    pending_record = None
    if st.session_state.creating_experiment:
        pending_record = {
            "name": experiment_name,
            "description": experiment_desc,
        }

    active_payload = pending_record if pending_record is not None else selected_record
    return selected_experiment, state, build_llm_config_from_ui(use_llm, deepseek_api_key), use_llm, run_clicked, active_payload, save_clicked


def render_summary_cards(report: RiskReport) -> None:
    """渲染核心结果卡片。"""

    scoring_result = report.raw_metrics.get("scoring_result", {})
    overall_risk = float(scoring_result.get("overall_risk", 0.0))

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("风险等级", report.risk_level)
    with col2:
        st.metric("综合风险", f"{overall_risk:.1f}")
    with col3:
        st.metric("约束性能评分", f"{report.confinement_score:.1f}")
    with col4:
        st.metric("稳定性评分", f"{report.stability_score:.1f}")


def render_explainer_status(metadata: dict[str, object], use_llm: bool) -> None:
    """展示解释层模式与降级状态。"""

    used_mode = str(metadata.get("used_mode", "template"))
    fallback_triggered = bool(metadata.get("fallback_triggered", False))
    fallback_reason = str(metadata.get("fallback_reason", ""))

    if not use_llm:
        st.info("当前使用模板解释模式，未调用外部大模型。")
        return

    if used_mode == "llm" and not fallback_triggered:
        st.success("当前已启用 DeepSeek 解释模式，说明文本来自兼容 OpenAI Chat Completions 协议的外部模型接口。")
        return

    st.warning("DeepSeek 解释调用失败，系统已自动降级为模板解释模式。")
    if fallback_reason:
        st.caption(f"降级原因：{fallback_reason}")


def render_core_metrics(report: RiskReport) -> None:
    """渲染核心物理指标。"""

    scoring_result = report.raw_metrics.get("scoring_result", {})
    metric_col1, metric_col2, metric_col3 = st.columns(3)
    with metric_col1:
        st.metric("Greenwald 占比", f"{float(scoring_result.get('greenwald_fraction', 0.0)):.3f}")
    with metric_col2:
        st.metric("Beta Proxy", f"{float(scoring_result.get('beta_proxy', 0.0)):.3f}")
    with metric_col3:
        st.metric("功率负荷", f"{float(scoring_result.get('power_loading', 0.0)):.3f}")


def _save_new_experiment(draft: dict[str, object], state: PlasmaState) -> dict[str, object]:
    return exp_store.create_experiment(
        name=str(draft.get("name", "未命名实验")),
        description=str(draft.get("description", "")),
        state=state,
        source="manual",
    )


def _save_or_update_experiment(record: dict[str, object] | None, state: PlasmaState, report: RiskReport) -> dict[str, object]:
    report_summary = {
        "risk_level": report.risk_level,
        "operation_mode": report.operation_mode,
        "confinement_score": report.confinement_score,
        "stability_score": report.stability_score,
        "recommended_actions": list(report.recommended_actions),
    }
    if record and record.get("experiment_id"):
        return exp_store.update_experiment_result(record, state, report_summary)

    created = exp_store.create_experiment(
        name=state.shot_id or "未命名实验",
        description="由模拟运行创建",
        state=state,
        source="manual",
    )
    return exp_store.update_experiment_result(created, state, report_summary)


def main() -> None:
    """启动 Streamlit 演示界面。"""

    if st is None:
        raise RuntimeError("请先安装 requirements.txt 中的依赖，再运行 Streamlit 界面。")

    exp_store.ensure_experiments_dir()
    st.set_page_config(page_title="Tokamak Stability Agent MVP", layout="wide")
    st.title("Tokamak Stability Agent MVP")
    st.caption("阶段 4：新增实验、模拟运行、历史记录与解释包装")
    st.info(DISCLAIMER_TEXT)

    selected_experiment, state, llm_config, use_llm, run_clicked, active_record, save_clicked = render_sidebar()

    if "last_report" not in st.session_state:
        st.session_state.last_report = None
    if "last_metadata" not in st.session_state:
        st.session_state.last_metadata = {}
    if "last_experiment_record" not in st.session_state:
        st.session_state.last_experiment_record = None
    if "save_success_message" not in st.session_state:
        st.session_state.save_success_message = ""
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []
    if "chat_error_message" not in st.session_state:
        st.session_state.chat_error_message = ""

    if save_clicked and active_record and not active_record.get("experiment_id"):
        saved_record = _save_new_experiment(active_record, state)
        st.session_state.creating_experiment = False
        st.session_state.last_report = None
        st.session_state.last_metadata = {}
        st.session_state.last_experiment_record = saved_record
        st.session_state.chat_messages = []
        st.session_state.chat_error_message = ""
        st.session_state.pending_selected_experiment = (
            f"实验记录｜{saved_record.get('name', saved_record.get('experiment_id', ''))}"
        )
        st.session_state.save_success_message = f"实验“{saved_record.get('name', '未命名实验')}”已保存。"
        st.rerun()

    if run_clicked:
        report, metadata = build_report_with_explanation(state, llm_config)
        st.session_state.last_report = report
        st.session_state.last_metadata = metadata
        st.session_state.last_experiment_record = _save_or_update_experiment(active_record, state, report)
        st.session_state.chat_messages = []
        st.session_state.chat_error_message = ""
        st.rerun()

    if st.session_state.save_success_message:
        st.success(st.session_state.save_success_message)
        st.session_state.save_success_message = ""

    if st.session_state.last_report is None:
        if st.session_state.get("creating_experiment", False):
            st.info("请先填写实验名称、实验目的和参数，然后点击‘保存实验’。")
        else:
            st.info("请先在左侧新增实验或选择历史实验，然后点击‘模拟运行’。")
        history_list = exp_store.list_experiments()
        if history_list:
            st.subheader("历史实验记录")
            st.json(history_list)
        return

    report = st.session_state.last_report
    metadata = st.session_state.last_metadata

    render_explainer_status(metadata, use_llm)

    state_payload, report_payload = build_chat_context_payload(state, report)

    st.subheader("实验对话助手")
    st.caption("发送消息时，系统会自动附带左侧当前实验参数、风险评分和规则建议给 DeepSeek。")

    chat_container = st.container(border=True)
    with chat_container:
        if not st.session_state.chat_messages:
            st.info("请输入问题，例如：当前最主要的风险是什么？为什么建议切换到该运行模式？")
        else:
            for message in st.session_state.chat_messages:
                with st.chat_message(message["role"]):
                    st.write(message["content"])

        if st.session_state.chat_error_message:
            st.warning(st.session_state.chat_error_message)

        user_chat_message = st.chat_input("向 DeepSeek 询问当前实验建议")
        if user_chat_message:
            st.session_state.chat_messages.append({"role": "user", "content": user_chat_message})
            try:
                assistant_reply = chat_with_current_experiment(
                    user_message=user_chat_message,
                    state_payload=state_payload,
                    report_payload=report_payload,
                    config=llm_config,
                    history=st.session_state.chat_messages[:-1],
                )
                st.session_state.chat_messages.append({"role": "assistant", "content": assistant_reply})
                st.session_state.chat_error_message = ""
            except Exception as exc:
                st.session_state.chat_error_message = f"DeepSeek 对话调用失败：{exc}"
            st.rerun()

    render_summary_cards(report)

    left, middle, right = st.columns([1.1, 1.1, 1.0])
    with left:
        st.subheader("输入工况")
        st.json(asdict(state))

        st.subheader("核心物理特征")
        render_core_metrics(report)

    with middle:
        st.subheader("评估结果")
        st.markdown(build_status_badge_html(report.risk_level), unsafe_allow_html=True)
        st.json(report_to_display_dict(report))

        st.subheader("规则解释输出")
        st.write(report.explanation)

    with right:
        st.subheader("建议动作")
        for action in report.recommended_actions:
            st.markdown(f"- {action}")

        st.subheader("运行模式")
        st.write(report.operation_mode)

        st.subheader("风险提示标签")
        for flag in report.physics_flags:
            st.markdown(f"- `{flag}`")

    st.markdown("### 原始物理结果明细")
    st.json(serializable_raw_metrics(report))

    st.markdown("### 当前实验记录")
    st.json(st.session_state.last_experiment_record)

    st.markdown("### 说明")
    st.write(
        "本页面展示的物理特征、风险评分与规则建议均由本地 Python 内核显式计算。"
        "AI 解释层仅对结构化结果进行说明，不参与物理裁决。"
    )


if __name__ == "__main__":
    main()
