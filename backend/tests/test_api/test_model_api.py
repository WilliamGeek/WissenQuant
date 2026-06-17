"""模型API接口测试"""

import pytest
from httpx import AsyncClient, ASGITransport


@pytest.mark.asyncio
async def test_factor_list():
    """测试因子列表API"""
    from main import app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/factor/list")
        assert response.status_code == 200
        data = response.json()
        assert "factors" in data
        assert data["total"] > 0


@pytest.mark.asyncio
async def test_model_train():
    """测试模型训练API"""
    from main import app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/model/train",
            json={
                "model_type": "lightgbm",
                "train_start": "2010-01-01",
                "train_end": "2021-12-31",
                "valid_start": "2022-01-01",
                "valid_end": "2022-12-31",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert "id" in data