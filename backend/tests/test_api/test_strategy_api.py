"""策略API接口测试"""

import pytest
from httpx import AsyncClient, ASGITransport


@pytest.fixture
def app():
    from main import app
    return app


@pytest.mark.asyncio
async def test_health_check():
    """测试健康检查"""
    from main import app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"


@pytest.mark.asyncio
async def test_root():
    """测试根路径"""
    from main import app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["service"] == "WissenQuant"


@pytest.mark.asyncio
async def test_strategy_generate():
    """测试策略生成API (使用降级模式)"""
    from main import app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/strategy/generate",
            json={
                "description": "基于双均线交叉的量化策略",
                "platform": "python",
                "style": "momentum",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert "code" in data
        assert "platform" in data


@pytest.mark.asyncio
async def test_strategy_history():
    """测试策略历史"""
    from main import app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/strategy/history")
        assert response.status_code == 200