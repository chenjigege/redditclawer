#!/bin/bash
# 重启Reddit爬虫服务脚本

echo "🔄 重启Reddit爬虫服务..."

# 停止现有服务
echo "停止现有服务..."
pkill -f "python.*app.py" 2>/dev/null || true
sleep 3

# 启动新服务
echo "启动新服务..."
cd /Users/ithpnb04254/Downloads/cursor/reddit-crawler
/Library/Frameworks/Python.framework/Versions/3.12/bin/python3 backend/app.py &

# 等待服务启动
echo "等待服务启动..."
sleep 5

# 检查服务状态
echo "检查服务状态..."
if curl -s http://localhost:5002/api/health > /dev/null; then
    echo "✅ 服务启动成功"
    echo "🌐 前端地址: http://localhost:8004"
    echo "🔧 后端API: http://localhost:5002/api"
else
    echo "❌ 服务启动失败"
    exit 1
fi

echo ""
echo "💡 如果搜索仍然超时，请尝试："
echo "   1. 禁用系统代理设置"
echo "   2. 使用VPN或更换网络"
echo "   3. 检查防火墙设置"

