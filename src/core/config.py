import os
from pathlib import Path
from typing import Optional

import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings


class ServerConfig(BaseModel):
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = True


class LLMConfig(BaseModel):
    provider: str = "openai"
    api_key: str = ""
    base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-4o-mini"
    max_tokens: int = 2048
    temperature: float = 0.7
    system_prompt: str = "你是一个可爱的AI虚拟主播。"


class ASRConfig(BaseModel):
    provider: str = "openai"
    model: str = "whisper-1"
    language: str = "zh"


class TTSConfig(BaseModel):
    provider: str = "openai"
    model: str = "tts-1"
    voice: str = "alloy"
    speed: float = 1.0


class PlatformConfig(BaseModel):
    name: str
    enabled: bool = True
    room_id: str = ""


class LiveConfig(BaseModel):
    platforms: list[PlatformConfig] = []


class CharacterConfig(BaseModel):
    name: str = "蓝莓"
    personality: str = "活泼开朗、可爱、喜欢互动"
    greeting: str = "大家好，我是蓝莓！"


class AppConfig(BaseModel):
    server: ServerConfig = ServerConfig()
    llm: LLMConfig = LLMConfig()
    asr: ASRConfig = ASRConfig()
    tts: TTSConfig = TTSConfig()
    live: LiveConfig = LiveConfig()
    character: CharacterConfig = CharacterConfig()


def _expand_env_vars(value):
    if isinstance(value, str):
        import re
        pattern = r'\$\{([^}]+)\}'
        def replace_env(match):
            expr = match.group(1)
            if ':-' in expr:
                var_name, default = expr.split(':-', 1)
                return os.environ.get(var_name, default)
            return os.environ.get(expr, match.group(0))
        return re.sub(pattern, replace_env, value)
    elif isinstance(value, dict):
        return {k: _expand_env_vars(v) for k, v in value.items()}
    elif isinstance(value, list):
        return [_expand_env_vars(item) for item in value]
    return value


def load_config(config_path: Optional[str] = None) -> AppConfig:
    if config_path is None:
        config_path = os.environ.get("CONFIG_PATH", "config.yaml")
    
    path = Path(config_path)
    if not path.exists():
        return AppConfig()
    
    with open(path, "r", encoding="utf-8") as f:
        raw_data = yaml.safe_load(f) or {}
    
    expanded_data = _expand_env_vars(raw_data)
    return AppConfig(**expanded_data)


config = load_config()
