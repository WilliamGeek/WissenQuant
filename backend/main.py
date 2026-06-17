"""WissenQuant - 量化交易助手 后端入口"""

import sys
import os
from pathlib import Path

# 确保项目根目录在 sys.path 中
ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# 加载环境变量
load_dotenv(ROOT_DIR / ".env")

from app.core.config import settings
from app.core.logging import setup_logging
from app.api.router import api_router
from app.middleware.performance import PerformanceMiddleware

setup_logging()

app = FastAPI(
    title="WissenQuant API",
    description="量化交易助手 - 策略生成、回测、模型训练一体化平台",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:5174", "http://127.0.0.1:5174"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 性能监控中间件
app.add_middleware(PerformanceMiddleware)

# 注册路由
app.include_router(api_router, prefix="/api")


@app.get("/")
async def root():
    return {"service": "WissenQuant", "version": "1.0.0", "status": "running"}


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/api/system/status")
async def system_status():
    """获取系统状态（性能 + 缓存统计）"""
    from app.middleware.performance import get_performance_stats
    from app.utils.cache import get_cache_stats
    return {
        "code": 0,
        "data": {
            "performance": get_performance_stats(),
            "cache": get_cache_stats(),
        },
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=settings.HOST, port=settings.PORT, reload=settings.DEBUG)
