#!/bin/bash

# 用户管理脚本 - 创建独立的用户实例
# 用法: ./manage-users.sh <create|start|stop|remove> <用户名> [端口]

ACTION=$1
USER_NAME=$2
USER_PORT=$3

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 打印帮助信息
show_help() {
    echo "用法: $0 <action> <username> [port]"
    echo ""
    echo "Actions:"
    echo "  create  - 创建新用户 (需要提供端口)"
    echo "  start   - 启动用户服务"
    echo "  stop    - 停止用户服务"
    echo "  remove  - 删除用户及其数据"
    echo "  list    - 列出所有用户"
    echo ""
    echo "示例:"
    echo "  $0 create alice 5002"
    echo "  $0 start alice"
    echo "  $0 stop alice"
    echo "  $0 remove alice"
    echo "  $0 list"
}

# 列出所有用户
list_users() {
    echo -e "${GREEN}📋 用户列表:${NC}"
    echo ""
    
    if [ -d "config/users" ]; then
        for user_dir in config/users/*; do
            if [ -d "$user_dir" ]; then
                user=$(basename "$user_dir")
                if [ -f "docker-compose.$user.yml" ]; then
                    port=$(grep -o '[0-9]*:5002' "docker-compose.$user.yml" | cut -d: -f1 | head -1)
                    container_name="reddit-crawler-$user"
                    
                    if docker ps --format '{{.Names}}' | grep -q "^${container_name}$"; then
                        echo -e "👤 ${GREEN}$user${NC} - 端口: $port - ${GREEN}运行中${NC}"
                    else
                        echo -e "👤 ${YELLOW}$user${NC} - 端口: $port - ${RED}已停止${NC}"
                    fi
                else
                    echo -e "👤 ${YELLOW}$user${NC} - ${RED}配置缺失${NC}"
                fi
            fi
        done
    else
        echo -e "${YELLOW}暂无用户${NC}"
    fi
}

# 创建用户
create_user() {
    if [ -z "$USER_NAME" ] || [ -z "$USER_PORT" ]; then
        echo -e "${RED}❌ 错误: 需要提供用户名和端口${NC}"
        echo "用法: $0 create <用户名> <端口>"
        exit 1
    fi
    
    echo -e "${GREEN}👤 创建用户: $USER_NAME (端口: $USER_PORT)${NC}"
    
    # 检查端口是否已被占用
    if netstat -tuln 2>/dev/null | grep -q ":$USER_PORT "; then
        echo -e "${RED}❌ 错误: 端口 $USER_PORT 已被占用${NC}"
        exit 1
    fi
    
    # 创建用户目录
    echo "📁 创建用户目录..."
    mkdir -p config/users/$USER_NAME
    mkdir -p data/users/$USER_NAME
    mkdir -p logs/users/$USER_NAME
    mkdir -p exports/users/$USER_NAME
    
    # 创建用户配置
    echo "📝 创建用户配置..."
    cat > config/users/$USER_NAME/reddit_config.json << EOF
{
  "reddit": {
    "client_id": "",
    "client_secret": "",
    "user_agent": "reddit_crawler_${USER_NAME}/1.0"
  },
  "feishu": {
    "webhook_url": "",
    "enabled": false,
    "text_enabled": true
  },
  "crawler": {
    "default_limit": 100,
    "max_comments": 1000,
    "comment_depth": 10,
    "request_delay": 1.0,
    "retry_attempts": 3,
    "subreddits": []
  },
  "scheduler": {
    "enabled": false,
    "only_weekly_task": true,
    "auto_start": false,
    "max_concurrent_tasks": 3,
    "weekly_task_days": "mon,wed,fri",
    "weekly_task_time": "11:00",
    "weekly_task_subreddit": "",
    "weekly_task_max_posts": 100,
    "weekly_task_include_comments": true,
    "weekly_task_auto_push": false
  },
  "database": {
    "path": "data/reddit.db",
    "backup_enabled": true,
    "backup_interval_days": 7
  },
  "logging": {
    "level": "INFO",
    "file": "logs/reddit_crawler.log",
    "max_size_mb": 10,
    "backup_count": 5
  }
}
EOF
    
    # 创建用户的Docker Compose配置
    echo "🐳 创建Docker配置..."
    cat > docker-compose.$USER_NAME.yml << EOF
version: '3.8'

services:
  reddit-crawler-$USER_NAME:
    build:
      context: .
      dockerfile: Dockerfile.fast
    container_name: reddit-crawler-$USER_NAME
    environment:
      - TZ=Asia/Shanghai
      - PYTHONUNBUFFERED=1
      - FLASK_ENV=production
      - USER_ID=$USER_NAME
    volumes:
      - ./config/users/$USER_NAME:/app/config:ro
      - ./data/users/$USER_NAME:/app/data
      - ./logs/users/$USER_NAME:/app/logs
      - ./exports/users/$USER_NAME:/app/exports
      - ./frontend:/app/frontend:ro
    ports:
      - "$USER_PORT:5002"
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:5002/api/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s
    deploy:
      resources:
        limits:
          memory: 512M
        reservations:
          memory: 256M
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"
    networks:
      - reddit-network-$USER_NAME

networks:
  reddit-network-$USER_NAME:
    driver: bridge
EOF
    
    # 创建用户README
    cat > config/users/$USER_NAME/README.md << EOF
# 用户配置: $USER_NAME

## 访问信息
- **用户名**: $USER_NAME
- **端口**: $USER_PORT
- **访问地址**: http://$(curl -s ifconfig.me 2>/dev/null || echo "your-server-ip"):$USER_PORT

## 配置文件
- 配置文件位置: \`config/users/$USER_NAME/reddit_config.json\`
- 数据目录: \`data/users/$USER_NAME/\`
- 日志目录: \`logs/users/$USER_NAME/\`
- 导出目录: \`exports/users/$USER_NAME/\`

## Reddit API配置
请在 \`reddit_config.json\` 中填写您的Reddit API信息：
1. 访问 https://www.reddit.com/prefs/apps
2. 创建一个新应用（script类型）
3. 获取 client_id 和 client_secret
4. 填写到配置文件中

## 飞书机器人配置
请在 \`reddit_config.json\` 中填写您的飞书Webhook URL：
1. 在飞书群中添加机器人
2. 获取Webhook URL
3. 填写到配置文件中的 \`feishu.webhook_url\`
4. 设置 \`feishu.enabled\` 为 \`true\`

## 管理命令
\`\`\`bash
# 启动服务
./manage-users.sh start $USER_NAME

# 停止服务
./manage-users.sh stop $USER_NAME

# 查看日志
docker-compose -f docker-compose.$USER_NAME.yml logs -f

# 重启服务
docker-compose -f docker-compose.$USER_NAME.yml restart
\`\`\`

创建时间: $(date)
EOF
    
    echo ""
    echo -e "${GREEN}✅ 用户 $USER_NAME 创建完成！${NC}"
    echo ""
    echo -e "${YELLOW}📝 下一步操作：${NC}"
    echo "1. 编辑配置文件: config/users/$USER_NAME/reddit_config.json"
    echo "2. 填写Reddit API密钥和飞书Webhook"
    echo "3. 启动服务: ./manage-users.sh start $USER_NAME"
    echo ""
    echo -e "${GREEN}🌐 访问地址: http://$(curl -s ifconfig.me 2>/dev/null || echo "your-server-ip"):$USER_PORT${NC}"
}

# 启动用户服务
start_user() {
    if [ -z "$USER_NAME" ]; then
        echo -e "${RED}❌ 错误: 需要提供用户名${NC}"
        exit 1
    fi
    
    if [ ! -f "docker-compose.$USER_NAME.yml" ]; then
        echo -e "${RED}❌ 错误: 用户 $USER_NAME 不存在${NC}"
        exit 1
    fi
    
    echo -e "${GREEN}🚀 启动用户服务: $USER_NAME${NC}"
    docker-compose -f "docker-compose.$USER_NAME.yml" up -d
    
    echo ""
    echo -e "${GREEN}✅ 服务启动完成！${NC}"
    echo "查看日志: docker-compose -f docker-compose.$USER_NAME.yml logs -f"
}

# 停止用户服务
stop_user() {
    if [ -z "$USER_NAME" ]; then
        echo -e "${RED}❌ 错误: 需要提供用户名${NC}"
        exit 1
    fi
    
    if [ ! -f "docker-compose.$USER_NAME.yml" ]; then
        echo -e "${RED}❌ 错误: 用户 $USER_NAME 不存在${NC}"
        exit 1
    fi
    
    echo -e "${YELLOW}🛑 停止用户服务: $USER_NAME${NC}"
    docker-compose -f "docker-compose.$USER_NAME.yml" down
    
    echo -e "${GREEN}✅ 服务已停止${NC}"
}

# 删除用户
remove_user() {
    if [ -z "$USER_NAME" ]; then
        echo -e "${RED}❌ 错误: 需要提供用户名${NC}"
        exit 1
    fi
    
    echo -e "${YELLOW}⚠️  警告: 即将删除用户 $USER_NAME 及其所有数据${NC}"
    read -p "确认删除？(yes/no): " confirm
    
    if [ "$confirm" != "yes" ]; then
        echo -e "${YELLOW}❌ 已取消删除${NC}"
        exit 0
    fi
    
    # 停止并删除容器
    if [ -f "docker-compose.$USER_NAME.yml" ]; then
        echo "🛑 停止并删除容器..."
        docker-compose -f "docker-compose.$USER_NAME.yml" down -v
        rm "docker-compose.$USER_NAME.yml"
    fi
    
    # 删除用户目录
    echo "📁 删除用户数据..."
    rm -rf "config/users/$USER_NAME"
    rm -rf "data/users/$USER_NAME"
    rm -rf "logs/users/$USER_NAME"
    rm -rf "exports/users/$USER_NAME"
    
    echo -e "${GREEN}✅ 用户 $USER_NAME 已删除${NC}"
}

# 主逻辑
case "$ACTION" in
    create)
        create_user
        ;;
    start)
        start_user
        ;;
    stop)
        stop_user
        ;;
    remove)
        remove_user
        ;;
    list)
        list_users
        ;;
    help|--help|-h|"")
        show_help
        ;;
    *)
        echo -e "${RED}❌ 未知操作: $ACTION${NC}"
        show_help
        exit 1
        ;;
esac
