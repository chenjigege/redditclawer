"""
统一配置管理器
负责所有配置的加载、保存、验证和管理
"""

import json
import os
import logging
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class ServerConfig:
    """服务器配置"""
    backend_port: int = 5002
    frontend_port: int = 8004
    host: str = "0.0.0.0"
    debug: bool = False

@dataclass
class DatabaseConfig:
    """数据库配置"""
    path: str = "data/reddit.db"
    backup_enabled: bool = True
    backup_interval_days: int = 7

@dataclass
class LoggingConfig:
    """日志配置"""
    level: str = "INFO"
    file: str = "logs/reddit_crawler.log"
    max_size_mb: int = 10
    backup_count: int = 5

class ConfigManager:
    """统一配置管理器"""
    
    def __init__(self, config_path: str = "config/reddit_config.json"):
        self.config_path = Path(config_path)
        self.config: Dict[str, Any] = {}
        self.server_config = ServerConfig()
        self.database_config = DatabaseConfig()
        self.logging_config = LoggingConfig()
        
        # 从环境变量加载配置
        self._load_from_env()
        
        # 加载配置文件
        self.load_config()
    
    def _load_from_env(self):
        """从环境变量加载配置"""
        # 服务器配置
        if os.getenv('BACKEND_PORT'):
            self.server_config.backend_port = int(os.getenv('BACKEND_PORT'))
        if os.getenv('FRONTEND_PORT'):
            self.server_config.frontend_port = int(os.getenv('FRONTEND_PORT'))
        if os.getenv('HOST'):
            self.server_config.host = os.getenv('HOST')
        if os.getenv('DEBUG'):
            self.server_config.debug = os.getenv('DEBUG').lower() == 'true'
        
        # 数据库配置
        if os.getenv('DATABASE_PATH'):
            self.database_config.path = os.getenv('DATABASE_PATH')
        
        # 日志配置
        if os.getenv('LOG_LEVEL'):
            self.logging_config.level = os.getenv('LOG_LEVEL')
        if os.getenv('LOG_FILE'):
            self.logging_config.file = os.getenv('LOG_FILE')
    
    def load_config(self):
        """加载配置文件"""
        try:
            if self.config_path.exists():
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    self.config = json.load(f)
                logger.info(f"配置文件加载成功: {self.config_path}")
            else:
                logger.warning(f"配置文件不存在: {self.config_path}")
                self.create_default_config()
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            self.create_default_config()
    
    def save_config(self):
        """保存配置到文件"""
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
            logger.info(f"配置已保存到: {self.config_path}")
        except Exception as e:
            logger.error(f"保存配置失败: {e}")
            raise
    
    def create_default_config(self):
        """创建默认配置"""
        self.config = {
            "reddit": {
                "client_id": "",
                "client_secret": "",
                "user_agent": "RedditCrawler/1.0",
                "username": "",
                "password": ""
            },
            "feishu": {
                "webhook_url": "",
                "enabled": True
            },
            "crawler": {
                "default_limit": 100,
                "max_comments": 1000,
                "comment_depth": 10,
                "request_delay": 1.0,
                "retry_attempts": 3,
                "subreddits": []
            },
            "scheduler": {
                "incremental_interval_hours": 1,
                "push_interval_hours": 2,
                "enabled": True,
                "auto_start": False,
                "max_concurrent_tasks": 3,
                "only_weekly_task": False,
                "weekly_task_days": "mon,wed,fri",
                "weekly_task_time": "08:30",
                "weekly_task_subreddit": "xToolOfficial",
                "weekly_task_max_posts": 100,
                "weekly_task_include_comments": True,
                "weekly_task_auto_push": True
            },
            "database": {
                "path": self.database_config.path,
                "backup_enabled": self.database_config.backup_enabled,
                "backup_interval_days": self.database_config.backup_interval_days
            },
            "logging": {
                "level": self.logging_config.level,
                "file": self.logging_config.file,
                "max_size_mb": self.logging_config.max_size_mb,
                "backup_count": self.logging_config.backup_count
            },
            "system": {
                "log_level": self.logging_config.level,
                "data_retention_days": 30,
                "auto_backup": "weekly",
                "max_cache_size": 100
            },
            "push_settings": {
                "push_interval": 5,
                "max_retries": 3,
                "auto_retry_failed": False,
                "push_notifications": False
            }
        }
        self.save_config()
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取配置值"""
        keys = key.split('.')
        value = self.config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value
    
    def set(self, key: str, value: Any):
        """设置配置值"""
        keys = key.split('.')
        config = self.config
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        config[keys[-1]] = value
    
    def get_api_base_url(self) -> str:
        """获取API基础URL"""
        if os.getenv('NODE_ENV') == 'production':
            return os.getenv('API_BASE_URL', 'https://api.reddit-crawler.com')
        else:
            return f"http://localhost:{self.server_config.backend_port}"
    
    def get_frontend_url(self) -> str:
        """获取前端URL"""
        if os.getenv('NODE_ENV') == 'production':
            return os.getenv('FRONTEND_URL', 'https://reddit-crawler.com')
        else:
            return f"http://localhost:{self.server_config.frontend_port}"
    
    def validate_config(self) -> bool:
        """验证配置完整性"""
        required_sections = ['reddit', 'feishu', 'crawler', 'scheduler']
        for section in required_sections:
            if section not in self.config:
                logger.error(f"配置缺少必要部分: {section}")
                return False
        
        # 验证Reddit配置
        reddit_config = self.config.get('reddit', {})
        if not reddit_config.get('client_id') or not reddit_config.get('client_secret'):
            logger.warning("Reddit配置不完整，需要client_id和client_secret")
        
        # 验证Feishu配置
        feishu_config = self.config.get('feishu', {})
        if feishu_config.get('enabled') and not feishu_config.get('webhook_url'):
            logger.warning("Feishu启用但未设置webhook_url")
        
        return True
    
    def get_database_path(self) -> str:
        """获取数据库路径"""
        return self.config.get('database', {}).get('path', self.database_config.path)
    
    def get_log_file_path(self) -> str:
        """获取日志文件路径"""
        return self.config.get('logging', {}).get('file', self.logging_config.file)
    
    def get_server_config(self) -> ServerConfig:
        """获取服务器配置"""
        return self.server_config
    
    def get_database_config(self) -> DatabaseConfig:
        """获取数据库配置"""
        return self.database_config
    
    def get_logging_config(self) -> LoggingConfig:
        """获取日志配置"""
        return self.logging_config

# 全局配置管理器实例
config_manager = ConfigManager()
