"""大模型解释层配置。

本文件只负责解释层模型接入，不参与任何物理裁决。
兼容思路：优先采用 OpenAI Chat Completions 风格接口，默认预留 DeepSeek。
"""

from __future__ import annotations

import os
from dataclasses import dataclass

LLM_ENABLED = True
LLM_MODE = "llm"  # 可选: template / llm
LLM_PROVIDER = "deepseek"
LLM_MODEL = "deepseek-chat"
LLM_BASE_URL = "https://api.deepseek.com/v1"
LLM_API_KEY_ENV = "DEEPSEEK_API_KEY"
LLM_TIMEOUT = 30
LLM_MAX_TOKENS = 800
LLM_TEMPERATURE = 0.2
LLM_SYSTEM_PROMPT_VERSION = "v1"
LLM_ENDPOINT_PATH = "/chat/completions"
LLM_FALLBACK_TO_TEMPLATE = True


@dataclass(slots=True)
class LLMConfig:
    """解释层模型配置对象。"""

    enabled: bool = LLM_ENABLED
    mode: str = LLM_MODE
    provider: str = LLM_PROVIDER
    model: str = LLM_MODEL
    base_url: str = LLM_BASE_URL
    api_key_env: str = LLM_API_KEY_ENV
    timeout: int = LLM_TIMEOUT
    max_tokens: int = LLM_MAX_TOKENS
    temperature: float = LLM_TEMPERATURE
    system_prompt_version: str = LLM_SYSTEM_PROMPT_VERSION
    endpoint_path: str = LLM_ENDPOINT_PATH
    fallback_to_template: bool = LLM_FALLBACK_TO_TEMPLATE
    default_api_key: str = ""

    @property
    def api_key(self) -> str:
        """优先读取环境变量，否则回退到默认 API Key。"""

        return os.getenv(self.api_key_env, self.default_api_key)

    @property
    def endpoint_url(self) -> str:
        """拼接 OpenAI 兼容风格接口地址。"""

        return f"{self.base_url.rstrip('/')}{self.endpoint_path}"


DEFAULT_LLM_CONFIG = LLMConfig()
