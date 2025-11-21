#!/bin/bash

# 服务启动和初始化脚本
echo "🚀 启动Reddit爬虫服务..."

# 1. 停止现有容器
echo "🛑 停止现有容器..."
docker-compose down

# 2. 启动服务
echo "🚀 启动服务..."
docker-compose up -d

# 3. 等待服务启动
echo "⏳ 等待服务启动..."
sleep 15

# 4. 检查服务健康状态
echo "🔍 检查服务健康状态..."
for i in {1..5}; do
    if curl -f http://localhost:5002/api/health > /dev/null 2>&1; then
        echo "✅ 服务健康检查通过"
        break
    else
        echo "⏳ 等待服务启动... ($i/5)"
        sleep 5
    fi
done

# 5. 强制重新初始化服务
echo "🔄 强制重新初始化服务..."
curl -X POST http://localhost:5002/api/services/reinit \
  -H "Content-Type: application/json" \
  -d '{}' > /dev/null 2>&1

# 6. 再次检查服务状态
echo "🔍 最终服务状态检查..."
curl -s http://localhost:5002/api/health | python3 -m json.tool

# 7. 测试Reddit API连接
echo "🧪 测试Reddit API连接..."
curl -s http://localhost:5002/api/test/reddit | python3 -m json.tool

echo "✅ 服务启动完成！"
echo "🌐 访问地址: http://$(curl -s ifconfig.me):5002"





