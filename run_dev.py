#!/usr/bin/env python3
"""
本地开发服务器启动脚本
不使用Docker，直接运行
"""

import sys
import os

# 添加项目根目录到Python路径
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

# 导入并运行应用
from backend.app import app

if __name__ == '__main__':
    # 本地开发模式
    port = int(os.getenv('BACKEND_PORT', '5002'))
    
    print("=" * 60)
    print("🚀 本地开发服务器")
    print("=" * 60)
    print(f"📍 前端: http://localhost:{port}")
    print(f"📍 API: http://localhost:{port}/api")
    print(f"📝 按 Ctrl+C 停止服务")
    print("=" * 60)
    
    app.run(
        host='0.0.0.0',
        port=port,
        debug=True,  # 开发模式，支持热重载
        threaded=True,
        use_reloader=True  # 启用自动重载
    )




