"""股票数据API接口测试"""

import pytest
from httpx import AsyncClient, ASGITransport


@pytest.mark.asyncio
async def test_get_kline():
    """测试K线数据API"""
    from main import app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/stock/000001/kline?days=30")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)


@pytest.mark.asyncio
async def test_search_stock():
    """测试股票搜索API"""
    from main import app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/stock/search?keyword=平安")
        assert response.status_code == 200


@pytest.mark.asyncio
async def test_invalid_stock_code():
    """测试无效股票代码"""
    from main import app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/stock/123/kline?days=30")
        assert response.status_code == 400