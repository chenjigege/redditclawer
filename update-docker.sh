#!/bin/bash

###############################################################################
# Reddit Crawler Docker 更新脚本
# 用于重新构建并部署最新版本到Docker容器
###############################################################################

set -e  # 遇到错误立即退出

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🐳 Reddit Crawler Docker 更新部署"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# 检查是否有正在运行的容器
if docker ps | grep -q reddit-crawler; then
    echo "⏸️  停止现有容器..."
    docker-compose down
    echo "✅ 容器已停止"
    echo ""
else
    echo "ℹ️  没有运行中的容器"
    echo ""
fi

# 清理旧的镜像（可选，节省空间）
echo "🧹 清理旧的镜像..."
docker images | grep reddit-crawler | grep none | awk '{print $3}' | xargs -r docker rmi || true
echo "✅ 清理完成"
echo ""

# 重新构建镜像
echo "🔨 开始构建新的Docker镜像..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
docker-compose build --no-cache
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ 镜像构建完成"
echo ""

# 启动容器
echo "🚀 启动新容器..."
docker-compose up -d
echo "✅ 容器已启动"
echo ""

# 等待服务启动
echo "⏳ 等待服务启动..."
sleep 10

# 检查容器状态
echo "📊 容器状态："
docker-compose ps
echo ""

# 检查健康状态
echo "🏥 检查服务健康状态..."
for i in {1..30}; do
    if curl -f http://localhost:5002/api/health > /dev/null 2>&1; then
        echo "✅ 服务健康检查通过！"
        echo ""
        break
    else
        if [ $i -eq 30 ]; then
            echo "❌ 服务启动超时，请检查日志"
            echo ""
            echo "查看日志: docker-compose logs -f"
            exit 1
        fi
        echo "⏳ 等待服务启动... ($i/30)"
        sleep 2
    fi
done

# 显示最近的日志
echo "📋 最近的日志："
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
docker-compose logs --tail=20
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

echo "✅ 更新完成！"
echo ""
echo "📌 服务信息："
echo "   - 前端访问: http://localhost:5002"
echo "   - API端点: http://localhost:5002/api"
echo "   - 健康检查: http://localhost:5002/api/health"
echo ""
echo "📝 常用命令："
echo "   - 查看日志: docker-compose logs -f"
echo "   - 停止服务: docker-compose down"
echo "   - 重启服务: docker-compose restart"
echo "   - 查看状态: docker-compose ps"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🎉 部署成功！"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"




