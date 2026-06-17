"""技术指标服务测试"""

import pytest
import numpy as np


@pytest.fixture
def indicator_service():
    from app.services.indicator_service import IndicatorService
    return IndicatorService()


def test_indicator_list(indicator_service):
    """测试指标列表"""
    indicators = indicator_service.list_all()
    assert "macd" in indicators
    assert "rsi" in indicators
    assert "boll" in indicators
    assert "kdj" in indicators


def test_calc_ma(indicator_service):
    """测试均线计算"""
    data = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0])
    result = indicator_service._calc_ma(data, 3)

    assert result[0] is None
    assert result[1] is None
    assert result[2] == 11.0  # (10+11+12)/3
    assert result[3] == 12.0  # (11+12+13)/3
    assert result[4] == 13.0


def test_calc_rsi(indicator_service):
    """测试RSI计算"""
    closes = np.array([44.0, 44.5, 45.0, 45.5, 46.0, 46.5, 46.0,
                       45.5, 46.5, 47.0, 47.5, 48.0, 47.5, 48.5, 49.0])
    result = indicator_service._calc_rsi(closes, {"period": 14})

    assert result[0] is None
    # RSI 应该在 0-100 之间
    assert all(v is None or (0 <= v <= 100) for v in result)


def test_indicator_calculate_macd(indicator_service):
    """测试MACD指标计算"""
    result = indicator_service.calculate(
        code="000001",
        indicator="macd",
        days=60,
    )

    assert result["name"] == "MACD"
    assert "dates" in result
    assert "values" in result
    assert "DIF" in result["values"]
    assert "DEA" in result["values"]
    assert "MACD" in result["values"]


def test_indicator_calculate_invalid():
    """测试无效指标"""
    from app.services.indicator_service import indicator_service

    with pytest.raises(ValueError, match="不支持的指标"):
        indicator_service.calculate(code="000001", indicator="invalid_indicator", days=60)