"""回测API接口测试"""

import pytest
from httpx import AsyncClient, ASGITransport


@pytest.mark.asyncio
async def test_backtest_run():
    """测试回测执行API"""
    from main import app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/backtest/run",
            json={
                "stock_code": "000001",
                "start_date": "2023-01-01",
                "end_date": "2024-12-31",
                "initial_capital": 1000000,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert "equity_curve" in data
        assert "metrics" in data