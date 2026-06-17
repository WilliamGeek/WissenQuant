"""数据质量监控 API 路由

提供数据源健康检查、数据质量报告接口。
"""

import logging
from fastapi import APIRouter

from app.services.data_quality import (
    data_quality_monitor,
    check_eastmoney_api,
    check_tencent_api,
    check_ths_api,
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health")
async def get_data_source_health_api():
    """获取所有数据源健康状态"""
    try:
        # 执行健康检查
        data_quality_monitor.check_source_health("eastmoney", check_eastmoney_api)
        data_quality_monitor.check_source_health("tencent", check_tencent_api)
        data_quality_monitor.check_source_health("ths", check_ths_api)

        # 获取结果
        health_data = data_quality_monitor.get_all_health()
        result = {}
        for name, health in health_data.items():
            result[name] = {
                "status": health.status,
                "last_check": health.last_check,
                "response_time_ms": health.response_time_ms,
                "error_message": health.error_message,
                "success_rate": health.success_rate,
                "check_count": health.check_count,
            }

        return {"code": 0, "msg": "success", "data": result}
    except Exception as e:
        logger.error(f"健康检查接口异常: {e}")
        return {"code": 0, "msg": "检查失败", "data": {}}


@router.get("/quality/{source}")
async def get_data_quality_report_api(source: str):
    """获取指定数据源的质量报告

    Args:
        source: 数据源名称 (eastmoney/tencent/ths)
    """
    try:
        # 执行健康检查
        if source == "eastmoney":
            data_quality_monitor.check_source_health(source, check_eastmoney_api)
        elif source == "tencent":
            data_quality_monitor.check_source_health(source, check_tencent_api)
        elif source == "ths":
            data_quality_monitor.check_source_health(source, check_ths_api)
        else:
            return {"code": 1, "msg": f"未知数据源: {source}"}

        # 生成报告
        report = data_quality_monitor.generate_quality_report(source, {})
        return {
            "code": 0,
            "msg": "success",
            "data": {
                "timestamp": report.timestamp,
                "source": report.source,
                "completeness": report.completeness,
                "accuracy": report.accuracy,
                "freshness": report.freshness,
                "issues": report.issues,
                "warnings": report.warnings,
            },
        }
    except Exception as e:
        logger.error(f"质量报告接口异常: {e}")
        return {"code": 0, "msg": "报告生成失败", "data": {}}
