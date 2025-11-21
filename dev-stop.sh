#!/bin/bash
# 停止本地开发服务器

echo "🛑 停止本地开发服务器"
echo "================================"

# 查找并停止run_dev.py进程
if pkill -f "run_dev.py"; then
    echo "✅ 开发服务器已停止"
else
    echo "⚠️  没有运行中的开发服务器"
fi

# 显示状态
sleep 1
if pgrep -f "run_dev.py" > /dev/null; then
    echo "❌ 服务器仍在运行"
    exit 1
else
    echo "✅ 服务器已完全停止"
fi

