"""
eltdx 数据适配器 - 通达信7709协议客户端
提供A股实时行情、K线、分时、成交明细、集合竞价等数据
作为 mootdx/腾讯财经 的增强数据源，支持降级回退
"""
import logging
from typing import List, Dict, Optional, Any
from contextlib import contextmanager

logger = logging.getLogger(__name__)

# eltdx 延迟导入标记
_eltdx_available = None


def _check_eltdx():
    """检查 eltdx 是否可用"""
    global _eltdx_available
    if _eltdx_available is None:
        try:
            import eltdx
            _eltdx_available = True
        except ImportError:
            _eltdx_available = False
            logger.warning("eltdx 未安装，TDX增强数据源不可用")
    return _eltdx_available


class EltdxAdapter:
    """
    通达信协议数据适配器
    
    使用 eltdx 库直连 TDX 7709 服务器，提供:
    - 实时行情快照（批量）
    - K线数据（多周期、服务端复权）
    - 分时数据（当日/历史）
    - 成交明细（当日/历史）
    - 集合竞价快照（09:25）
    - F10资料（公司概况、热点题材、财务报表等）
    - 题材/概念板块查询
    """
    
    def __init__(self, timeout: float = 5.0, pool_size: int = 1):
        self.timeout = timeout
        self.pool_size = pool_size
        self._client = None
        self._init_failed = False  # 标记初始化是否失败，避免重复尝试
    
    def _get_client(self):
        """获取或创建 TdxClient（懒初始化，失败后可重试）"""
        if not _check_eltdx():
            return None

        if self._client is None:
            try:
                from eltdx import TdxClient
                self._client = TdxClient.from_hosts(
                    timeout=self.timeout,
                    pool_size=self.pool_size,
                    probe_hosts=False,  # 禁用探测，避免初始化时卡住
                )
                logger.info("eltdx TdxClient 初始化成功")
                self._init_failed = False  # 初始化成功，清除失败标记
            except Exception as e:
                logger.error(f"eltdx TdxClient 初始化失败: {e}")
                self._client = None
                self._init_failed = True
        return self._client
    
    def close(self):
        """关闭连接"""
        if self._client is not None:
            try:
                self._client.close()
            except Exception as e:
                logger.warning(f"eltdx 关闭连接异常: {e}")
            finally:
                self._client = None
    
    @contextmanager
    def _client_ctx(self):
        """获取客户端上下文（确保连接可用）"""
        client = self._get_client()
        if client is None:
            raise RuntimeError("eltdx 客户端不可用")
        try:
            yield client
        except Exception as e:
            # 连接异常时重置客户端和失败标记，允许下次重试
            logger.warning(f"eltdx 连接异常，将重置并重试: {e}")
            self._client = None
            self._init_failed = False
            raise
    
    def _to_tdx_code(self, code: str) -> str:
        """
        转换股票代码为 eltdx 格式 (sh600000/sz000001/bj830799)
        
        支持输入:
        - 纯数字: 600000 → sh600000
        - 带前缀: SH600000 → sh600000
        - 带后缀: 600000.SH → sh600000
        """
        code = code.strip().upper()
        
        # 处理后缀格式: 600000.SH
        if '.' in code:
            parts = code.split('.')
            num, exchange = parts[0], parts[1].lower()
            if exchange in ('sh', 'sz', 'bj'):
                return f"{exchange}{num}"
        
        # 处理前缀格式: SH600000
        if code.startswith(('SH', 'SZ', 'BJ')):
            return code.lower()
        
        # 纯数字，根据规则判断市场
        num = code.lstrip('0') if len(code) > 6 else code
        if code.startswith(('6', '9')):
            return f"sh{code}"
        elif code.startswith(('0', '2', '3')):
            return f"sz{code}"
        elif code.startswith(('4', '8')):
            return f"bj{code}"
        else:
            return f"sh{code}"
    
    def _from_tdx_code(self, full_code: str) -> str:
        """从 eltdx 格式提取纯数字代码"""
        return full_code.replace('sh', '').replace('sz', '').replace('bj', '')
    
    # ========== 实时行情 ==========
    
    def get_realtime_quote(self, codes: List[str]) -> List[Dict]:
        """
        获取实时行情快照（批量）
        
        Args:
            codes: 股票代码列表，如 ['000001', '600000']
        
        Returns:
            行情数据列表，每条包含 code/name/price/change/change_pct 等
        """
        logger.debug(f"[eltdx] get_realtime_quote 入参: codes={codes}")
        try:
            tdx_codes = [self._to_tdx_code(c) for c in codes]
            logger.debug(f"[eltdx] 代码转换: {codes} -> {tdx_codes}")
            
            with self._client_ctx() as client:
                logger.debug(f"[eltdx] 调用 client.quotes.get_snapshots({tdx_codes})")
                snapshots = client.quotes.get_snapshots(tdx_codes)
            
            logger.debug(f"[eltdx] 返回 {len(snapshots)} 条快照")
            result = []
            for snap in snapshots:
                # snap 是 QuoteSnapshot dataclass
                buy1 = snap.buy_levels[0] if snap.buy_levels else None
                sell1 = snap.sell_levels[0] if snap.sell_levels else None
                
                result.append({
                    'code': snap.code,
                    'exchange': snap.exchange,
                    'price': snap.last_price,
                    'pre_close': snap.pre_close_price,
                    'open': snap.open_price,
                    'high': snap.high_price,
                    'low': snap.low_price,
                    'change': snap.change,
                    'change_pct': snap.change_pct,  # eltdx 返回的已是百分比值
                    'volume': snap.total_hand,
                    'amount': snap.amount,
                    'bid1': buy1.price if buy1 else 0,
                    'bid1_vol': buy1.volume if buy1 else 0,
                    'ask1': sell1.price if sell1 else 0,
                    'ask1_vol': sell1.volume if sell1 else 0,
                })
            
            logger.info(f"[eltdx] 实时行情获取成功: {len(result)} 只股票")
            return result
        except Exception as e:
            logger.error(f"[eltdx] 获取实时行情失败: codes={codes}, error={type(e).__name__}: {e}")
            return []
    
    def get_depth(self, codes: List[str]) -> List[Dict]:
        """
        获取五档盘口数据
        
        Args:
            codes: 股票代码列表
        
        Returns:
            五档盘口数据列表
        """
        try:
            tdx_codes = [self._to_tdx_code(c) for c in codes]
            
            with self._client_ctx() as client:
                depths = client.quotes.get_depth(tdx_codes)
            
            result = []
            for d in depths:
                item = {'code': d.code}
                # 买盘5档
                for i, level in enumerate(d.buy_levels[:5]):
                    item[f'bid{i+1}'] = level.price
                    item[f'bid{i+1}_vol'] = level.volume
                # 卖盘5档
                for i, level in enumerate(d.sell_levels[:5]):
                    item[f'ask{i+1}'] = level.price
                    item[f'ask{i+1}_vol'] = level.volume
                result.append(item)
            
            return result
        except Exception as e:
            logger.error(f"eltdx 获取五档盘口失败: {e}")
            return []
    
    # ========== K线数据 ==========
    
    def get_kline(self, code: str, count: int = 365, period: str = 'day',
                  adjust: Optional[str] = 'qfq') -> List[Dict]:
        """
        获取K线数据
        
        Args:
            code: 股票代码
            count: 获取数量
            period: 周期 (1min/5min/15min/30min/60min/day/week/month)
            adjust: 复权类型 (qfq前复权/hfq后复权/None不复权)
        
        Returns:
            K线数据列表
        """
        logger.debug(f"[eltdx] get_kline 入参: code={code}, count={count}, period={period}, adjust={adjust}")
        try:
            tdx_code = self._to_tdx_code(code)
            logger.debug(f"[eltdx] 代码转换: {code} -> {tdx_code}")
            
            with self._client_ctx() as client:
                logger.debug(f"[eltdx] 调用 client.bars.get({tdx_code}, period={period}, count={count}, adjust={adjust})")
                series = client.bars.get(
                    tdx_code,
                    period=period,
                    count=count,
                    adjust=adjust,
                )
            
            logger.debug(f"[eltdx] K线返回: {series.count} 条数据")
            result = []
            for bar in series.bars:
                result.append({
                    'date': bar.time.strftime('%Y-%m-%d %H:%M') if hasattr(bar.time, 'strftime') else str(bar.time),
                    'open': bar.open,
                    'high': bar.high,
                    'low': bar.low,
                    'close': bar.close,
                    'volume': bar.volume_raw,
                    'amount': bar.amount,
                })
            
            logger.info(f"[eltdx] K线获取成功: {code} {period} {len(result)}条")
            return result
        except Exception as e:
            logger.error(f"[eltdx] 获取K线失败: code={code}, period={period}, count={count}, error={type(e).__name__}: {e}")
            return []
    
    def get_all_kline(self, code: str, period: str = 'day',
                      adjust: Optional[str] = 'qfq') -> List[Dict]:
        """
        获取全部K线数据（自动分页）
        
        Args:
            code: 股票代码
            period: 周期
            adjust: 复权类型
        
        Returns:
            全部K线数据
        """
        try:
            tdx_code = self._to_tdx_code(code)
            
            with self._client_ctx() as client:
                series = client.bars.all(
                    tdx_code,
                    period=period,
                    adjust=adjust,
                )
            
            result = []
            for bar in series.bars:
                result.append({
                    'date': bar.time.strftime('%Y-%m-%d %H:%M') if hasattr(bar.time, 'strftime') else str(bar.time),
                    'open': bar.open,
                    'high': bar.high,
                    'low': bar.low,
                    'close': bar.close,
                    'volume': bar.volume_raw,
                    'amount': bar.amount,
                })
            
            return result
        except Exception as e:
            logger.error(f"eltdx 获取全部K线失败: {e}")
            return []
    
    # ========== 分时数据 ==========
    
    def get_today_minutes(self, code: str) -> List[Dict]:
        """
        获取当日分时数据
        
        Args:
            code: 股票代码
        
        Returns:
            分时数据列表
        """
        try:
            tdx_code = self._to_tdx_code(code)
            
            with self._client_ctx() as client:
                series = client.minutes.today(tdx_code)
            
            result = []
            for pt in series.points:
                # pt.time 可能为 None，使用 pt.time_label 作为时间字符串
                time_str = pt.time_label if hasattr(pt, 'time_label') and pt.time_label else ''
                result.append({
                    'time': time_str,
                    'price': pt.price,
                    'avg_price': pt.avg_price or 0,
                    'volume': pt.volume,
                })
            
            return result
        except Exception as e:
            logger.error(f"eltdx 获取分时数据失败: {e}")
            return []
    
    def get_history_minutes(self, code: str, trading_date: str) -> List[Dict]:
        """
        获取历史分时数据
        
        Args:
            code: 股票代码
            trading_date: 交易日期 (YYYY-MM-DD)
        
        Returns:
            历史分时数据
        """
        try:
            tdx_code = self._to_tdx_code(code)
            
            from datetime import date
            dt = date.fromisoformat(trading_date)
            
            with self._client_ctx() as client:
                series = client.minutes.history(tdx_code, dt)
            
            result = []
            for pt in series.points:
                # pt.time 可能为 None，使用 pt.time_label 作为时间字符串
                time_str = pt.time_label if hasattr(pt, 'time_label') and pt.time_label else ''
                if not time_str and pt.time and hasattr(pt.time, 'strftime'):
                    time_str = pt.time.strftime('%H:%M')
                result.append({
                    'time': time_str,
                    'price': pt.price,
                    'avg_price': pt.avg_price or 0,
                    'volume': pt.volume,
                })
            
            return result
        except Exception as e:
            logger.error(f"eltdx 获取历史分时失败: {e}")
            return []

    def get_minute_data_range(self, code: str, start_date: str, end_date: str) -> List[Dict]:
        """批量获取日期范围内的1分钟K线数据（用于回测）

        使用 client.bars.all() 拉取全量1分钟K线，然后按日期范围过滤。

        Args:
            code: 股票代码
            start_date: 起始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)

        Returns:
            1分钟K线数据列表，每条包含 datetime/open/high/low/close/volume
        """
        try:
            from datetime import datetime

            tdx_code = self._to_tdx_code(code)

            logger.info(f"eltdx 1分钟K线回测: {code} 拉取全量1分钟K线数据")

            with self._client_ctx() as client:
                # 使用 bars.all() 拉取全量1分钟K线
                series = client.bars.all(
                    tdx_code,
                    period="1m",
                    adjust="none",
                )

            if not series or not series.bars:
                logger.warning(f"eltdx 1分钟K线回测: {code} 无数据")
                return []

            logger.info(f"eltdx 1分钟K线回测: {code} 共获取 {len(series.bars)} 条原始数据")

            # 诊断：检查第一条数据的时间字段格式和实际时间范围
            if series.bars:
                first_bar = series.bars[0]
                last_bar = series.bars[-1]
                
                # 强制打印诊断信息，包括时间字段的完整属性
                logger.info(f"eltdx 1分钟K线回测: {code} 首条时间原始值={first_bar.time}, 类型={type(first_bar.time).__name__}, 属性={dir(first_bar.time)}")
                logger.info(f"eltdx 1分钟K线回测: {code} 末条时间原始值={last_bar.time}, 类型={type(last_bar.time).__name__}")
                
                # 提取实际日期范围
                first_date = None
                last_date = None
                
                # 尝试多种方式提取日期
                if hasattr(first_bar.time, 'strftime'):
                    first_date = first_bar.time.strftime('%Y-%m-%d')
                    logger.info(f"eltdx 1分钟K线回测: {code} 首条使用strftime提取: {first_date}")
                elif isinstance(first_bar.time, str):
                    first_date = first_bar.time[:10] if len(first_bar.time) >= 10 else first_bar.time
                    logger.info(f"eltdx 1分钟K线回测: {code} 首条为字符串，提取: {first_date}")
                elif isinstance(first_bar.time, (int, float)):
                    try:
                        from datetime import datetime as dt
                        if first_bar.time > 1e9:  # 秒级时间戳
                            first_date = dt.fromtimestamp(first_bar.time).strftime('%Y-%m-%d')
                        elif first_bar.time > 1e6:  # 毫秒级时间戳
                            first_date = dt.fromtimestamp(first_bar.time / 1000).strftime('%Y-%m-%d')
                        logger.info(f"eltdx 1分钟K线回测: {code} 首条为数值，提取: {first_date}")
                    except Exception as e:
                        logger.warning(f"eltdx 1分钟K线回测: {code} 首条数值转换失败: {e}")
                else:
                    logger.warning(f"eltdx 1分钟K线回测: {code} 首条时间类型未知: {type(first_bar.time)}")
                
                if hasattr(last_bar.time, 'strftime'):
                    last_date = last_bar.time.strftime('%Y-%m-%d')
                    logger.info(f"eltdx 1分钟K线回测: {code} 末条使用strftime提取: {last_date}")
                elif isinstance(last_bar.time, str):
                    last_date = last_bar.time[:10] if len(last_bar.time) >= 10 else last_bar.time
                elif isinstance(last_bar.time, (int, float)):
                    try:
                        from datetime import datetime as dt
                        if last_bar.time > 1e9:
                            last_date = dt.fromtimestamp(last_bar.time).strftime('%Y-%m-%d')
                        elif last_bar.time > 1e6:
                            last_date = dt.fromtimestamp(last_bar.time / 1000).strftime('%Y-%m-%d')
                    except Exception:
                        pass
                
                if first_date and last_date:
                    logger.info(f"eltdx 1分钟K线回测: {code} 实际数据范围: {first_date} ~ {last_date}")
                    logger.info(f"eltdx 1分钟K线回测: {code} 请求范围: {start_date} ~ {end_date}")
                else:
                    logger.warning(f"eltdx 1分钟K线回测: {code} 无法提取日期范围: first_date={first_date}, last_date={last_date}")

            # 按日期范围过滤
            all_minutes = []
            skipped_no_strftime = 0
            skipped_out_of_range = 0
            for bar in series.bars:
                bar_time = bar.time

                # 尝试多种时间格式
                bar_date_str = None
                if hasattr(bar_time, 'strftime'):
                    # datetime 对象
                    bar_date_str = bar_time.strftime('%Y-%m-%d')
                elif isinstance(bar_time, str):
                    # 字符串格式，取前10个字符作为日期
                    bar_date_str = bar_time[:10] if len(bar_time) >= 10 else bar_time
                elif isinstance(bar_time, (int, float)):
                    # 可能是时间戳或分钟数
                    try:
                        from datetime import datetime as dt
                        if bar_time > 1e9:  # 秒级时间戳
                            bar_date_str = dt.fromtimestamp(bar_time).strftime('%Y-%m-%d')
                        elif bar_time > 1e6:  # 毫秒级时间戳
                            bar_date_str = dt.fromtimestamp(bar_time / 1000).strftime('%Y-%m-%d')
                    except Exception:
                        pass

                if bar_date_str is None:
                    skipped_no_strftime += 1
                    continue

                if start_date <= bar_date_str <= end_date:
                    # 确保返回的是 datetime 对象
                    dt_obj = bar_time if hasattr(bar_time, 'strftime') else None
                    if dt_obj is None and isinstance(bar_time, str):
                        try:
                            from datetime import datetime as dt
                            dt_obj = dt.strptime(bar_time[:19], '%Y-%m-%d %H:%M:%S')
                        except Exception:
                            continue
                    elif dt_obj is None and isinstance(bar_time, (int, float)):
                        try:
                            from datetime import datetime as dt
                            if bar_time > 1e9:
                                dt_obj = dt.fromtimestamp(bar_time)
                            elif bar_time > 1e6:
                                dt_obj = dt.fromtimestamp(bar_time / 1000)
                        except Exception:
                            continue

                    if dt_obj is not None:
                        all_minutes.append({
                            'datetime': dt_obj,
                            'open': bar.open,
                            'high': bar.high,
                            'low': bar.low,
                            'close': bar.close,
                            'volume': bar.volume_raw,
                        })
                else:
                    skipped_out_of_range += 1

            logger.info(f"eltdx 1分钟K线回测: {code} 过滤后共 {len(all_minutes)} 条数据 ({start_date}~{end_date}), 跳过: 无时间格式={skipped_no_strftime}, 超出范围={skipped_out_of_range}")

            # 如果过滤后数据为空，自动降级使用 TDX 实际可用的数据范围
            if not all_minutes and series.bars:
                logger.warning(f"eltdx 1分钟K线回测: {code} 请求范围 {start_date}~{end_date} 无数据，"
                             f"TDX 仅保留最近约90个交易日，自动降级使用可用数据范围")
                # 提取所有数据的时间范围
                valid_bars = []
                for bar in series.bars:
                    bar_time = bar.time
                    dt_obj = None
                    if hasattr(bar_time, 'strftime'):
                        dt_obj = bar_time
                    elif isinstance(bar_time, str):
                        try:
                            from datetime import datetime as dt
                            dt_obj = dt.strptime(bar_time[:19], '%Y-%m-%d %H:%M:%S')
                        except Exception:
                            continue
                    elif isinstance(bar_time, (int, float)):
                        try:
                            from datetime import datetime as dt
                            if bar_time > 1e9:
                                dt_obj = dt.fromtimestamp(bar_time)
                            elif bar_time > 1e6:
                                dt_obj = dt.fromtimestamp(bar_time / 1000)
                        except Exception:
                            continue

                    if dt_obj is not None:
                        valid_bars.append({
                            'datetime': dt_obj,
                            'open': bar.open,
                            'high': bar.high,
                            'low': bar.low,
                            'close': bar.close,
                            'volume': bar.volume_raw,
                        })
                
                if valid_bars:
                    logger.info(f"eltdx 1分钟K线回测: {code} 返回最近 {len(valid_bars)} 条可用数据")
                    return valid_bars
            
            return all_minutes
        except Exception as e:
            logger.error(f"eltdx 批量1分钟K线获取失败: {e}")
            return []

    # ========== 成交明细 ==========
    
    def get_today_trades(self, code: str, start: int = 0, 
                         count: int = 1800) -> List[Dict]:
        """
        获取当日成交明细
        
        Args:
            code: 股票代码
            start: 起始位置（分页）
            count: 获取数量
        
        Returns:
            成交明细列表
        """
        try:
            tdx_code = self._to_tdx_code(code)
            
            with self._client_ctx() as client:
                page = client.trades.today(tdx_code, start=start, count=count)
            
            result = []
            for tick in page.ticks:
                # time_minutes 是分钟数，转换为 HH:MM
                h = tick.time_minutes // 60
                m = tick.time_minutes % 60
                
                result.append({
                    'time': f"{h:02d}:{m:02d}",
                    'price': tick.price,
                    'volume': tick.volume,
                    'amount': tick.trade_amount_yuan,
                    'side': tick.side,
                })
            
            return result
        except Exception as e:
            logger.error(f"eltdx 获取成交明细失败: {e}")
            return []
    
    # ========== 集合竞价 ==========
    
    def get_auction_data(self, code: str) -> Optional[Dict]:
        """
        获取09:25集合竞价快照
        
        Args:
            code: 股票代码
        
        Returns:
            集合竞价数据，无数据返回 None
        """
        try:
            tdx_code = self._to_tdx_code(code)
            
            with self._client_ctx() as client:
                result = client.auctions.series(tdx_code)
            
            if not result or not result.points:
                return None
            
            # 取最后一个 point 作为最终竞价结果
            last_pt = result.points[-1]
            
            return {
                'code': code,
                'date': '',
                'price': last_pt.price or 0,
                'volume': last_pt.matched_volume or 0,
                'amount': (last_pt.price or 0) * (last_pt.matched_volume or 0),
                'has_auction': True,
            }
        except Exception as e:
            logger.error(f"eltdx 获取集合竞价失败: {e}")
            return None
    
    # ========== 股票信息 ==========
    
    def get_stock_profile(self, codes: List[str]) -> List[Dict]:
        """
        获取股票基本信息（批量）
        
        Args:
            codes: 股票代码列表
        
        Returns:
            股票信息列表
        """
        logger.debug(f"[eltdx] get_stock_profile 入参: codes={codes}")
        try:
            tdx_codes = [self._to_tdx_code(c) for c in codes]
            logger.debug(f"[eltdx] 代码转换: {codes} -> {tdx_codes}")
            
            with self._client_ctx() as client:
                logger.debug(f"[eltdx] 调用 client.helpers.stock_profile_table({tdx_codes})")
                profile_table = client.helpers.stock_profile_table(tdx_codes)
            
            logger.debug(f"[eltdx] 返回类型: {type(profile_table)}, count: {profile_table.count}")
            
            # StockProfileTable 需要通过 .rows 访问
            result = []
            for p in profile_table.rows:
                result.append({
                    'code': self._from_tdx_code(p.full_code),
                    'name': p.name or '',
                    'category': p.category or '',
                    'board': p.board or '',
                    'price': p.last_price or 0,
                    'total_shares': p.total_shares or 0,
                    'circulating_shares': p.circulating_shares or 0,
                    'eps': p.eps or 0,
                })
            
            logger.info(f"[eltdx] 股票信息获取成功: {len(result)} 只股票")
            return result
        except Exception as e:
            logger.error(f"[eltdx] 获取股票信息失败: codes={codes}, error={type(e).__name__}: {e}")
            return []
    
    # ========== F10 资料 ==========
    
    def get_company_profile(self, code: str) -> Optional[Dict]:
        """获取公司概况"""
        try:
            tdx_code = self._to_tdx_code(code)
            
            with self._client_ctx() as client:
                f10 = client.f10.company_profile(tdx_code)
            
            if f10 and f10.ok:
                rows = f10.rows
                return rows[0] if rows else None
            return None
        except Exception as e:
            logger.error(f"eltdx 获取公司概况失败: {e}")
            return None
    
    def get_finance_report(self, code: str, 
                           report_type: str = 'zcfzb') -> List[Dict]:
        """
        获取财务报表
        
        Args:
            code: 股票代码
            report_type: 报表类型 (zcfzb资产负债表/lrb利润表/xjllb现金流量表)
        
        Returns:
            财务报表数据
        """
        try:
            tdx_code = self._to_tdx_code(code)
            
            with self._client_ctx() as client:
                f10 = client.f10.finance_report(tdx_code, report_type)
            
            if f10 and f10.ok:
                return list(f10.rows)
            return []
        except Exception as e:
            logger.error(f"eltdx 获取财务报表失败: {e}")
            return []
    
    def get_profit_forecast(self, code: str) -> List[Dict]:
        """获取盈利预测"""
        try:
            tdx_code = self._to_tdx_code(code)
            
            with self._client_ctx() as client:
                f10 = client.f10.profit_forecast(tdx_code)
            
            if f10 and f10.ok:
                return list(f10.rows)
            return []
        except Exception as e:
            logger.error(f"eltdx 获取盈利预测失败: {e}")
            return []
    
    # ========== 题材/概念 ==========
    
    def get_hot_topics(self, code: str) -> List[Dict]:
        """
        获取个股热点题材
        
        Args:
            code: 股票代码
        
        Returns:
            热点题材列表
        """
        try:
            tdx_code = self._to_tdx_code(code)
            
            with self._client_ctx() as client:
                f10 = client.f10.hot_topics(tdx_code)
            
            if f10 and f10.ok:
                return list(f10.rows)
            return []
        except Exception as e:
            logger.error(f"eltdx 获取热点题材失败: {e}")
            return []
    
    def get_stock_topics(self, code: str) -> List[Dict]:
        """
        获取个股所属题材板块
        
        Args:
            code: 股票代码
        
        Returns:
            题材板块列表
        """
        try:
            tdx_code = self._to_tdx_code(code)
            
            with self._client_ctx() as client:
                topics = client.helpers.stock_topics(tdx_code)
            
            return topics if topics else []
        except Exception as e:
            logger.error(f"eltdx 获取个股题材失败: {e}")
            return []
    
    def get_topic_stocks(self, seed_code: str, 
                         topic_name: Optional[str] = None) -> List[Dict]:
        """
        获取题材板块成分股
        
        Args:
            seed_code: 种子股票代码
            topic_name: 题材名称（可选）
        
        Returns:
            成分股列表
        """
        try:
            tdx_code = self._to_tdx_code(seed_code)
            
            with self._client_ctx() as client:
                stocks = client.helpers.topic_stocks(
                    tdx_code,
                    topic_name=topic_name,
                )
            
            return stocks if stocks else []
        except Exception as e:
            logger.error(f"eltdx 获取题材成分股失败: {e}")
            return []
    
    # ========== 估值数据 ==========
    
    def get_valuation(self, code: str) -> List[Dict]:
        """获取估值数据"""
        try:
            tdx_code = self._to_tdx_code(code)
            
            with self._client_ctx() as client:
                f10 = client.f10.valuation(tdx_code)
            
            if f10 and f10.ok:
                return list(f10.rows)
            return []
        except Exception as e:
            logger.error(f"eltdx 获取估值数据失败: {e}")
            return []
    
    # ========== 综合查询 ==========
    
    def get_full_quote(self, code: str) -> Dict:
        """
        获取单只股票完整数据（行情+基本信息+题材）
        
        Args:
            code: 股票代码
        
        Returns:
            综合数据字典
        """
        logger.debug(f"[eltdx] get_full_quote 入参: code={code}")
        result = {
            'code': code,
            'quote': None,
            'profile': None,
            'topics': [],
        }
        
        try:
            tdx_code = self._to_tdx_code(code)
            logger.debug(f"[eltdx] 代码转换: {code} -> {tdx_code}")
            
            with self._client_ctx() as client:
                # 并行获取多类数据
                logger.debug(f"[eltdx] 调用 client.quotes.get_snapshots([{tdx_code}])")
                snapshots = client.quotes.get_snapshots([tdx_code])
                
                logger.debug(f"[eltdx] 调用 client.helpers.stock_profile_table([{tdx_code}])")
                profile_table = client.helpers.stock_profile_table([tdx_code])
                
                logger.debug(f"[eltdx] 调用 client.helpers.stock_topics({tdx_code})")
                topics = client.helpers.stock_topics(tdx_code)
            
            logger.debug(f"[eltdx] 返回快照数: {len(snapshots)}, profile_table.count: {profile_table.count}")
            
            if snapshots:
                s = snapshots[0]
                result['quote'] = {
                    'price': s.last_price,
                    'change': s.change,
                    'change_pct': s.change_pct,
                    'open': s.open_price,
                    'high': s.high_price,
                    'low': s.low_price,
                    'pre_close': s.pre_close_price,
                    'volume': s.total_hand,
                    'amount': s.amount,
                }
            
            # StockProfileTable 需要通过 .rows 访问
            if profile_table.rows:
                p = profile_table.rows[0]
                result['profile'] = {
                    'name': p.name or '',
                    'category': p.category or '',
                    'board': p.board or '',
                    'total_shares': p.total_shares or 0,
                    'circulating_shares': p.circulating_shares or 0,
                    'eps': p.eps or 0,
                }
            
            result['topics'] = topics if topics else []
            
            logger.info(f"[eltdx] 完整行情获取成功: {code}")
            
        except Exception as e:
            logger.error(f"[eltdx] 获取完整行情失败: code={code}, error={type(e).__name__}: {e}")
        
        return result


# 全局单例
eltdx_adapter = EltdxAdapter()
