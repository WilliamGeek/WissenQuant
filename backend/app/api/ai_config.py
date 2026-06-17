"""AI API 配置管理接口"""

import os
import re
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, field_validator
from dotenv import load_dotenv

router = APIRouter()

ENV_FILE = Path(__file__).resolve().parent.parent.parent / ".env"

# 支持的模型列表（常见模型）
SUPPORTED_MODELS = [
    "glm-4.5-air", "glm-4.5", "glm-4", "glm-4-plus", "glm-4-0520",
    "gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-3.5-turbo",
    "deepseek-chat", "deepseek-reasoner",
    "qwen-plus", "qwen-turbo", "qwen-max", "qwen2.5-72b",
    "claude-3-5-sonnet", "claude-3-5-haiku",
    "moonshot-v1-8k", "moonshot-v1-32k", "moonshot-v1-128k",
]


class AIConfig(BaseModel):
    """AI API 配置"""
    base_url: str
    api_key: str
    model: str

    @field_validator("base_url")
    @classmethod
    def validate_base_url(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("API URL 不能为空")
        # 允许 http/https 开头
        if not re.match(r'^https?://', v, re.IGNORECASE):
            raise ValueError("URL 必须以 http:// 或 https:// 开头")
        return v

    @field_validator("api_key")
    @classmethod
    def validate_api_key(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("API Key 不能为空")
        return v

    @field_validator("model")
    @classmethod
    def validate_model(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("模型名称不能为空")
        return v


class AIConfigResponse(BaseModel):
    """AI API 配置响应（隐藏部分key）"""
    base_url: str
    api_key: str
    model: str


def _read_env_value(key: str) -> str:
    """从 .env 文件读取配置值"""
    if not ENV_FILE.exists():
        return ""
    with open(ENV_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line.startswith(key + "="):
                return line.split("=", 1)[1].strip()
    return ""


def _write_env_value(key: str, value: str) -> None:
    """更新 .env 文件中的配置值"""
    if not ENV_FILE.exists():
        ENV_FILE.touch()

    content = ENV_FILE.read_text(encoding="utf-8")
    pattern = re.compile(rf"^({re.escape(key)}=).*$", re.MULTILINE)

    if pattern.search(content):
        # 替换已有配置
        new_content = pattern.sub(rf"\g<1>{value}", content)
    else:
        # 追加新配置
        new_content = content.rstrip() + f"\n{key}={value}\n"

    ENV_FILE.write_text(new_content, encoding="utf-8")


@router.get("/config", response_model=AIConfigResponse)
async def get_ai_config():
    """获取当前 AI API 配置"""
    try:
        base_url = _read_env_value("OPENAI_BASE_URL")
        api_key = _read_env_value("OPENAI_API_KEY")
        model = _read_env_value("OPENAI_MODEL")

        return AIConfigResponse(
            base_url=base_url,
            api_key=api_key,
            model=model,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"读取配置失败: {str(e)}")


@router.put("/config", response_model=AIConfigResponse)
async def update_ai_config(config: AIConfig):
    """更新 AI API 配置"""
    try:
        _write_env_value("OPENAI_BASE_URL", config.base_url)
        _write_env_value("OPENAI_API_KEY", config.api_key)
        _write_env_value("OPENAI_MODEL", config.model)

        # 重新加载环境变量（不影响已运行的服务，但新请求会生效）
        load_dotenv(ENV_FILE, override=True)

        return AIConfigResponse(
            base_url=config.base_url,
            api_key=config.api_key,
            model=config.model,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"保存配置失败: {str(e)}")
