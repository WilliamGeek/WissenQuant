"""因子查询服务"""

import logging
from typing import List, Dict

from app.bridge.qlib_adapter import qlib_adapter

logger = logging.getLogger(__name__)


class FactorService:
    """因子服务"""

    def list_all(self) -> List[Dict[str, str]]:
        """获取所有因子列表"""
        raw = qlib_adapter.list_factors()

        # qlib 服务返回 {"factors": [{name, formula, category, description}], "total": N}
        raw_factors = raw.get("factors", [])
        if isinstance(raw_factors, list) and raw_factors and isinstance(raw_factors[0], dict):
            # qlib 服务返回：提取完整信息
            result = []
            seen_names = set()
            for f in raw_factors:
                name = f.get("name", "")
                if not name or name.upper() in seen_names:
                    continue
                seen_names.add(name.upper())
                result.append({
                    "name": name,
                    "formula": f.get("formula", ""),
                    "category": f.get("category", "其他"),
                    "description": f.get("description", ""),
                })
            return result
        else:
            # fallback 返回：字符串列表，需要添加默认分类
            qlib_factors = raw_factors if isinstance(raw_factors, list) else []
            result = []
            seen_names = set()
            for f in qlib_factors:
                fname = f.upper()
                if fname in seen_names:
                    continue
                seen_names.add(fname)
                result.append({
                    "name": f,
                    "formula": "",
                    "category": "其他",
                    "description": "",
                })
            return result


# 全局单例
factor_service = FactorService()