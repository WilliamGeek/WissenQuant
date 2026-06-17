"""后端缓存层

使用内存缓存（LRU + TTL）加速高频数据查询，降低数据源调用压力。
适用于：行情数据、市场数据、龙虎榜等时效性要求不高的接口。
"""

import time
import logging
import threading
from typing import Any, Optional, Callable, Dict, Tuple
from collections import OrderedDict

logger = logging.getLogger(__name__)


class CacheItem:
    """缓存条目"""
    __slots__ = ('value', 'expire_at', 'hits', 'created_at')

    def __init__(self, value: Any, ttl: int):
        self.value = value
        self.expire_at = time.time() + ttl
        self.created_at = time.time()
        self.hits = 0

    @property
    def is_expired(self) -> bool:
        return time.time() > self.expire_at


class LRUCache:
    """LRU + TTL 内存缓存"""

    def __init__(self, max_size: int = 512):
        self._cache: OrderedDict[str, CacheItem] = OrderedDict()
        self._max_size = max_size
        self._lock = threading.Lock()
        self._hit_count = 0
        self._miss_count = 0

    def get(self, key: str) -> Optional[Any]:
        """获取缓存"""
        with self._lock:
            item = self._cache.get(key)
            if item is None:
                self._miss_count += 1
                return None
            if item.is_expired:
                del self._cache[key]
                self._miss_count += 1
                return None
            # LRU: 移到末尾
            self._cache.move_to_end(key)
            item.hits += 1
            self._hit_count += 1
            return item.value

    def put(self, key: str, value: Any, ttl: int = 300) -> None:
        """设置缓存"""
        with self._lock:
            if key in self._cache:
                self._cache.move_to_end(key)
                self._cache[key] = CacheItem(value, ttl)
            else:
                if len(self._cache) >= self._max_size:
                    # 删除最久未使用的
                    self._cache.popitem(last=False)
                self._cache[key] = CacheItem(value, ttl)

    def delete(self, key: str) -> bool:
        """删除缓存"""
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                return True
            return False

    def clear(self) -> None:
        """清空缓存"""
        with self._lock:
            self._cache.clear()
            self._hit_count = 0
            self._miss_count = 0

    def invalidate_prefix(self, prefix: str) -> int:
        """清除指定前缀的缓存"""
        with self._lock:
            keys_to_delete = [k for k in self._cache if k.startswith(prefix)]
            for k in keys_to_delete:
                del self._cache[k]
            return len(keys_to_delete)

    @property
    def size(self) -> int:
        return len(self._cache)

    @property
    def stats(self) -> Dict[str, Any]:
        total = self._hit_count + self._miss_count
        return {
            "size": self.size,
            "max_size": self._max_size,
            "hit_count": self._hit_count,
            "miss_count": self._miss_count,
            "hit_rate": f"{self._hit_count / total * 100:.1f}%" if total > 0 else "0%",
        }

    def cached(self, key_prefix: str = "", ttl: int = 300):
        """缓存装饰器 - 用于同步函数（方法形式）
        
        Args:
            key_prefix: 缓存key前缀
            ttl: 过期时间（秒）
        """
        return cached(self, key_prefix, ttl)


# 全局缓存实例
# market_cache: 市场数据缓存（TTL 60s）
# quote_cache: 行情数据缓存（TTL 10s）
# data_cache: 通用数据缓存（TTL 300s）
market_cache = LRUCache(max_size=128)
quote_cache = LRUCache(max_size=512)
data_cache = LRUCache(max_size=256)


def cached(cache: LRUCache, key_prefix: str, ttl: int = 300):
    """缓存装饰器 - 用于同步函数
    
    Args:
        cache: 缓存实例
        key_prefix: 缓存key前缀
        ttl: 过期时间（秒）
    """
    def decorator(func: Callable) -> Callable:
        def wrapper(*args, **kwargs) -> Any:
            # 构建缓存key
            key_parts = [key_prefix, func.__name__]
            key_parts.extend(str(a) for a in args)
            key_parts.extend(f"{k}={v}" for k, v in sorted(kwargs.items()))
            cache_key = ":".join(key_parts)

            # 先查缓存
            result = cache.get(cache_key)
            if result is not None:
                return result

            # 执行函数
            result = func(*args, **kwargs)
            cache.put(cache_key, result, ttl)
            return result
        return wrapper
    return decorator


def get_cache_stats() -> Dict[str, Any]:
    """获取所有缓存统计"""
    return {
        "market": market_cache.stats,
        "quote": quote_cache.stats,
        "data": data_cache.stats,
    }
