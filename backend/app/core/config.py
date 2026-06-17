"""WissenQuant 全局配置"""

import os
from pathlib import Path
from typing import Optional

# 加载 .env 文件
from dotenv import load_dotenv

env_path = Path(__file__).parent.parent.parent / ".env"
load_dotenv(dotenv_path=env_path, override=True)


class Settings:
    """应用配置，从环境变量读取"""

    # === 服务配置 ===
    HOST: str = os.getenv("HOST", "127.0.0.1")
    PORT: int = int(os.getenv("PORT", "8000"))
    DEBUG: bool = os.getenv("DEBUG", "true").lower() == "true"

    # === AI 大模型配置 (OpenAI 兼容接口) ===
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "sk-placeholder")
    OPENAI_BASE_URL: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o")

    # === 本地资源路径 ===
    QLIB_ROOT: str = os.getenv("QLIB_ROOT", "D:/VS Code Creation/qlib")
    QLIB_DATA_DIR: str = os.getenv("QLIB_DATA_DIR", "D:/VS Code Creation/qlib/qlib/work/data/qlib_bin")
    QLIB_WORK_DIR: str = os.getenv("QLIB_WORK_DIR", "D:/VS Code Creation/qlib/qlib/work")
    PYTHON_ENV: str = os.getenv("PYTHON_ENV", "f:/uv/envs/qlib")

    # === WSL2 qlib 服务配置 ===
    QLIB_SERVICE_URL: str = os.getenv("QLIB_SERVICE_URL", "http://localhost:8100")
    QLIB_TIMEOUT: int = int(os.getenv("QLIB_TIMEOUT", "30"))

    # === WSL2 Kronos 预测服务配置 ===
    KRONOS_SERVICE_URL: str = os.getenv("KRONOS_SERVICE_URL", "http://localhost:8101")
    KRONOS_TIMEOUT: int = int(os.getenv("KRONOS_TIMEOUT", "120"))

    # === 项目数据路径 ===
    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent  # F:\WissenQuant\backend
    PROJECT_DIR: Path = BASE_DIR.parent  # F:\WissenQuant
    DATA_DIR: Path = PROJECT_DIR / os.getenv("DATA_DIR", "data")
    STRATEGY_DIR: Path = PROJECT_DIR / os.getenv("STRATEGY_DIR", "data/strategies")
    CACHE_DIR: Path = PROJECT_DIR / os.getenv("CACHE_DIR", "data/cache")
    MODEL_DIR: Path = PROJECT_DIR / os.getenv("MODEL_DIR", "data/models")
    CONFIG_DIR: Path = PROJECT_DIR / "config"


settings = Settings()