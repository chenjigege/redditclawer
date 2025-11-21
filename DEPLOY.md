# 🚀 Reddit爬虫工具 - 云服务器部署指南

## 📋 部署前准备

### 1. 服务器要求
- **操作系统**: Ubuntu 20.04+ / CentOS 7+ / Debian 10+
- **内存**: 最少 1GB，推荐 2GB+
- **存储**: 最少 10GB 可用空间
- **网络**: 公网IP，开放80/443端口

### 2. 安装Docker和Docker Compose

#### Ubuntu/Debian:
```bash
# 更新包管理器
sudo apt update

# 安装Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# 安装Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# 启动Docker服务
sudo systemctl start docker
sudo systemctl enable docker
```

#### CentOS/RHEL:
```bash
# 安装Docker
sudo yum install -y yum-utils
sudo yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
sudo yum install -y docker-ce docker-ce-cli containerd.io

# 安装Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# 启动Docker服务
sudo systemctl start docker
sudo systemctl enable docker
```

## 🚀 快速部署

### 方法1: 一键部署脚本
```bash
# 下载项目
git clone <your-repo-url>
cd reddit-crawler

# 给部署脚本执行权限
chmod +x deploy.sh

# 运行部署脚本
./deploy.sh
```

### 方法2: 手动部署
```bash
# 1. 创建必要目录
mkdir -p config data logs exports

# 2. 创建配置文件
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

# 3. 构建并启动
docker-compose up -d --build

# 4. 查看状态
docker-compose ps
docker-compose logs -f
```

## 🔧 配置说明

### 1. Reddit API配置
1. 访问 [Reddit应用设置](https://www.reddit.com/prefs/apps)
2. 点击"Create App"或"Create Another App"
3. 选择"script"类型
4. 获取Client ID和Client Secret
5. 填入配置文件

### 2. 飞书推送配置
1. 在飞书群聊中添加自定义机器人
2. 复制Webhook地址
3. 填入配置文件

### 3. 环境变量配置
```bash
# 生产环境变量
export FLASK_ENV=production
export TZ=Asia/Shanghai
export GUNICORN_WORKERS=4
```

## 🌐 访问配置

### 1. 防火墙设置
```bash
# Ubuntu/Debian
sudo ufw allow 80
sudo ufw allow 443
sudo ufw allow 5002

# CentOS/RHEL
sudo firewall-cmd --permanent --add-port=80/tcp
sudo firewall-cmd --permanent --add-port=443/tcp
sudo firewall-cmd --permanent --add-port=5002/tcp
sudo firewall-cmd --reload
```

### 2. 域名配置（可选）
```bash
# 使用Nginx反向代理
docker-compose -f docker-compose.full.yml up -d

# 配置SSL证书
mkdir ssl
# 将SSL证书放入ssl目录
```

## 📊 监控和维护

### 1. 查看服务状态
```bash
# 查看容器状态
docker-compose ps

# 查看日志
docker-compose logs -f

# 查看资源使用
docker stats
```

### 2. 备份数据
```bash
# 备份数据库
cp data/reddit_crawler.db backup_$(date +%Y%m%d_%H%M%S).db

# 备份配置
cp -r config backup_config_$(date +%Y%m%d_%H%M%S)
```

### 3. 更新服务
```bash
# 停止服务
docker-compose down

# 拉取最新代码
git pull

# 重新构建并启动
docker-compose up -d --build
```

## 🔒 安全配置

### 1. 修改默认端口
```yaml
# docker-compose.yml
ports:
  - "8080:5002"  # 改为非标准端口
```

### 2. 设置访问控制
```bash
# 使用Nginx限制访问
# 在nginx.conf中添加
location / {
    allow 192.168.1.0/24;  # 允许内网访问
    deny all;              # 拒绝其他访问
    proxy_pass http://reddit-crawler:5002;
}
```

### 3. 定期更新
```bash
# 创建更新脚本
cat > update.sh << EOF
#!/bin/bash
docker-compose down
git pull
docker-compose up -d --build
EOF

chmod +x update.sh
```

## 🐛 故障排除

### 1. 常见问题

#### 容器启动失败
```bash
# 查看详细日志
docker-compose logs reddit-crawler

# 检查端口占用
netstat -tlnp | grep 5002
```

#### 内存不足
```bash
# 检查内存使用
free -h
docker stats

# 调整内存限制
# 在docker-compose.yml中修改
deploy:
  resources:
    limits:
      memory: 2G
```

#### 网络连接问题
```bash
# 检查网络连接
ping google.com
curl -I https://www.reddit.com

# 检查DNS
nslookup www.reddit.com
```

### 2. 日志分析
```bash
# 查看应用日志
tail -f logs/api.log

# 查看Docker日志
docker-compose logs -f --tail=100
```

## 📈 性能优化

### 1. 资源限制
```yaml
# docker-compose.yml
deploy:
  resources:
    limits:
      memory: 1G
      cpus: '1.0'
    reservations:
      memory: 512M
      cpus: '0.5'
```

### 2. 数据库优化
```bash
# 定期清理日志
find logs/ -name "*.log" -mtime +7 -delete

# 数据库维护
sqlite3 data/reddit_crawler.db "VACUUM;"
```

### 3. 监控设置
```bash
# 安装监控工具
sudo apt install htop iotop

# 设置定时任务
crontab -e
# 添加: 0 2 * * * /path/to/backup.sh
```

## 🎯 生产环境建议

1. **使用HTTPS**: 配置SSL证书
2. **定期备份**: 设置自动备份脚本
3. **监控告警**: 配置服务监控
4. **日志轮转**: 设置日志自动清理
5. **安全更新**: 定期更新系统和依赖

## 📞 技术支持

如遇到问题，请：
1. 查看日志文件
2. 检查配置文件
3. 确认网络连接
4. 联系技术支持

---

**部署完成后，访问 http://your-server-ip:5002 开始使用！** 🎉





