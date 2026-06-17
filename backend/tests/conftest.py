"""Pytest 配置与 Fixtures"""

import sys
from pathlib import Path

import pytest

# 确保项目路径在 sys.path 中
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


@pytest.fixture
def sample_strategy_request():
    """示例策略生成请求"""
    return {
        "description": "基于MACD金叉和RSI确认的买入策略",
        "platform": "python",
        "style": "trend",
    }


@pytest.fixture
def sample_backtest_config():
    """示例回测配置"""
    return {
        "stock_code": "000001",
        "start_date": "2023-01-01",
        "end_date": "2024-12-31",
        "initial_capital": 1000000,
    }


@pytest.fixture
def sample_kline_data():
    """示例K线数据"""
    return [
        {"date": "2024-01-02", "open": 10.5, "close": 10.8, "high": 11.0, "low": 10.3, "volume": 1000000},
        {"date": "2024-01-03", "open": 10.8, "close": 10.6, "high": 11.1, "low": 10.5, "volume": 1200000},
        {"date": "2024-01-04", "open": 10.6, "close": 11.2, "high": 11.3, "low": 10.5, "volume": 1500000},
    ]