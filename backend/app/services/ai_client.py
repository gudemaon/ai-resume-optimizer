import json
import os
from typing import Any, Dict, Optional

import httpx

from app.services.settings_store import load_settings


class AIClient:
    """OpenAI-compatible chat client with a quiet fallback when no key is configured."""

    def __init__(self) -> None:
        self.reload()

    def reload(self) -> None:
        settings = load_settings()
        self.api_key = (
            settings.get("api_key")
            or os.getenv("OPENAI_API_KEY")
            or os.getenv("DEEPSEEK_API_KEY")
            or os.getenv("QWEN_API_KEY")
            or os.getenv("KIMI_API_KEY")
        )
        self.base_url = settings.get("base_url") or os.getenv("AI_BASE_URL") or self._default_base_url()
        self.model = settings.get("model") or os.getenv("AI_MODEL") or self._default_model()
        self.enabled = bool(self.api_key)

    def _default_base_url(self) -> str:
        if os.getenv("DEEPSEEK_API_KEY"):
            return "https://api.deepseek.com/v1"
        if os.getenv("QWEN_API_KEY"):
            return "https://dashscope.aliyuncs.com/compatible-mode/v1"
        if os.getenv("KIMI_API_KEY"):
            return "https://api.moonshot.cn/v1"
        return "https://api.openai.com/v1"

    def _default_model(self) -> str:
        if os.getenv("DEEPSEEK_API_KEY"):
            return "deepseek-chat"
        if os.getenv("QWEN_API_KEY"):
            return "qwen-plus"
        if os.getenv("KIMI_API_KEY"):
            return "moonshot-v1-8k"
        return "gpt-4o-mini"

    def chat_json(self, system: str, user: str, schema_hint: Dict[str, Any]) -> Optional[str]:
        if not self.enabled:
            return None

        payload = {
            "model": self.model,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": system},
                {
                    "role": "user",
                    "content": user
                    + "\n\n请只返回 JSON，不要 Markdown。JSON 字段参考：\n"
                    + json.dumps(schema_hint, ensure_ascii=False),
                },
            ],
        }

        try:
            with httpx.Client(timeout=45) as client:
                resp = client.post(
                    f"{self.base_url.rstrip('/')}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
                resp.raise_for_status()
                data = resp.json()
                return data["choices"][0]["message"]["content"]
        except Exception:
            return None
