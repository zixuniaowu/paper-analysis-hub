#!/usr/bin/env python3
"""
认证中间件 - API密钥认证
"""

import hashlib
import secrets
import os
from functools import wraps
from flask import request, jsonify
from database import DatabaseManager
import logging

logger = logging.getLogger(__name__)


class AuthManager:
    """认证管理器"""
    
    def __init__(self, db: DatabaseManager):
        self.db = db
        self.master_key = os.getenv('MASTER_API_KEY', '')
    
    @staticmethod
    def generate_api_key() -> str:
        """生成新的API密钥"""
        return secrets.token_urlsafe(32)
    
    @staticmethod
    def hash_key(api_key: str) -> str:
        """对API密钥进行哈希"""
        return hashlib.sha256(api_key.encode()).hexdigest()
    
    def create_api_key(self, name: str = '') -> str:
        """创建新的API密钥"""
        api_key = self.generate_api_key()
        key_hash = self.hash_key(api_key)
        
        if self.db.create_api_key(key_hash, name):
            logger.info(f"创建API密钥成功: {name}")
            return api_key
        
        logger.error(f"创建API密钥失败: {name}")
        return ''
    
    def validate_key(self, api_key: str) -> bool:
        """验证API密钥"""
        if not api_key:
            return False
        
        # 检查主密钥
        if self.master_key and api_key == self.master_key:
            return True
        
        # 检查数据库中的密钥
        key_hash = self.hash_key(api_key)
        return self.db.validate_api_key(key_hash)


def require_api_key(auth_manager: AuthManager):
    """API密钥认证装饰器"""
    
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # 从环境变量检查是否启用认证
            if os.getenv('DISABLE_AUTH', 'false').lower() == 'true':
                return f(*args, **kwargs)
            
            # 从请求头获取API密钥
            api_key = request.headers.get('X-API-Key')
            
            # 也支持从查询参数获取（不推荐，但方便测试）
            if not api_key:
                api_key = request.args.get('api_key')
            
            if not api_key:
                return jsonify({
                    'error': 'Missing API key',
                    'message': 'Please provide API key in X-API-Key header or api_key parameter'
                }), 401
            
            if not auth_manager.validate_key(api_key):
                return jsonify({
                    'error': 'Invalid API key',
                    'message': 'The provided API key is invalid or inactive'
                }), 403
            
            return f(*args, **kwargs)
        
        return decorated_function
    return decorator


# 可选：基于角色的访问控制（扩展）
class Role:
    ADMIN = 'admin'
    USER = 'user'
    READONLY = 'readonly'
