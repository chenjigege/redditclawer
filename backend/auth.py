"""
用户认证模块
处理用户登录、注册、会话管理
"""

import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Optional, Dict
from functools import wraps
from flask import request, jsonify
import logging

logger = logging.getLogger(__name__)

# 简单的密码验证（实际项目中应该使用更安全的方式）
def hash_password(password: str) -> str:
    """密码哈希"""
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(password: str, hashed: str) -> bool:
    """验证密码"""
    return hash_password(password) == hashed

def generate_session_token() -> str:
    """生成会话令牌"""
    return secrets.token_urlsafe(32)

def get_session_expiry() -> str:
    """获取会话过期时间（7天）"""
    expiry = datetime.now() + timedelta(days=7)
    return expiry.strftime('%Y-%m-%d %H:%M:%S')

def get_current_user(db) -> Optional[Dict]:
    """从请求中获取当前用户"""
    # 从Cookie或Authorization header获取token
    token = request.cookies.get('session_token')
    if not token:
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header[7:]
    
    if not token:
        return None
    
    # 获取会话信息
    session = db.get_session(token)
    if not session:
        return None
    
    # 更新会话活动时间
    db.update_session_activity(token)
    
    return {
        'user_id': session['user_id'],
        'email': session['email'],
        'session_token': token
    }

def require_auth(db):
    """认证装饰器"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            user = get_current_user(db)
            if not user:
                return jsonify({
                    'success': False,
                    'error': '未登录或会话已过期',
                    'code': 'UNAUTHORIZED'
                }), 401
            
            # 将用户信息传递给路由函数
            return f(user=user, *args, **kwargs)
        
        return decorated_function
    return decorator

class AuthManager:
    """认证管理器"""
    
    def __init__(self, db):
        self.db = db
    
    def register(self, email: str, password: str) -> Dict:
        """注册新用户"""
        try:
            # 验证邮箱格式
            if not email or '@' not in email:
                return {
                    'success': False,
                    'error': '邮箱格式不正确'
                }
            
            # 验证密码
            if not password:
                return {
                    'success': False,
                    'error': '密码不能为空'
                }
            
            # 检查用户是否已存在
            existing_user = self.db.get_user_by_email(email)
            if existing_user:
                return {
                    'success': False,
                    'error': '该邮箱已被注册'
                }
            
            # 创建用户
            hashed_password = hash_password(password)
            user_id = self.db.create_user(email, hashed_password)
            
            if not user_id:
                return {
                    'success': False,
                    'error': '创建用户失败'
                }
            
            logger.info(f"用户注册成功: {email}")
            
            return {
                'success': True,
                'user_id': user_id,
                'email': email
            }
            
        except Exception as e:
            logger.error(f"注册失败: {e}")
            return {
                'success': False,
                'error': f'注册失败: {str(e)}'
            }
    
    def login(self, email: str, password: str) -> Dict:
        """用户登录"""
        try:
            # 获取用户
            user = self.db.get_user_by_email(email)
            if not user:
                return {
                    'success': False,
                    'error': '邮箱或密码错误'
                }
            
            # 验证密码
            if not verify_password(password, user['password']):
                return {
                    'success': False,
                    'error': '邮箱或密码错误'
                }
            
            # 检查用户是否激活
            if not user['is_active']:
                return {
                    'success': False,
                    'error': '账号已被禁用'
                }
            
            # 生成会话令牌
            session_token = generate_session_token()
            expires_at = get_session_expiry()
            
            # 创建会话
            if not self.db.create_session(user['id'], session_token, expires_at):
                return {
                    'success': False,
                    'error': '创建会话失败'
                }
            
            # 更新最后登录时间
            self.db.update_last_login(user['id'])
            
            logger.info(f"用户登录成功: {email}")
            
            return {
                'success': True,
                'user_id': user['id'],
                'email': user['email'],
                'session_token': session_token,
                'expires_at': expires_at
            }
            
        except Exception as e:
            logger.error(f"登录失败: {e}")
            return {
                'success': False,
                'error': f'登录失败: {str(e)}'
            }
    
    def logout(self, session_token: str) -> Dict:
        """用户登出"""
        try:
            success = self.db.delete_session(session_token)
            if success:
                logger.info("用户登出成功")
                return {
                    'success': True,
                    'message': '登出成功'
                }
            else:
                return {
                    'success': False,
                    'error': '登出失败'
                }
        except Exception as e:
            logger.error(f"登出失败: {e}")
            return {
                'success': False,
                'error': f'登出失败: {str(e)}'
            }
    
    def verify_session(self, session_token: str) -> Dict:
        """验证会话"""
        try:
            session = self.db.get_session(session_token)
            if session:
                self.db.update_session_activity(session_token)
                return {
                    'success': True,
                    'user_id': session['user_id'],
                    'email': session['email']
                }
            else:
                return {
                    'success': False,
                    'error': '会话无效或已过期'
                }
        except Exception as e:
            logger.error(f"验证会话失败: {e}")
            return {
                'success': False,
                'error': f'验证会话失败: {str(e)}'
            }
    
    def clean_expired_sessions(self):
        """清理过期会话"""
        try:
            self.db.clean_expired_sessions()
        except Exception as e:
            logger.error(f"清理过期会话失败: {e}")




