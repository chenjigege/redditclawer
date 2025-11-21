#!/bin/bash

# 云服务器一键更新脚本
echo "🚀 开始更新Reddit爬虫服务..."

# 1. 停止现有服务
echo "🛑 停止现有服务..."
docker-compose -f docker-compose.fast.yml down

# 2. 清理旧镜像（可选）
echo "🧹 清理旧镜像..."
docker image prune -f

# 3. 重新构建镜像
echo "🔨 重新构建镜像..."
docker-compose -f docker-compose.fast.yml build --no-cache

# 4. 启动服务
echo "🚀 启动服务..."
docker-compose -f docker-compose.fast.yml up -d

# 5. 等待服务启动
echo "⏳ 等待服务启动..."
sleep 15

# 6. 检查服务状态
echo "🔍 检查服务状态..."
curl -f http://localhost:5002/api/health > /dev/null 2>&1
if [ $? -eq 0 ]; then
    echo "✅ 服务启动成功！"
    
    # 显示服务状态
    echo "📊 服务状态："
    curl -s http://localhost:5002/api/health | python3 -m json.tool
    
    # 测试Reddit API
    echo "🧪 测试Reddit API："
    curl -s http://localhost:5002/api/test/reddit | python3 -m json.tool
    
else
    echo "❌ 服务启动失败，查看日志："
    docker-compose -f docker-compose.fast.yml logs --tail=20
fi

echo "🌐 访问地址: http://$(curl -s ifconfig.me):5002"
echo "✅ 更新完成！"





