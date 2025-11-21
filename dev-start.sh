#!/bin/bash
# 启动本地开发服务器

echo "🚀 启动本地开发环境"
echo "================================"

# 停止现有的开发服务器
echo "🛑 停止现有服务..."
pkill -f "run_dev.py" 2>/dev/null || true

# 停止Docker服务（避免端口冲突）
echo "🐳 停止Docker服务（避免端口冲突）..."
docker-compose -f docker-compose.alice.yml down 2>/dev/null || true

# 确保必要的目录存在
mkdir -p logs data exports backend/config backend/data

# 启动开发服务器
echo "🚀 启动开发服务器..."
cd "$(dirname "$0")"
nohup python3 run_dev.py > logs/dev.log 2>&1 &
DEV_PID=$!

echo "⏳ 等待服务启动..."
sleep 6

# 验证服务
echo ""
echo "🔍 验证服务状态..."
if curl -s http://localhost:5002/api/health > /dev/null; then
    echo "✅ 本地开发服务器启动成功！"
    echo ""
    echo "📍 访问地址:"
    echo "   前端: http://localhost:5002"
    echo "   API:  http://localhost:5002/api"
    echo ""
    echo "📝 查看日志: tail -f logs/dev.log"
    echo "🛑 停止服务: ./dev-stop.sh"
    echo "🔄 重启服务: ./dev-restart.sh"
    echo ""
else
    echo "❌ 服务启动失败，请查看日志: tail -f logs/dev.log"
    exit 1
fi

