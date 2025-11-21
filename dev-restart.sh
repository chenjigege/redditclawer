#!/bin/bash
# 重启本地开发服务器

echo "🔄 重启本地开发服务器"
echo "================================"

# 停止服务
./dev-stop.sh

# 等待一下
sleep 2

# 启动服务
./dev-start.sh




