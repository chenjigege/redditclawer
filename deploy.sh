#!/bin/bash

# Reddit爬虫工具 - Docker部署脚本
# 适用于云服务器部署

set -e

echo "🚀 Reddit爬虫工具 - Docker部署脚本"
echo "=================================="

# 检查Docker是否安装
if ! command -v docker &> /dev/null; then
    echo "❌ Docker未安装，请先安装Docker"
    exit 1
fi

# 检查Docker Compose是否安装
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose未安装，请先安装Docker Compose"
    exit 1
fi

# 创建必要的目录
echo "📁 创建必要的目录..."
mkdir -p config data logs exports

# 检查配置文件是否存在
if [ ! -f "config/reddit_config.json" ]; then
    echo "⚠️  配置文件不存在，创建默认配置..."
    cat > config/reddit_config.json << EOF
{
    "reddit": {
        "client_id": "YOUR_REDDIT_CLIENT_ID",
        "client_secret": "YOUR_REDDIT_CLIENT_SECRET",
        "user_agent": "RedditCrawler/1.0"
    },
    "feishu": {
        "webhook_url": "YOUR_FEISHU_WEBHOOK_URL"
    },
    "database": {
        "path": "data/reddit_crawler.db"
    },
    "crawler": {
        "delay": 1,
        "max_retries": 3,
        "timeout": 30
    }
}
EOF
    echo "✅ 已创建默认配置文件: config/reddit_config.json"
    echo "📝 请编辑配置文件，填入您的API密钥"
fi

# 停止现有容器
echo "🛑 停止现有容器..."
docker-compose down 2>/dev/null || true

# 构建并启动容器
echo "🔨 构建Docker镜像..."
docker-compose build --no-cache

echo "🚀 启动服务..."
docker-compose up -d

# 等待服务启动
echo "⏳ 等待服务启动..."
sleep 10

# 检查服务状态
echo "🔍 检查服务状态..."
if docker-compose ps | grep -q "Up"; then
    echo "✅ 服务启动成功！"
    echo ""
    echo "📊 服务信息："
    echo "   - 访问地址: http://$(hostname -I | awk '{print $1}'):5002"
    echo "   - 本地访问: http://localhost:5002"
    echo "   - 容器状态: $(docker-compose ps --services --filter "status=running")"
    echo ""
    echo "📋 常用命令："
    echo "   - 查看日志: docker-compose logs -f"
    echo "   - 停止服务: docker-compose down"
    echo "   - 重启服务: docker-compose restart"
    echo "   - 更新服务: docker-compose pull && docker-compose up -d"
    echo ""
    echo "🔧 配置说明："
    echo "   - 编辑配置文件: nano config/reddit_config.json"
    echo "   - 重启服务: docker-compose restart"
    echo ""
    echo "🎉 部署完成！请访问上述地址开始使用"
else
    echo "❌ 服务启动失败，请检查日志："
    docker-compose logs
    exit 1
fi





