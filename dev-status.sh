#!/bin/bash
# 查看本地开发服务器状态

echo "📊 本地开发服务器状态"
echo "================================"
echo ""

# 检查进程
if pgrep -f "run_dev.py" > /dev/null; then
    PID=$(pgrep -f "run_dev.py" | head -1)
    echo "✅ 服务器运行中 (PID: $PID)"
else
    echo "❌ 服务器未运行"
    exit 1
fi

echo ""

# 检查API健康状态
echo "🔍 API健康检查:"
if curl -s http://localhost:5002/api/health > /dev/null; then
    curl -s http://localhost:5002/api/health | python3 -m json.tool
else
    echo "❌ API无响应"
    exit 1
fi

echo ""
echo "================================"
echo "📍 访问地址: http://localhost:5002"
echo "📝 查看日志: tail -f logs/dev.log"
echo "🛑 停止服务: ./dev-stop.sh"

