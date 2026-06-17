"""通用辅助函数"""

import re
from datetime import date, timedelta
from typing import Optional


def validate_stock_code(code: str) -> bool:
    """校验股票代码格式: 6位数字"""
    return bool(re.match(r"^\d{6}$", code))


def validate_date(date_str: str) -> bool:
    """校验日期格式: YYYY-MM-DD"""
    try:
        parts = date_str.split("-")
        if len(parts) != 3:
            return False
        d = date(int(parts[0]), int(parts[1]), int(parts[2]))
        return True
    except (ValueError, IndexError):
        return False


def get_market_suffix(code: str) -> Optional[str]:
    """根据股票代码判断市场后缀"""
    if not validate_stock_code(code):
        return None
    if code.startswith(("6", "9")):
        return "SH"
    elif code.startswith(("0", "2", "3")):
        return "SZ"
    return None


def get_trading_dates(start: str, end: str, max_days: int = 500) -> list:
    """生成交易日列表 (简化版: 排除周末)"""
    try:
        start_date = date.fromisoformat(start)
        end_date = date.fromisoformat(end)
    except ValueError:
        return []

    dates = []
    current = start_date
    while current <= end_date and len(dates) < max_days:
        if current.weekday() < 5:  # 周一~周五
            dates.append(current.isoformat())
        current += timedelta(days=1)

    return dates