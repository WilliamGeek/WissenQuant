"""
eltdx 数据服务层
封装 eltdx_adapter，提供业务逻辑和缓存管理
"""
import logging
from typing import List, Dict, Optional
from datetime import datetime, timedelta

from app.bridge.eltdx_adapter import eltdx_adapter, EltdxAdapter
from app.utils.cache import market_cache, quote_cache

logger = logging.getLogger(__name__)


class EltdxService:
    """eltdx 数据服务"""
    
    def __init__(self):
        self.adapter: EltdxAdapter = eltdx_adapter
    
    # ========== 实时行情 ==========
    
    def get_realtime_quote(self, codes: List[str]) -> List[Dict]:
        """
        获取实时行情（带缓存）
        
        Args:
            codes: 股票代码列表
        
        Returns:
            行情数据列表
        """
        # 生成缓存键
        cache_key = f"eltdx_quote:{','.join(sorted(codes))}"
        
        # 检查缓存（10秒TTL）
        cached = quote_cache.get(cache_key)
        if cached is not None:
            return cached
        
        # 获取数据
        data = self.adapter.get_realtime_quote(codes)
        
        if data:
            quote_cache.put(cache_key, data, ttl=10)
        
        return data
    
    def get_depth(self, codes: List[str]) -> List[Dict]:
        """获取五档盘口（带缓存）"""
        cache_key = f"eltdx_depth:{','.join(sorted(codes))}"
        
        cached = quote_cache.get(cache_key)
        if cached is not None:
            return cached
        
        data = self.adapter.get_depth(codes)
        
        if data:
            quote_cache.put(cache_key, data, ttl=5)  # 盘口数据更新频繁，5秒TTL
        
        return data
    
    # ========== K线数据 ==========
    
    def get_kline(self, code: str, count: int = 365, period: str = 'day',
                  adjust: Optional[str] = 'qfq') -> List[Dict]:
        """
        获取K线数据（带缓存）
        
        Args:
            code: 股票代码
            count: 数量
            period: 周期
            adjust: 复权类型
        
        Returns:
            K线数据列表
        """
        # 生成缓存键
        cache_key = f"eltdx_kline:{code}:{count}:{period}:{adjust}"
        
        # 检查缓存（日K 300秒，分钟K 60秒）
        ttl = 300 if period in ('day', 'week', 'month') else 60
        cached = market_cache.get(cache_key)
        if cached is not None:
            return cached
        
        # 获取数据
        data = self.adapter.get_kline(code, count, period, adjust)
        
        if data:
            market_cache.put(cache_key, data, ttl=ttl)
        
        return data
    
    def get_all_kline(self, code: str, period: str = 'day',
                      adjust: Optional[str] = 'qfq') -> List[Dict]:
        """获取全部K线（带缓存）"""
        cache_key = f"eltdx_all_kline:{code}:{period}:{adjust}"
        
        cached = market_cache.get(cache_key)
        if cached is not None:
            return cached
        
        data = self.adapter.get_all_kline(code, period, adjust)
        
        if data:
            market_cache.put(cache_key, data, ttl=3600)  # 全量K线缓存1小时
        
        return data
    
    # ========== 分时数据 ==========
    
    def get_today_minutes(self, code: str) -> List[Dict]:
        """获取当日分时（带缓存）"""
        cache_key = f"eltdx_minutes:{code}:{datetime.now().strftime('%Y%m%d')}"
        
        cached = quote_cache.get(cache_key)
        if cached is not None:
            return cached
        
        data = self.adapter.get_today_minutes(code)
        
        if data:
            quote_cache.put(cache_key, data, ttl=30)  # 分时数据30秒TTL
        
        return data
    
    def get_history_minutes(self, code: str, trading_date: str) -> List[Dict]:
        """获取历史分时（带缓存）"""
        cache_key = f"eltdx_hist_min:{code}:{trading_date}"
        
        cached = market_cache.get(cache_key)
        if cached is not None:
            return cached
        
        data = self.adapter.get_history_minutes(code, trading_date)
        
        if data:
            market_cache.put(cache_key, data, ttl=86400)  # 历史数据缓存1天
        
        return data
    
    # ========== 成交明细 ==========
    
    def get_today_trades(self, code: str, start: int = 0, 
                         count: int = 1800) -> List[Dict]:
        """获取当日成交明细（带缓存）"""
        cache_key = f"eltdx_trades:{code}:{start}:{count}"
        
        cached = quote_cache.get(cache_key)
        if cached is not None:
            return cached
        
        data = self.adapter.get_today_trades(code, start, count)
        
        if data:
            quote_cache.put(cache_key, data, ttl=10)  # 成交明细10秒TTL
        
        return data
    
    # ========== 集合竞价 ==========
    
    def get_auction_data(self, code: str) -> Optional[Dict]:
        """获取集合竞价（带缓存）"""
        cache_key = f"eltdx_auction:{code}:{datetime.now().strftime('%Y%m%d')}"
        
        cached = quote_cache.get(cache_key)
        if cached is not None:
            return cached
        
        data = self.adapter.get_auction_data(code)
        
        if data:
            quote_cache.put(cache_key, data, ttl=300)  # 集合竞价缓存5分钟
        
        return data
    
    # ========== 股票信息 ==========
    
    def get_stock_profile(self, codes: List[str]) -> List[Dict]:
        """获取股票基本信息（带缓存）"""
        cache_key = f"eltdx_profile:{','.join(sorted(codes))}"
        
        cached = market_cache.get(cache_key)
        if cached is not None:
            return cached
        
        data = self.adapter.get_stock_profile(codes)
        
        if data:
            market_cache.put(cache_key, data, ttl=3600)  # 基本信息缓存1小时
        
        return data
    
    # ========== F10 资料 ==========
    
    def get_company_profile(self, code: str) -> Optional[Dict]:
        """获取公司概况（带缓存）"""
        cache_key = f"eltdx_company:{code}"
        
        cached = market_cache.get(cache_key)
        if cached is not None:
            return cached
        
        data = self.adapter.get_company_profile(code)
        
        if data:
            market_cache.put(cache_key, data, ttl=86400)  # 公司概况缓存1天
        
        return data
    
    def get_finance_report(self, code: str, 
                           report_type: str = 'zcfzb') -> List[Dict]:
        """获取财务报表（带缓存）"""
        cache_key = f"eltdx_finance:{code}:{report_type}"
        
        cached = market_cache.get(cache_key)
        if cached is not None:
            return cached
        
        data = self.adapter.get_finance_report(code, report_type)
        
        if data:
            market_cache.put(cache_key, data, ttl=86400)  # 财务数据缓存1天
        
        return data
    
    def get_profit_forecast(self, code: str) -> List[Dict]:
        """获取盈利预测（带缓存）"""
        cache_key = f"eltdx_forecast:{code}"
        
        cached = market_cache.get(cache_key)
        if cached is not None:
            return cached
        
        data = self.adapter.get_profit_forecast(code)
        
        if data:
            market_cache.put(cache_key, data, ttl=3600)  # 盈利预测缓存1小时
        
        return data
    
    # ========== 题材/概念 ==========
    
    def get_hot_topics(self, code: str) -> List[Dict]:
        """获取热点题材（带缓存）"""
        cache_key = f"eltdx_topics:{code}"
        
        cached = market_cache.get(cache_key)
        if cached is not None:
            return cached
        
        data = self.adapter.get_hot_topics(code)
        
        if data:
            market_cache.put(cache_key, data, ttl=3600)  # 题材数据缓存1小时
        
        return data
    
    def get_stock_topics(self, code: str) -> List[Dict]:
        """获取个股所属题材（带缓存）"""
        cache_key = f"eltdx_stock_topics:{code}"
        
        cached = market_cache.get(cache_key)
        if cached is not None:
            return cached
        
        data = self.adapter.get_stock_topics(code)
        
        if data:
            market_cache.put(cache_key, data, ttl=3600)
        
        return data
    
    def get_topic_stocks(self, seed_code: str, 
                         topic_name: Optional[str] = None) -> List[Dict]:
        """获取题材成分股（带缓存）"""
        topic_key = topic_name or 'default'
        cache_key = f"eltdx_topic_stocks:{seed_code}:{topic_key}"
        
        cached = market_cache.get(cache_key)
        if cached is not None:
            return cached
        
        data = self.adapter.get_topic_stocks(seed_code, topic_name)
        
        if data:
            market_cache.put(cache_key, data, ttl=3600)
        
        return data
    
    # ========== 估值数据 ==========
    
    def get_valuation(self, code: str) -> List[Dict]:
        """获取估值数据（带缓存）"""
        cache_key = f"eltdx_valuation:{code}"
        
        cached = market_cache.get(cache_key)
        if cached is not None:
            return cached
        
        data = self.adapter.get_valuation(code)
        
        if data:
            market_cache.put(cache_key, data, ttl=300)  # 估值数据缓存5分钟
        
        return data
    
    # ========== 综合查询 ==========
    
    def get_full_quote(self, code: str) -> Dict:
        """获取完整行情（带缓存）"""
        cache_key = f"eltdx_full:{code}"
        
        cached = quote_cache.get(cache_key)
        if cached is not None:
            return cached
        
        data = self.adapter.get_full_quote(code)
        
        if data and data.get('quote'):
            quote_cache.put(cache_key, data, ttl=10)
        
        return data
    
    # ========== 健康检查 ==========
    
    def health_check(self) -> Dict:
        """检查 eltdx 服务状态"""
        try:
            # 尝试获取一个简单数据来验证连接
            test_data = self.adapter.get_realtime_quote(['000001'])
            return {
                'status': 'healthy' if test_data else 'degraded',
                'message': 'eltdx 服务正常' if test_data else 'eltdx 连接异常',
                'timestamp': datetime.now().isoformat(),
            }
        except Exception as e:
            return {
                'status': 'unhealthy',
                'message': f'eltdx 服务异常: {str(e)}',
                'timestamp': datetime.now().isoformat(),
            }


# 全局单例
eltdx_service = EltdxService()
