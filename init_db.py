#!/usr/bin/env python3
"""初始化数据库"""

import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.database import db

def main():
    print("🔧 开始初始化数据库...")
    
    try:
        # 初始化数据库（会创建所有表）
        db.init_database()
        print("✅ 数据库初始化成功！")
        print("\n已创建以下表:")
        print("  - users (用户表)")
        print("  - user_sessions (用户会话表)")
        print("  - user_configs (用户配置表)")
        print("  - posts (帖子表)")
        print("  - comments (评论表)")
        print("  - crawl_history (爬取历史表)")
        print("  - push_logs (推送日志表)")
        print("  - scheduled_tasks (定时任务表)")
        
    except Exception as e:
        print(f"❌ 数据库初始化失败: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()




