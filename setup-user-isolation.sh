#!/bin/bash

# 用户隔离部署脚本
echo "🏗️ 设置用户隔离部署..."

# 创建用户隔离配置
cat > docker-compose.multi-user.yml << 'EOF'
version: '3.8'

services:
  reddit-crawler-user1:
    build:
      context: .
      dockerfile: Dockerfile.fast
    container_name: reddit-crawler-user1
    environment:
      - TZ=Asia/Shanghai
      - PYTHONUNBUFFERED=1
      - FLASK_ENV=production
      - USER_ID=user1
    volumes:
      - ./config/users/user1:/app/config:ro
      - ./data/users/user1:/app/data
      - ./logs/users/user1:/app/logs
      - ./exports/users/user1:/app/exports
    ports:
      - "5002:5002"
    restart: unless-stopped
    networks:
      - reddit-network

  reddit-crawler-user2:
    build:
      context: .
      dockerfile: Dockerfile.fast
    container_name: reddit-crawler-user2
    environment:
      - TZ=Asia/Shanghai
      - PYTHONUNBUFFERED=1
      - FLASK_ENV=production
      - USER_ID=user2
    volumes:
      - ./config/users/user2:/app/config:ro
      - ./data/users/user2:/app/data
      - ./logs/users/user2:/app/logs
      - ./exports/users/user2:/app/exports
    ports:
      - "5003:5002"
    restart: unless-stopped
    networks:
      - reddit-network

  reddit-crawler-user3:
    build:
      context: .
      dockerfile: Dockerfile.fast
    container_name: reddit-crawler-user3
    environment:
      - TZ=Asia/Shanghai
      - PYTHONUNBUFFERED=1
      - FLASK_ENV=production
      - USER_ID=user3
    volumes:
      - ./config/users/user3:/app/config:ro
      - ./data/users/user3:/app/data
      - ./logs/users/user3:/app/logs
      - ./exports/users/user3:/app/exports
    ports:
      - "5004:5002"
    restart: unless-stopped
    networks:
      - reddit-network

networks:
  reddit-network:
    driver: bridge
EOF

# 创建用户管理脚本
cat > manage-users.sh << 'EOF'
#!/bin/bash

# 用户管理脚本
USER_NAME=$1
USER_PORT=$2

if [ -z "$USER_NAME" ] || [ -z "$USER_PORT" ]; then
    echo "用法: $0 <用户名> <端口>"
    echo "示例: $0 alice 5002"
    exit 1
fi

echo "👤 创建用户: $USER_NAME (端口: $USER_PORT)"

# 创建用户目录
mkdir -p config/users/$USER_NAME
mkdir -p data/users/$USER_NAME
mkdir -p logs/users/$USER_NAME
mkdir -p exports/users/$USER_NAME

# 创建用户配置
cat > config/users/$USER_NAME/reddit_config.json << 'USER_CONFIG'
{
  "reddit": {
    "client_id": "",
    "client_secret": "",
    "user_agent": ""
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
USER_CONFIG

# 创建用户Docker Compose配置
cat > docker-compose.$USER_NAME.yml << 'USER_COMPOSE'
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
    ports:
      - "$USER_PORT:5002"
    restart: unless-stopped
    networks:
      - reddit-network

networks:
  reddit-network:
    driver: bridge
USER_COMPOSE

echo "✅ 用户 $USER_NAME 创建完成！"
echo "🌐 访问地址: http://$(curl -s ifconfig.me):$USER_PORT"
echo "📝 配置文件: config/users/$USER_NAME/reddit_config.json"
echo "🚀 启动命令: docker-compose -f docker-compose.$USER_NAME.yml up -d"
EOF

chmod +x manage-users.sh

echo "✅ 用户隔离部署设置完成！"





