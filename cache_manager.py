#!/usr/bin/env python3
"""
缓存管理器 - 支持内存缓存和Redis缓存
"""

import json
import time
from typing import Any, Optional
from functools import wraps
import hashlib
from logger_config import get_logger

logger = get_logger(__name__)


class CacheManager:
    """缓存管理器（内存实现，可扩展到Redis）"""
    
    def __init__(self, default_ttl: int = 3600):
        self.cache = {}
        self.default_ttl = default_ttl
        self.stats = {
            'hits': 0,
            'misses': 0,
            'sets': 0
        }
    
    def _make_key(self, key: str) -> str:
        """生成缓存键"""
        return f"cache:{key}"
    
    def get(self, key: str) -> Optional[Any]:
        """获取缓存"""
        cache_key = self._make_key(key)
        
        if cache_key in self.cache:
            value, expire_at = self.cache[cache_key]
            
            # 检查是否过期
            if expire_at is None or time.time() < expire_at:
                self.stats['hits'] += 1
                logger.debug(f"缓存命中: {key}")
                return value
            else:
                # 已过期，删除
                del self.cache[cache_key]
        
        self.stats['misses'] += 1
        logger.debug(f"缓存未命中: {key}")
        return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """设置缓存"""
        cache_key = self._make_key(key)
        ttl = ttl or self.default_ttl
        expire_at = time.time() + ttl if ttl > 0 else None
        
        self.cache[cache_key] = (value, expire_at)
        self.stats['sets'] += 1
        logger.debug(f"设置缓存: {key} (TTL: {ttl}s)")
        return True
    
    def delete(self, key: str) -> bool:
        """删除缓存"""
        cache_key = self._make_key(key)
        if cache_key in self.cache:
            del self.cache[cache_key]
            logger.debug(f"删除缓存: {key}")
            return True
        return False
    
    def clear(self) -> int:
        """清空所有缓存"""
        count = len(self.cache)
        self.cache.clear()
        logger.info(f"清空缓存: {count}个键")
        return count
    
    def get_stats(self) -> dict:
        """获取统计信息"""
        total_requests = self.stats['hits'] + self.stats['misses']
        hit_rate = (self.stats['hits'] / total_requests * 100) if total_requests > 0 else 0
        
        return {
            'hits': self.stats['hits'],
            'misses': self.stats['misses'],
            'sets': self.stats['sets'],
            'total_requests': total_requests,
            'hit_rate': f"{hit_rate:.2f}%",
            'cache_size': len(self.cache)
        }


# 全局缓存实例
_cache_manager = None


def get_cache_manager() -> CacheManager:
    """获取全局缓存管理器"""
    global _cache_manager
    if _cache_manager is None:
        _cache_manager = CacheManager()
    return _cache_manager


def cached(ttl: int = 3600, key_prefix: str = ''):
    """缓存装饰器"""
    
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # 生成缓存键
            cache_key = f"{key_prefix}:{func.__name__}"
            
            # 添加参数到键
            if args:
                args_str = ':'.join(str(arg) for arg in args)
                cache_key += f":{args_str}"
            if kwargs:
                kwargs_str = ':'.join(f"{k}={v}" for k, v in sorted(kwargs.items()))
                cache_key += f":{kwargs_str}"
            
            # 对长键进行哈希
            if len(cache_key) > 200:
                cache_key = hashlib.md5(cache_key.encode()).hexdigest()
            
            # 尝试从缓存获取
            cache = get_cache_manager()
            cached_value = cache.get(cache_key)
            
            if cached_value is not None:
                return cached_value
            
            # 执行函数
            result = func(*args, **kwargs)
            
            # 存入缓存
            cache.set(cache_key, result, ttl)
            
            return result
        
        return wrapper
    return decorator


# Redis缓存实现（可选）
try:
    import redis
    
    class RedisCacheManager(CacheManager):
        """Redis缓存管理器"""
        
        def __init__(self, host='localhost', port=6379, db=0, default_ttl=3600):
            super().__init__(default_ttl)
            try:
                self.redis = redis.Redis(host=host, port=port, db=db, decode_responses=True)
                self.redis.ping()
                self.enabled = True
                logger.info(f"Redis缓存已连接: {host}:{port}")
            except Exception as e:
                logger.warning(f"Redis连接失败，使用内存缓存: {e}")
                self.enabled = False
        
        def get(self, key: str) -> Optional[Any]:
            """从Redis获取"""
            if not self.enabled:
                return super().get(key)
            
            try:
                cache_key = self._make_key(key)
                value = self.redis.get(cache_key)
                
                if value:
                    self.stats['hits'] += 1
                    return json.loads(value)
                else:
                    self.stats['misses'] += 1
                    return None
                    
            except Exception as e:
                logger.error(f"Redis获取失败: {e}")
                return None
        
        def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
            """设置到Redis"""
            if not self.enabled:
                return super().set(key, value, ttl)
            
            try:
                cache_key = self._make_key(key)
                ttl = ttl or self.default_ttl
                
                self.redis.setex(
                    cache_key,
                    ttl,
                    json.dumps(value, ensure_ascii=False)
                )
                
                self.stats['sets'] += 1
                return True
                
            except Exception as e:
                logger.error(f"Redis设置失败: {e}")
                return False
        
        def delete(self, key: str) -> bool:
            """从Redis删除"""
            if not self.enabled:
                return super().delete(key)
            
            try:
                cache_key = self._make_key(key)
                return self.redis.delete(cache_key) > 0
            except Exception as e:
                logger.error(f"Redis删除失败: {e}")
                return False
        
        def clear(self) -> int:
            """清空Redis缓存（仅限当前命名空间）"""
            if not self.enabled:
                return super().clear()
            
            try:
                pattern = "cache:*"
                keys = self.redis.keys(pattern)
                if keys:
                    return self.redis.delete(*keys)
                return 0
            except Exception as e:
                logger.error(f"Redis清空失败: {e}")
                return 0

except ImportError:
    logger.info("redis模块未安装，仅使用内存缓存")
    RedisCacheManager = None
