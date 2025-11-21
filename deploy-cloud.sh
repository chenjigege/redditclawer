#!/bin/bash

# 云服务器部署和诊断脚本
echo "🚀 开始云服务器部署和诊断..."

# 1. 停止现有容器
echo "🛑 停止现有容器..."
docker-compose down

# 2. 运行网络诊断
echo "🔍 运行网络诊断..."
chmod +x network-diagnosis.sh
./network-diagnosis.sh

# 3. 使用云服务器优化版本构建
echo "🔨 使用云服务器优化版本构建..."
docker-compose -f docker-compose.yml build --no-cache

# 4. 启动服务
echo "🚀 启动服务..."
docker-compose up -d

# 5. 等待服务启动
echo "⏳ 等待服务启动..."
sleep 15

# 6. 测试服务
echo "🧪 测试服务..."
curl -f http://localhost:5002/api/health
curl -f http://localhost:5002/api/test/reddit

# 7. 查看日志
echo "📋 查看服务日志..."
docker-compose logs --tail=50

echo "✅ 部署完成！"
echo "🌐 访问地址: http://$(curl -s ifconfig.me):5002"
