"""回测 API 路由 (基于 Qlib 引擎)"""

import asyncio
import logging
import uuid
import threading
from fastapi import APIRouter

from app.schemas.backtest import BacktestRunRequest, BacktestResultResponse, DataPreviewResponse
from app.services.backtest_service import backtest_service
from app.bridge.stock_data_adapter import StockDataAdapter

logger = logging.getLogger(__name__)
router = APIRouter()

# 数据获取超时（秒）
FETCH_DATA_TIMEOUT = 12
FETCH_ALL_A_TIMEOUT = 10

# 回测任务存储（内存）
_backtest_tasks: dict = {}


@router.get("/fetch-data", response_model=DataPreviewResponse)
async def fetch_data(stock_code: str, start_date: str, end_date: str, adjust: str = "qfq"):
    """预拉取股票数据（用于前端确认数据可用）

    优化:
    - 使用专用线程池，避免线程耗尽
    - 每个数据源独立超时
    - 失败时降级返回基本信息
    """
    import concurrent.futures

    try:
        from datetime import datetime

        sd = datetime.strptime(start_date, "%Y-%m-%d")
        ed = datetime.strptime(end_date, "%Y-%m-%d")
        days = max((ed - sd).days + 1, 60)

        # 使用专用线程池
        executor = concurrent.futures.ThreadPoolExecutor(max_workers=2)

        # 获取 K线数据
        kline = []
        try:
            kline_future = executor.submit(
                StockDataAdapter.get_kline, stock_code, days, "daily", adjust
            )
            kline = await asyncio.wait_for(
                asyncio.wrap_future(kline_future),
                timeout=10
            )
            logger.info(f"K线数据获取成功: stock_code={stock_code}, count={len(kline) if kline else 0}")
        except asyncio.TimeoutError:
            logger.warning(f"K线数据获取超时: stock_code={stock_code}")
        except Exception as e:
            logger.error(f"K线数据获取失败: stock_code={stock_code}, error={e}")

        # 获取股票名称
        name = stock_code
        try:
            name_future = executor.submit(
                StockDataAdapter.get_realtime_quote, [stock_code]
            )
            quotes = await asyncio.wait_for(
                asyncio.wrap_future(name_future),
                timeout=5
            )
            if quotes:
                name = quotes[0]["name"]
                logger.info(f"股票名称获取成功: stock_code={stock_code}, name={name}")
        except asyncio.TimeoutError:
            logger.warning(f"股票名称获取超时: stock_code={stock_code}")
        except Exception as e:
            logger.warning(f"股票名称获取失败: stock_code={stock_code}, error={e}")

        executor.shutdown(wait=False)
        return {"name": name, "count": len(kline) if kline else 0}
    except Exception as e:
        logger.error(f"数据预拉取失败: stock_code={stock_code}, error={e}", exc_info=True)
        return {"name": stock_code, "count": 0}


@router.get("/fetch-all-a")
async def fetch_all_a_data(start_date: str, end_date: str):
    """预拉取全A股列表（用于全A选股回测模式）

    数据源优先级: 东财API > AKShare
    优化:
    - 优先使用东财 push2 HTTP API（速度快、不封IP）
    - 降级到 AKShare（带超时保护）
    - 整体超时保护（15秒）
    - 带重试机制

    返回:
        { stock_count: int, sample: [{code, name}, ...] }
    """
    for attempt in range(2):
        try:
            result = await asyncio.wait_for(
                _fetch_all_a_stocks(),
                timeout=FETCH_ALL_A_TIMEOUT,
            )
            return result
        except asyncio.TimeoutError:
            logger.warning(f"全A股列表获取超时 (attempt {attempt + 1}/2)")
            if attempt == 1:
                return {"stock_count": 0, "sample": [], "error": "获取超时，请检查网络连接"}
        except Exception as e:
            logger.error(f"全A股列表获取失败 (attempt {attempt + 1}/2): {e}")
            if attempt == 1:
                return {"stock_count": 0, "sample": [], "error": str(e)}

    return {"stock_count": 0, "sample": [], "error": "未知错误"}


