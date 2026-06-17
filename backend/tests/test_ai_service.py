"""AI服务测试"""

import pytest


def test_ai_service_initialized():
    """测试AI服务初始化"""
    from app.services.ai_service import ai_service
    assert ai_service is not None
    assert ai_service.model is not None


def test_fallback_generate():
    """测试降级生成 (不调用真实API)"""
    from app.services.ai_service import ai_service

    result = ai_service._fallback_generate(
        description="均线交叉策略",
        platform="python",
        style="trend",
    )

    assert "code" in result
    assert "explanation" in result
    assert result["platform"] == "python"
    assert len(result["code"]) > 100


def test_get_template():
    """测试模板获取"""
    from app.services.ai_service import ai_service

    py_template = ai_service._get_template("python", "momentum")
    assert "MomentumStrategy" in py_template
    assert "short_window" in py_template

    js_template = ai_service._get_template("javascript", "momentum")
    assert "MomentumStrategy" in js_template
    assert "class MomentumStrategy" in js_template