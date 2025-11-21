#!/bin/bash

# 多用户配置管理脚本
echo "🔧 设置多用户配置管理..."

# 创建用户配置目录结构
mkdir -p config/users
mkdir -p data/users
mkdir -p logs/users

# 创建默认用户配置模板
cat > config/users/default.json << 'EOF'
{
  "user_id": "default",
  "user_name": "默认用户",
  "reddit": {
    "client_id": "",
    "client_secret": "",
    "user_agent": ""
  },
  "feishu": {
    "webhook_url": "",
    "enabled": false
  },
  "crawler": {
    "subreddits": [],
    "request_delay": 1.0,
    "max_retries": 3
  },
  "scheduler": {
    "enabled": false,
    "auto_start": false
  }
}
EOF

# 创建用户管理API端点
cat > backend/user_manager.py << 'EOF'
import os
import json
from typing import Dict, List, Optional
from flask import request, jsonify
import logging

logger = logging.getLogger(__name__)

class UserManager:
    def __init__(self, config_dir: str = "config/users", data_dir: str = "data/users"):
        self.config_dir = config_dir
        self.data_dir = data_dir
        self.ensure_directories()
    
    def ensure_directories(self):
        """确保目录存在"""
        os.makedirs(self.config_dir, exist_ok=True)
        os.makedirs(self.data_dir, exist_ok=True)
    
    def create_user(self, user_id: str, user_name: str, config: Dict) -> bool:
        """创建新用户"""
        try:
            user_config = {
                "user_id": user_id,
                "user_name": user_name,
                "created_at": datetime.now().isoformat(),
                **config
            }
            
            config_path = os.path.join(self.config_dir, f"{user_id}.json")
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(user_config, f, indent=2, ensure_ascii=False)
            
            # 创建用户数据目录
            user_data_dir = os.path.join(self.data_dir, user_id)
            os.makedirs(user_data_dir, exist_ok=True)
            
            logger.info(f"用户 {user_id} 创建成功")
            return True
        except Exception as e:
            logger.error(f"创建用户失败: {e}")
            return False
    
    def get_user_config(self, user_id: str) -> Optional[Dict]:
        """获取用户配置"""
        try:
            config_path = os.path.join(self.config_dir, f"{user_id}.json")
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            return None
        except Exception as e:
            logger.error(f"获取用户配置失败: {e}")
            return None
    
    def update_user_config(self, user_id: str, config: Dict) -> bool:
        """更新用户配置"""
        try:
            config_path = os.path.join(self.config_dir, f"{user_id}.json")
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    user_config = json.load(f)
                
                user_config.update(config)
                user_config["updated_at"] = datetime.now().isoformat()
                
                with open(config_path, 'w', encoding='utf-8') as f:
                    json.dump(user_config, f, indent=2, ensure_ascii=False)
                
                logger.info(f"用户 {user_id} 配置更新成功")
                return True
            return False
        except Exception as e:
            logger.error(f"更新用户配置失败: {e}")
            return False
    
    def list_users(self) -> List[Dict]:
        """列出所有用户"""
        try:
            users = []
            for filename in os.listdir(self.config_dir):
                if filename.endswith('.json'):
                    user_id = filename[:-5]
                    config = self.get_user_config(user_id)
                    if config:
                        users.append({
                            "user_id": user_id,
                            "user_name": config.get("user_name", ""),
                            "created_at": config.get("created_at", ""),
                            "updated_at": config.get("updated_at", "")
                        })
            return users
        except Exception as e:
            logger.error(f"列出用户失败: {e}")
            return []
    
    def delete_user(self, user_id: str) -> bool:
        """删除用户"""
        try:
            config_path = os.path.join(self.config_dir, f"{user_id}.json")
            if os.path.exists(config_path):
                os.remove(config_path)
            
            # 删除用户数据目录
            user_data_dir = os.path.join(self.data_dir, user_id)
            if os.path.exists(user_data_dir):
                import shutil
                shutil.rmtree(user_data_dir)
            
            logger.info(f"用户 {user_id} 删除成功")
            return True
        except Exception as e:
            logger.error(f"删除用户失败: {e}")
            return False

# 全局用户管理器实例
user_manager = UserManager()
EOF

echo "✅ 多用户配置管理设置完成！"