async def _fetch_all_a_stocks():
    """获取全A股列表（内部实现，带数据源降级）"""
    import concurrent.futures

    # 使用专用线程池，避免线程耗尽
    executor = concurrent.futures.ThreadPoolExecutor(max_workers=2)

    # 优先使用东财 API（速度快，参考 a-stock-data 技能模块）
    try:
        future = executor.submit(_fetch_all_a_from_tencent)
        result = await asyncio.wait_for(
            asyncio.wrap_future(future),
            timeout=8
        )
        if result and result.get("stocks"):
            total = result.get("total", len(result["stocks"]))
            logger.info(f"东财获取全A股列表成功: 总数{total}, 本页{len(result['stocks'])}只")
            executor.shutdown(wait=False)
            return {"stock_count": total, "sample": result["stocks"][:20]}
    except asyncio.TimeoutError:
        logger.warning("东财获取全A股列表超时(8s)")
    except Exception as e:
        logger.warning(f"东财获取全A股列表失败，降级到AKShare: {e}")

    # 降级到 AKShare
    try:
        future = executor.submit(_fetch_all_a_from_akshare)
        stocks = await asyncio.wait_for(
            asyncio.wrap_future(future),
            timeout=8
        )
        executor.shutdown(wait=False)
        if stocks:
            logger.info(f"AKShare获取全A股列表成功: {len(stocks)} 只")
            return {"stock_count": len(stocks), "sample": stocks[:20]}
    except asyncio.TimeoutError:
        logger.warning("AKShare获取全A股列表超时(8s)")
    except Exception as e:
        logger.error(f"AKShare获取全A股列表也失败: {e}")

    executor.shutdown(wait=False)
    return {"stock_count": 0, "sample": [], "error": "所有数据源均失败"}


def _fetch_all_a_from_tencent():
    """通过东财 API 获取全A股列表

    参考 a-stock-data 技能模块的东财 push2 接口。
    只获取第一页（100条）+ 总数，用于前端展示。
    后端回测执行时会按需拉取更多数据。
    """
    import urllib.request
    import urllib.parse
    import json

    url = "https://push2.eastmoney.com/api/qt/clist/get"
    params = {
        "pn": 1,
        "pz": 100,
        "po": 1,
        "np": 1,
        "fltt": 2,
        "invt": 2,
        "fs": "m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23",
        "fields": "f12,f14",
    }

    query = urllib.parse.urlencode(params)
    full_url = f"{url}?{query}"

    req = urllib.request.Request(full_url)
    req.add_header(
        "User-Agent",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    )
    req.add_header("Referer", "https://quote.eastmoney.com/")

    resp = urllib.request.urlopen(req, timeout=5)
    data = json.loads(resp.read().decode("utf-8"))

    stocks = []
    total = 0
    if data.get("data"):
        total = data["data"].get("total", 0)
        diff = data["data"].get("diff", [])
        for item in diff:
            code = str(item.get("f12", ""))
            name = str(item.get("f14", ""))
            if code and len(code) == 6 and code.isdigit():
                stocks.append({"code": code, "name": name})

    # 返回总数 + 第一页数据
    return {"total": total, "stocks": stocks}


def _fetch_all_a_from_akshare():
    """通过 AKShare 获取全A股列表（降级方案）"""
    import akshare as ak

    stock_list = ak.stock_info_a_code_name()
    if stock_list is None or stock_list.empty:
        return []

    stocks = []
    for _, row in stock_list.iterrows():
        code = str(row.get("code", ""))
        name = str(row.get("name", ""))
        if len(code) == 6 and code.isdigit():
            stocks.append({"code": code, "name": name})
    return stocks


@router.post("/run")
async def run_backtest(req: BacktestRunRequest):
    """提交回测任务（异步）

    立即返回 task_id，前端通过 /result/{task_id} 轮询结果。
    """
    task_id = str(uuid.uuid4())[:8]
    config = req.model_dump()

    # 在后台线程执行回测
    def _execute():
        try:
            _backtest_tasks[task_id]["status"] = "running"
            result = backtest_service.execute(config)
            _backtest_tasks[task_id]["status"] = "completed"
            _backtest_tasks[task_id]["result"] = result
        except Exception as e:
            logger.error(f"回测执行失败 [{task_id}]: {e}", exc_info=True)
            _backtest_tasks[task_id]["status"] = "failed"
            _backtest_tasks[task_id]["error"] = str(e)

    _backtest_tasks[task_id] = {
        "status": "pending",
        "result": None,
        "error": None,
    }

    thread = threading.Thread(target=_execute, daemon=True)
    thread.start()

    return {"task_id": task_id, "status": "pending"}


@router.get("/result/{task_id}")
async def get_backtest_result(task_id: str):
    """获取回测结果（轮询接口）

    返回:
        - pending: 排队中
        - running: 执行中
        - completed: 完成，附带结果
        - failed: 失败，附带错误信息
    """
    task = _backtest_tasks.get(task_id)
    if not task:
        return {"status": "not_found", "error": "任务不存在"}

    if task["status"] == "completed":
        return {
            "status": "completed",
            "result": task["result"],
        }
    elif task["status"] == "failed":
        return {
            "status": "failed",
            "error": task.get("error", "未知错误"),
        }
    else:
        return {"status": task["status"]}
