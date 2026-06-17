"""回测服务测试"""

import pytest


def test_backtest_service_execute(sample_backtest_config):
    """测试回测服务执行"""
    from app.services.backtest_service import backtest_service

    result = backtest_service.execute(sample_backtest_config)

    assert "equity_curve" in result
    assert "metrics" in result
    assert "trades" in result
    assert "drawdown_curve" in result
    assert len(result["equity_curve"]) > 0
    assert result["metrics"]["total_return"] is not None


def test_backtest_result_format(sample_backtest_config):
    """测试回测结果格式标准化"""
    from app.services.backtest_service import backtest_service

    result = backtest_service.execute(sample_backtest_config)

    # 验证数据格式
    for point in result["equity_curve"]:
        assert "date" in point
        assert "value" in point

    metrics = result["metrics"]
    assert "sharpe_ratio" in metrics
    assert "max_drawdown" in metrics
    assert "win_rate" in metrics