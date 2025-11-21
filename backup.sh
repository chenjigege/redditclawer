#!/bin/bash

# Reddit爬虫工具 - 数据备份脚本

set -e

BACKUP_DIR="backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_NAME="reddit_crawler_backup_${TIMESTAMP}"

echo "🔄 Reddit爬虫工具 - 数据备份"
echo "=============================="

# 创建备份目录
mkdir -p "${BACKUP_DIR}"

# 停止服务（可选）
echo "⏸️  停止服务..."
docker-compose down 2>/dev/null || true

# 创建备份
echo "📦 创建备份包..."
tar -czf "${BACKUP_DIR}/${BACKUP_NAME}.tar.gz" \
    config/ \
    data/ \
    logs/ \
    exports/ \
    docker-compose.yml \
    docker-compose.prod.yml \
    docker-compose.full.yml \
    Dockerfile \
    requirements.txt \
    nginx.conf \
    DEPLOY.md

# 重启服务
echo "🚀 重启服务..."
docker-compose up -d

# 显示备份信息
echo "✅ 备份完成！"
echo "📁 备份文件: ${BACKUP_DIR}/${BACKUP_NAME}.tar.gz"
echo "📊 文件大小: $(du -h "${BACKUP_DIR}/${BACKUP_NAME}.tar.gz" | cut -f1)"

# 清理旧备份（保留最近7天）
echo "🧹 清理旧备份..."
find "${BACKUP_DIR}" -name "reddit_crawler_backup_*.tar.gz" -mtime +7 -delete

echo "🎉 备份任务完成！"





