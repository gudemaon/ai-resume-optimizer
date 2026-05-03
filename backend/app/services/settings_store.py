import json
from pathlib import Path
from typing import Any, Dict


SETTINGS_PATH = Path(__file__).resolve().parents[2] / "data" / "settings.json"

DEFAULT_SETTINGS: Dict[str, Any] = {
    "model": "gpt-4o-mini",
    "base_url": "https://api.openai.com/v1",
    "api_key": "",
    "theme": "system",
}


def load_settings() -> Dict[str, Any]:
    if not SETTINGS_PATH.exists():
        return DEFAULT_SETTINGS.copy()
    try:
        data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
    except Exception:
        return DEFAULT_SETTINGS.copy()
    settings = DEFAULT_SETTINGS.copy()
    settings.update({k: v for k, v in data.items() if k in DEFAULT_SETTINGS})
    return settings


def save_settings(settings: Dict[str, Any]) -> Dict[str, Any]:
    SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    current = load_settings()
    current.update({k: v for k, v in settings.items() if k in DEFAULT_SETTINGS})
    SETTINGS_PATH.write_text(json.dumps(current, ensure_ascii=False, indent=2), encoding="utf-8")
    return current


def public_settings() -> Dict[str, Any]:
    settings = load_settings()
    api_key = settings.get("api_key", "")
    return {
        "model": settings.get("model", ""),
        "base_url": settings.get("base_url", ""),
        "theme": settings.get("theme", "system"),
        "has_api_key": bool(api_key),
        "api_key_masked": mask_key(api_key),
    }


def mask_key(value: str) -> str:
    if not value:
        return ""
    if len(value) <= 8:
        return "*" * len(value)
    return value[:4] + "*" * (len(value) - 8) + value[-4:]
