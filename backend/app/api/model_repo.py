"""模型仓库 API - 管理已训练模型（列表/详情/重命名/删除）

已实现用户隔离和存储优化：
- 每用户最多存储 20 个模型
- 超出时自动清理最旧的模型
- 模型文件统一存储在用户隔离目录
"""

import json
import logging
import pickle
from datetime import datetime, timedelta
from pathlib import Path
from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional

import joblib
import numpy as np
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.auth_deps import require_auth
from app.core.config import settings
from app.db.user_db import (
    add_user_model,
    delete_user_model,
    get_user_model,
    get_user_models,
    init_db,
    update_user_model,
)

logger = logging.getLogger(__name__)
router = APIRouter()

# 每用户模型数量上限
MAX_MODELS_PER_USER = 20

# 模型文件存储目录
MODEL_FILES_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "model_files"


def _get_user_model_dir(user_id: int) -> Path:
    """获取用户模型文件目录"""
    user_dir = MODEL_FILES_DIR / str(user_id)
    user_dir.mkdir(parents=True, exist_ok=True)
    return user_dir


def _cleanup_old_models(user_id: int) -> None:
    """清理用户最旧的模型，确保不超过上限"""
    models = get_user_models(user_id)
    if len(models) <= MAX_MODELS_PER_USER:
        return

    # 按时间排序，删除最旧的
    models_sorted = sorted(models, key=lambda m: m.get("created_at", ""))
    to_delete = models_sorted[: len(models) - MAX_MODELS_PER_USER]
    for m in to_delete:
        training_id = m["training_id"]
        model_file = m.get("model_file", "")
        delete_user_model(user_id, training_id)
        if model_file and Path(model_file).exists():
            Path(model_file).unlink()
            logger.info(f"清理旧模型文件: {model_file}")


class RenameRequest(BaseModel):
    """重命名请求模型"""
    new_name: str = Field(..., min_length=1, max_length=64, description="新名称")


@router.get("/list")
async def get_model_list(user: dict = Depends(require_auth)):
    """获取当前用户所有已训练模型列表"""
    from app.db.user_db import get_user_models
    models = get_user_models(user["id"])
    return {"code": 0, "data": models}


@router.get("/{training_id}")
async def get_model_detail(training_id: str, user: dict = Depends(require_auth)):
    """获取单个模型详情"""
    from app.db.user_db import get_user_model
    model = get_user_model(user["id"], training_id)
    if not model:
        raise HTTPException(status_code=404, detail="模型不存在")
    return {"code": 0, "data": model}


@router.patch("/{training_id}/rename")
async def rename_trained_model(training_id: str, req: RenameRequest, user: dict = Depends(require_auth)):
    """重命名模型"""
    from app.db.user_db import get_user_model, update_user_model
    model = get_user_model(user["id"], training_id)
    if not model:
        raise HTTPException(status_code=404, detail="模型不存在")
    ok = update_user_model(user["id"], training_id, {"name": req.new_name})
    if not ok:
        raise HTTPException(status_code=500, detail="重命名失败")
    return {"code": 0, "msg": "重命名成功"}


@router.delete("/{training_id}")
async def delete_trained_model(training_id: str, user: dict = Depends(require_auth)):
    """删除模型（同时删除文件和数据库记录）"""
    from app.db.user_db import get_user_model, delete_user_model
    model = get_user_model(user["id"], training_id)
    if not model:
        raise HTTPException(status_code=404, detail="模型不存在")
    model_file = model.get("model_file", "")
    delete_user_model(user["id"], training_id)
    if model_file and Path(model_file).exists():
        Path(model_file).unlink()
        logger.info(f"已删除模型文件: {model_file}")
    return {"code": 0, "msg": "已删除", "data": {"training_id": training_id}}


