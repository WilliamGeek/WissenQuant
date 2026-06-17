"""性能监控中间件

记录每个API请求的响应时间、状态码等信息，
提供系统性能监控和慢请求告警。
"""

import time
import logging
import asyncio
from collections import deque
from typing import Dict, Any, Deque
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)

# 慢请求阈值（毫秒）
SLOW_REQUEST_THRESHOLD_MS = 2000

# 最近请求记录（内存中，保留最近500条）
_request_history: Deque[Dict[str, Any]] = deque(maxlen=500)


class PerformanceMiddleware(BaseHTTPMiddleware):
    """API性能监控中间件"""

    async def dispatch(self, request: Request, call_next):
        start_time = time.time()

        # 记录请求信息
        method = request.method
        path = request.url.path

        response = await call_next(request)

        # 计算响应时间
        duration_ms = (time.time() - start_time) * 1000
        status_code = response.status_code

        # 记录到历史
        record = {
            "method": method,
            "path": path,
            "status_code": status_code,
            "duration_ms": round(duration_ms, 2),
            "timestamp": time.time(),
        }
        _request_history.append(record)

        # 慢请求告警
        if duration_ms > SLOW_REQUEST_THRESHOLD_MS:
            logger.warning(
                f"慢请求: {method} {path} - {duration_ms:.0f}ms (状态码: {status_code})"
            )

        # 添加响应头
        response.headers["X-Response-Time"] = f"{duration_ms:.2f}ms"

        return response


def get_performance_stats() -> Dict[str, Any]:
    """获取性能统计信息"""
    if not _request_history:
        return {
            "total_requests": 0,
            "avg_response_ms": 0,
            "slow_requests": 0,
            "status_codes": {},
            "recent_requests": [],
            "endpoints": {},
        }

    records = list(_request_history)
    total = len(records)
    avg_ms = sum(r["duration_ms"] for r in records) / total
    slow_count = sum(1 for r in records if r["duration_ms"] > SLOW_REQUEST_THRESHOLD_MS)

    # 状态码分布
    status_codes: Dict[str, int] = {}
    for r in records:
        code = str(r["status_code"])
        status_codes[code] = status_codes.get(code, 0) + 1

    # 端点统计
    endpoints: Dict[str, Dict[str, Any]] = {}
    for r in records:
        key = f"{r['method']} {r['path']}"
        if key not in endpoints:
            endpoints[key] = {
                "count": 0,
                "total_ms": 0,
                "avg_ms": 0,
                "max_ms": 0,
            }
        endpoints[key]["count"] += 1
        endpoints[key]["total_ms"] += r["duration_ms"]
        endpoints[key]["max_ms"] = max(endpoints[key]["max_ms"], r["duration_ms"])

    for ep in endpoints.values():
        ep["avg_ms"] = round(ep["total_ms"] / ep["count"], 2)

    # 最近10条请求
    recent = []
    for r in records[-10:]:
        recent.append({
            "method": r["method"],
            "path": r["path"],
            "status": r["status_code"],
            "duration_ms": r["duration_ms"],
            "time_ago": f"{time.time() - r['timestamp']:.0f}s",
        })

    return {
        "total_requests": total,
        "avg_response_ms": round(avg_ms, 2),
        "slow_requests": slow_count,
        "slow_threshold_ms": SLOW_REQUEST_THRESHOLD_MS,
        "status_codes": status_codes,
        "recent_requests": recent,
        "endpoints": dict(sorted(endpoints.items(), key=lambda x: x[1]["count"], reverse=True)),
    }
