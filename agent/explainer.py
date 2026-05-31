"""解释层模块。

支持两种模式：
1. template：本地模板解释，不依赖外部模型
2. llm：调用 OpenAI 兼容风格接口的解释层模型（默认预留 DeepSeek）
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import asdict, is_dataclass
from typing import Any

from agent.prompts import CHAT_SYSTEM_PROMPT, REPORT_TEMPLATE, SYSTEM_PROMPT, TEMPLATE_DECLARATION
from config.llm import DEFAULT_LLM_CONFIG, LLMConfig
from core.schema import RiskReport


def to_serializable(value: Any) -> Any:
    """将 dataclass 等对象转换为可序列化结构。"""

    if is_dataclass(value):
        return {key: to_serializable(item) for key, item in asdict(value).items()}
    if isinstance(value, dict):
        return {str(key): to_serializable(item) for key, item in value.items()}
    if isinstance(value, list):
        return [to_serializable(item) for item in value]
    return value


def build_report_payload(report: RiskReport) -> dict[str, Any]:
    """提取允许传递给解释层的结构化内容。"""

    raw_metrics = report.raw_metrics or {}
    return {
        "risk_level": report.risk_level,
        "operation_mode": report.operation_mode,
        "confinement_score": report.confinement_score,
        "stability_score": report.stability_score,
        "recommended_actions": list(report.recommended_actions),
        "physics_flags": list(report.physics_flags),
        "raw_metrics": to_serializable(raw_metrics),
    }


def build_template_explanation(report: RiskReport) -> str:
    """使用本地模板生成稳定解释文本。"""

    scoring_result = report.raw_metrics.get("scoring_result", {}) if report.raw_metrics else {}
    overall_risk = scoring_result.get("overall_risk", scoring_result.get("risk_score", "未知"))

    action_text = "；".join(report.recommended_actions) if report.recommended_actions else "当前未生成额外动作建议。"
    flag_text = "、".join(report.physics_flags) if report.physics_flags else "无显著物理标记。"

    return (
        f"当前工况被评估为 {report.risk_level} 风险等级，运行模式为 {report.operation_mode}。"
        f"约束性能评分为 {report.confinement_score:.1f}，稳定性评分为 {report.stability_score:.1f}，"
        f"综合风险约为 {overall_risk}。"
        f"主要物理标记包括：{flag_text}。"
        f"建议动作：{action_text}。"
        f"{TEMPLATE_DECLARATION}"
    )


def build_llm_messages(report: RiskReport) -> list[dict[str, str]]:
    """构造 OpenAI 兼容风格消息体。"""

    payload = build_report_payload(report)
    user_prompt = (
        f"{REPORT_TEMPLATE}\n\n"
        f"以下是结构化报告，请只做解释，不要修改其中任何结论：\n"
        f"{json.dumps(payload, ensure_ascii=False, indent=2)}"
    )

    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]


def call_openai_compatible_llm(report: RiskReport, config: LLMConfig) -> str:
    """调用 OpenAI 兼容风格的 Chat Completions 接口。"""

    if not config.api_key:
        raise RuntimeError(f"未读取到 API Key，请检查环境变量 {config.api_key_env}。")

    request_body = {
        "model": config.model,
        "messages": build_llm_messages(report),
        "temperature": config.temperature,
        "max_tokens": config.max_tokens,
    }
    request_data = json.dumps(request_body).encode("utf-8")

    request = urllib.request.Request(
        url=config.endpoint_url,
        data=request_data,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {config.api_key}",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=config.timeout) as response:
            raw_response = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"LLM 接口返回错误状态 {exc.code}: {error_body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"LLM 接口请求失败: {exc.reason}") from exc

    payload = json.loads(raw_response)
    choices = payload.get("choices", [])
    if not choices:
        raise RuntimeError("LLM 响应中缺少 choices 字段。")

    message = choices[0].get("message", {})
    content = message.get("content", "")
    if not content:
        raise RuntimeError("LLM 响应内容为空。")

    return str(content).strip()


def explain_report_with_metadata(
    report: RiskReport,
    config: LLMConfig | None = None,
) -> tuple[str, dict[str, Any]]:
    """生成解释文本，并返回模式与降级元信息。"""

    active_config = config or DEFAULT_LLM_CONFIG
    metadata: dict[str, Any] = {
        "requested_mode": active_config.mode,
        "used_mode": "template",
        "provider": active_config.provider,
        "fallback_triggered": False,
        "fallback_reason": "",
    }

    if not active_config.enabled or active_config.mode == "template":
        return build_template_explanation(report), metadata

    try:
        explanation = call_openai_compatible_llm(report, active_config)
        metadata["used_mode"] = "llm"
        return explanation, metadata
    except Exception as exc:
        if active_config.fallback_to_template:
            metadata["fallback_triggered"] = True
            metadata["fallback_reason"] = str(exc)
            return build_template_explanation(report), metadata
        raise


def explain_report(report: RiskReport, config: LLMConfig | None = None) -> str:
    """根据结构化风险报告生成说明文本。"""

    explanation, _ = explain_report_with_metadata(report, config=config)
    return explanation


def _call_chat_messages(messages: list[dict[str, str]], config: LLMConfig) -> str:
    """发送任意对话消息到 OpenAI 兼容接口。"""

    if not config.api_key:
        raise RuntimeError(f"未读取到 API Key，请检查环境变量 {config.api_key_env}。")

    request_body = {
        "model": config.model,
        "messages": messages,
        "temperature": config.temperature,
        "max_tokens": config.max_tokens,
        "stream": False,
    }
    request_data = json.dumps(request_body).encode("utf-8")

    request = urllib.request.Request(
        url=config.endpoint_url,
        data=request_data,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {config.api_key}",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=config.timeout) as response:
            raw_response = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"LLM 接口返回错误状态 {exc.code}: {error_body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"LLM 接口请求失败: {exc.reason}") from exc

    payload = json.loads(raw_response)
    choices = payload.get("choices", [])
    if not choices:
        raise RuntimeError("LLM 响应中缺少 choices 字段。")

    message = choices[0].get("message", {})
    content = message.get("content", "")
    if not content:
        raise RuntimeError("LLM 响应内容为空。")
    return str(content).strip()


def build_chat_messages(
    user_message: str,
    state_payload: dict[str, Any],
    report_payload: dict[str, Any],
    history: list[dict[str, str]] | None = None,
) -> list[dict[str, str]]:
    """构造聊天消息，自动附带当前实验参数和规则结果。"""

    context_prompt = (
        "以下是当前实验上下文。你必须在此上下文基础上回答，并遵守规则层优先原则。\n\n"
        f"当前实验参数：\n{json.dumps(state_payload, ensure_ascii=False, indent=2)}\n\n"
        f"当前结构化评估结果：\n{json.dumps(report_payload, ensure_ascii=False, indent=2)}\n\n"
        f"用户问题：{user_message}"
    )

    messages: list[dict[str, str]] = [{"role": "system", "content": CHAT_SYSTEM_PROMPT}]
    for item in history or []:
        role = str(item.get("role", "user"))
        content = str(item.get("content", ""))
        if content:
            messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": context_prompt})
    return messages


def chat_with_current_experiment(
    user_message: str,
    state_payload: dict[str, Any],
    report_payload: dict[str, Any],
    config: LLMConfig | None = None,
    history: list[dict[str, str]] | None = None,
) -> str:
    """基于当前实验上下文发起聊天。"""

    active_config = config or DEFAULT_LLM_CONFIG
    messages = build_chat_messages(user_message, state_payload, report_payload, history=history)
    return _call_chat_messages(messages, active_config)