@router.post("/{training_id}/predict")
async def predict_with_model(
    training_id: str,
    stock_code: str = Query(..., description="股票代码"),
    days: int = Query(default=365, ge=10, le=2000),
    adjust: str = Query(default="qfq"),
    user: dict = Depends(require_auth),
) -> Dict[str, Any]:
    """使用已训练模型对指定股票生成预测信号"""
    from app.db.user_db import get_user_model
    model = get_user_model(user["id"], training_id)
    if not model:
        raise HTTPException(status_code=404, detail="模型不存在")

    model_file = model.get("model_file", "")
    if not model_file or not Path(model_file).exists():
        raise HTTPException(status_code=404, detail="模型文件丢失，请重新训练")

    # 加载模型
    try:
        gbm = joblib.load(model_file)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"模型加载失败: {e}")

    # 获取行情数据并构造特征
    from app.bridge.stock_data_adapter import StockDataAdapter
    from datetime import datetime, timedelta

    end = datetime.now()
    start = end - timedelta(days=days)
    df = StockDataAdapter.get_stock_history(
        stock_code=stock_code,
        start_date=start.strftime("%Y-%m-%d"),
        end_date=end.strftime("%Y-%m-%d"),
        freq="daily",
        adjust=adjust,
    )
    if df is None or df.empty:
        raise HTTPException(status_code=404, detail=f"无法获取 {stock_code} 数据")

    # 构造特征
    df_feat = df.copy()
    df_feat["ret_1"] = df_feat["close"].pct_change()
    df_feat["ret_5"] = df_feat["close"].pct_change(5)
    df_feat["ret_10"] = df_feat["close"].pct_change(10)
    df_feat["vol_5"] = df_feat["ret_1"].rolling(5).std()
    df_feat["vol_10"] = df_feat["ret_1"].rolling(10).std()
    df_feat["ma5_bias"] = df_feat["close"] / df_feat["close"].rolling(5).mean() - 1
    df_feat["ma10_bias"] = df_feat["close"] / df_feat["close"].rolling(10).mean() - 1
    df_feat["ma20_bias"] = df_feat["close"] / df_feat["close"].rolling(20).mean() - 1
    df_feat["volume_ratio"] = df_feat["volume"] / df_feat["volume"].rolling(10).mean()
    df_feat["high_low_ratio"] = (df_feat["high"] - df_feat["low"]) / df_feat["close"]
    df_feat["price_position"] = (
        (df_feat["close"] - df_feat["low"].rolling(20).min())
        / (df_feat["high"].rolling(20).max() - df_feat["low"].rolling(20).min() + 1e-8)
    )

    feature_cols = ["ret_1", "ret_5", "ret_10", "vol_5", "vol_10",
                    "ma5_bias", "ma10_bias", "ma20_bias", "volume_ratio",
                    "high_low_ratio", "price_position"]
    df_feat = df_feat.dropna()

    if len(df_feat) == 0:
        raise HTTPException(status_code=400, detail="特征数据为空，请增加数据天数")

    # 预测
    predictions = gbm.predict(df_feat[feature_cols].values)

    # 生成信号
    signals = pd.Series(0.0, index=df_feat.index)
    for i, idx in enumerate(df_feat.index):
        signals.loc[idx] = np.sign(predictions[i]) if i < len(predictions) else 0.0

    result = [
        {"date": str(d)[:10], "signal": float(s)}
        for d, s in signals.items()
    ]
    return {
        "code": 0,
        "data": {
            "training_id": training_id,
            "stock_code": stock_code,
            "count": len(result),
            "signals": result,
            "feature_cols": feature_cols,
        },
    }


@router.post("/register")
async def register_model(
    training_id: str,
    name: str,
    model_type: str,
    stock_code: str,
    config: Dict[str, Any],
    metrics: Dict[str, Any],
    user: dict = Depends(require_auth),
) -> Dict[str, Any]:
    """注册训练完成的模型到仓库"""
    from app.db.user_db import add_user_model
    user_dir = _get_user_model_dir(user["id"])
    model_file = str(user_dir / f"{training_id}.pkl")

    # 清理旧模型
    _cleanup_old_models(user["id"])

    # 注册到数据库
    ok = add_user_model(user["id"], training_id, name, model_type, stock_code, config, metrics, model_file)
    if not ok:
        raise HTTPException(status_code=400, detail="模型注册失败（可能已存在）")
    return {"code": 0, "msg": "模型已注册", "data": {"training_id": training_id, "model_file": model_file}}


@router.put("/{training_id}/model-file")
async def upload_model_file(
    training_id: str,
    model_data: dict,
    user: dict = Depends(require_auth),
) -> Dict[str, Any]:
    """上传模型文件（pickle 序列化数据）"""
    from app.db.user_db import get_user_model
    model = get_user_model(user["id"], training_id)
    if not model:
        raise HTTPException(status_code=404, detail="模型记录不存在")

    user_dir = _get_user_model_dir(user["id"])
    model_file = str(user_dir / f"{training_id}.pkl")

    # 写入模型文件
    try:
        with open(model_file, "wb") as f:
            pickle.dump(model_data, f)
        # 更新数据库中的文件路径
        from app.db.user_db import update_user_model
        update_user_model(user["id"], training_id, {"model_file": model_file})
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"模型文件保存失败: {e}")

    return {"code": 0, "msg": "模型文件已保存", "data": {"model_file": model_file}}
