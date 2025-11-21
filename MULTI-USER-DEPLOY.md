# 多用户隔离部署指南

## 📖 概述

本系统支持多用户隔离部署，每个用户拥有：
- 独立的Docker容器
- 独立的端口
- 独立的配置文件
- 独立的数据存储
- 独立的Reddit API配置
- 独立的飞书Webhook

## 🚀 快速开始

### 1. 上传文件到云服务器

```bash
# 从本地上传到云服务器
rsync -avz --exclude='.git' --exclude='node_modules' --exclude='data' --exclude='logs' \
  /Users/ithpnb04254/Downloads/cursor/reddit-crawler/ \
  root@your-server-ip:/opt/reddit-crawler/
```

### 2. 初始化多用户系统

```bash
# SSH连接到云服务器
ssh root@your-server-ip

# 进入项目目录
cd /opt/reddit-crawler

# 运行一键部署脚本
chmod +x deploy-multi-user.sh
./deploy-multi-user.sh
```

## 👥 用户管理

### 创建新用户

```bash
# 语法
./manage-users.sh create <用户名> <端口>

# 示例
./manage-users.sh create alice 5002
./manage-users.sh create bob 5003
./manage-users.sh create charlie 5004
```

创建用户后，系统会：
1. 创建用户目录结构
2. 生成默认配置文件
3. 创建Docker Compose配置
4. 生成用户README文档

### 启动用户服务

```bash
# 启动单个用户
./manage-users.sh start alice

# 启动所有用户
./manage-all-users.sh start
```

### 停止用户服务

```bash
# 停止单个用户
./manage-users.sh stop alice

# 停止所有用户
./manage-all-users.sh stop
```

### 查看用户列表

```bash
./manage-users.sh list
```

输出示例：
```
📋 用户列表:

👤 alice - 端口: 5002 - 运行中
👤 bob - 端口: 5003 - 运行中
👤 charlie - 端口: 5004 - 已停止
```

### 删除用户

```bash
# ⚠️ 警告：此操作会删除用户的所有数据
./manage-users.sh remove alice
```

## 📝 用户配置

### 配置文件位置

每个用户的配置文件位于：
```
config/users/<用户名>/reddit_config.json
```

### Reddit API配置

1. 访问 https://www.reddit.com/prefs/apps
2. 点击 "create another app"
3. 选择 "script" 类型
4. 填写应用信息
5. 获取 `client_id` 和 `client_secret`
6. 编辑用户配置文件：

```bash
nano config/users/alice/reddit_config.json
```

填写：
```json
{
  "reddit": {
    "client_id": "你的client_id",
    "client_secret": "你的client_secret",
    "user_agent": "reddit_crawler_alice/1.0"
  }
}
```

### 飞书Webhook配置

1. 在飞书群中添加自定义机器人
2. 获取Webhook URL
3. 编辑用户配置文件：

```json
{
  "feishu": {
    "webhook_url": "你的webhook_url",
    "enabled": true
  }
}
```

## 🔧 服务管理

### 查看服务状态

```bash
# 查看单个用户
docker-compose -f docker-compose.alice.yml ps

# 查看所有用户
./manage-all-users.sh status
```

### 查看日志

```bash
# 实时查看日志
docker-compose -f docker-compose.alice.yml logs -f

# 查看最近50行日志
docker-compose -f docker-compose.alice.yml logs --tail=50
```

### 重启服务

```bash
# 重启单个用户
docker-compose -f docker-compose.alice.yml restart

# 重启所有用户
./manage-all-users.sh restart
```

### 更新服务

```bash
# 1. 上传更新后的文件
rsync -avz --exclude='.git' --exclude='node_modules' --exclude='data' --exclude='logs' \
  /Users/ithpnb04254/Downloads/cursor/reddit-crawler/ \
  root@your-server-ip:/opt/reddit-crawler/

# 2. 重新构建并启动
cd /opt/reddit-crawler
./manage-all-users.sh stop
docker-compose -f docker-compose.fast.yml build --no-cache
./manage-all-users.sh start
```

## 🌐 访问地址

每个用户通过不同端口访问：

- Alice: `http://your-server-ip:5002`
- Bob: `http://your-server-ip:5003`
- Charlie: `http://your-server-ip:5004`

## 📊 目录结构

```
reddit-crawler/
├── config/
│   └── users/
│       ├── alice/
│       │   ├── reddit_config.json
│       │   └── README.md
│       ├── bob/
│       │   └── reddit_config.json
│       └── charlie/
│           └── reddit_config.json
├── data/
│   └── users/
│       ├── alice/
│       │   └── reddit.db
│       ├── bob/
│       │   └── reddit.db
│       └── charlie/
│           └── reddit.db
├── logs/
│   └── users/
│       ├── alice/
│       ├── bob/
│       └── charlie/
├── exports/
│   └── users/
│       ├── alice/
│       ├── bob/
│       └── charlie/
├── docker-compose.alice.yml
├── docker-compose.bob.yml
├── docker-compose.charlie.yml
├── manage-users.sh
└── manage-all-users.sh
```

## 🔒 安全建议

1. **防火墙配置**：只开放必要的端口
   ```bash
   # UFW示例
   ufw allow 5002/tcp
   ufw allow 5003/tcp
   ufw allow 5004/tcp
   ```

2. **定期备份**：每周备份用户数据
   ```bash
   tar -czf backup-$(date +%Y%m%d).tar.gz config/users data/users
   ```

3. **监控资源**：监控服务器资源使用
   ```bash
   docker stats
   ```

4. **日志清理**：定期清理日志文件
   ```bash
   find logs/users -name "*.log" -mtime +30 -delete
   ```

## 📈 性能优化

### 资源限制

每个用户容器默认限制：
- 内存：512MB（最大）/ 256MB（预留）
- 日志：最大10MB，保留3个文件

如需调整，编辑对应的 `docker-compose.<用户名>.yml`：

```yaml
deploy:
  resources:
    limits:
      memory: 1G  # 增加到1GB
    reservations:
      memory: 512M
```

### 并发用户建议

基于服务器配置的用户数量建议：
- 2核4GB：3-5个用户
- 4核8GB：5-10个用户
- 8核16GB：10-20个用户

## 🆘 常见问题

### 问题1：端口已被占用

**解决方案**：
```bash
# 检查端口占用
netstat -tuln | grep 5002

# 使用其他端口创建用户
./manage-users.sh create alice 5010
```

### 问题2：容器启动失败

**解决方案**：
```bash
# 查看详细日志
docker-compose -f docker-compose.alice.yml logs

# 重新构建
docker-compose -f docker-compose.alice.yml build --no-cache
docker-compose -f docker-compose.alice.yml up -d
```

### 问题3：Reddit API配置错误

**解决方案**：
1. 检查配置文件格式是否正确
2. 确认Reddit API密钥有效
3. 查看容器日志获取详细错误信息

## 📞 技术支持

如有问题，请查看：
1. 用户日志：`logs/users/<用户名>/reddit_crawler.log`
2. Docker日志：`docker-compose -f docker-compose.<用户名>.yml logs`
3. 系统状态：`curl http://localhost:<端口>/api/health`

---

**最后更新**: $(date)
**版本**: 1.0.0





