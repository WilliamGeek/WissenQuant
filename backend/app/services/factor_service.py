"""因子查询服务"""

import logging
from typing import List, Dict

from app.bridge.qlib_adapter import qlib_adapter

logger = logging.getLogger(__name__)

# 内置因子分类
FACTOR_CATEGORIES = {
    "动量类": ["ROC5", "ROC10", "ROC20", "RSI5", "RSI10", "RSI20", "RSI60", "MACD"],
    "反转类": ["KMID", "KLEN", "KMID2", "KSFT", "KSFT2"],
    "波动类": ["STD5", "STD10", "STD20", "ATR14"],
    "量价类": ["VROC5", "VROC10", "VSTD5", "VSTD20", "TVMA5", "TVMA20", "TVSTD5"],
    "均线类": ["MA5", "MA10", "MA20", "MA60", "MA120"],
    "基础类": ["OPEN", "HIGH", "LOW", "CLOSE", "VOLUME", "VWAP"],
}


class FactorService:
    """因子服务"""

    def list_all(self) -> List[Dict[str, str]]:
        """获取所有因子列表"""
        raw = qlib_adapter.list_factors()

        # qlib 服务和 fallback 都返回 {"factors": [...], "total": N}
        # 但 qlib 服务返回的 factors 是对象列表 [{name, description, formula}]
        # fallback 返回的 factors 是字符串列表 ["KMID", "KLEN", ...]
        raw_factors = raw.get("factors", [])
        if isinstance(raw_factors, list) and raw_factors and isinstance(raw_factors[0], dict):
            # qlib 服务返回：提取 name 字段
            qlib_factors = [f.get("name", f.get("formula", "")) for f in raw_factors]
        else:
            # fallback 返回：已经是字符串列表
            qlib_factors = raw_factors if isinstance(raw_factors, list) else []

        # 按类别分组
        category_map: Dict[str, str] = {}
        for cat, factors in FACTOR_CATEGORIES.items():
            for f in factors:
                category_map[f.upper()] = cat

        result = []
        seen_names = set()
        for f in qlib_factors:
            fname = f.upper()
            if fname in seen_names:
                continue
            seen_names.add(fname)
            cat = "其他"
            for known_cat, known_factors in FACTOR_CATEGORIES.items():
                if fname in [k.upper() for k in known_factors]:
                    cat = known_cat
                    break
            result.append({"name": f, "description": f"{cat}因子", "category": cat})

        # 添加自定义因子（不在 qlib 返回结果中的内置因子）
        for cat, factors in FACTOR_CATEGORIES.items():
            for f in factors:
                if f.upper() not in seen_names:
                    seen_names.add(f.upper())
                    result.append({"name": f, "description": f"{cat}因子", "category": cat})

        return result


# 全局单例
factor_service = FactorService()