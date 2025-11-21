#!/bin/bash

# Reddit爬虫工具 - 更新脚本

set -e

echo "🔄 Reddit爬虫工具 - 更新脚本"
echo "============================"

# 检查Git状态
if [ ! -d ".git" ]; then
    echo "❌ 当前目录不是Git仓库，无法更新"
    exit 1
fi

# 备份当前配置
echo "💾 备份当前配置..."
./backup.sh

# 停止服务
echo "⏸️  停止服务..."
docker-compose down

# 拉取最新代码
echo "📥 拉取最新代码..."
git pull origin main

# 重新构建镜像
echo "🔨 重新构建镜像..."
docker-compose build --no-cache

# 启动服务
echo "🚀 启动服务..."
docker-compose up -d

# 等待服务启动
echo "⏳ 等待服务启动..."
sleep 10

# 检查服务状态
echo "🔍 检查服务状态..."
if docker-compose ps | grep -q "Up"; then
    echo "✅ 更新成功！"
    echo ""
    echo "📊 服务信息："
    echo "   - 访问地址: http://$(hostname -I | awk '{print $1}'):5002"
    echo "   - 本地访问: http://localhost:5002"
    echo ""
    echo "🎉 更新完成！"
else
    echo "❌ 更新失败，请检查日志："
    docker-compose logs
    exit 1
fi





