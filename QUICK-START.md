# 🚀 快速部署指南 - 多用户隔离系统

## 📋 部署清单

### 准备工作
- ✅ 云服务器（Ubuntu/Debian/CentOS）
- ✅ Docker & Docker Compose 已安装
- ✅ 开放端口：5002-5010（根据用户数量）

## 🎯 5分钟快速部署

### 步骤1：上传文件（本地执行）

```bash
# 方法1：使用rsync（推荐）
rsync -avz --exclude='.git' --exclude='node_modules' --exclude='data' --exclude='logs' \
  /Users/ithpnb04254/Downloads/cursor/reddit-crawler/ \
  root@YOUR_SERVER_IP:/opt/reddit-crawler/

# 方法2：使用scp
scp -r /Users/ithpnb04254/Downloads/cursor/reddit-crawler \
  root@YOUR_SERVER_IP:/opt/
```

### 步骤2：初始化系统（云服务器执行）

```bash
# 连接到云服务器
ssh root@YOUR_SERVER_IP

# 进入项目目录
cd /opt/reddit-crawler

# 运行部署脚本
chmod +x deploy-multi-user.sh
./deploy-multi-user.sh
```

按照提示创建用户，或者跳过稍后手动创建。

### 步骤3：创建用户

```bash
# 创建第一个用户（Alice，端口5002）
./manage-users.sh create alice 5002

# 创建第二个用户（Bob，端口5003）
./manage-users.sh create bob 5003

# 创建第三个用户（Charlie，端口5004）
./manage-users.sh create charlie 5004
```

### 步骤4：配置用户

为每个用户编辑配置文件：

```bash
# 编辑Alice的配置
nano config/users/alice/reddit_config.json
```

填写Reddit API信息：
```json
{
  "reddit": {
    "client_id": "Alice的Reddit_client_id",
    "client_secret": "Alice的Reddit_client_secret",
    "user_agent": "reddit_crawler_alice/1.0"
  },
  "feishu": {
    "webhook_url": "Alice的飞书Webhook_URL",
    "enabled": true
  }
}
```

### 步骤5：启动服务

```bash
# 方法1：启动单个用户
./manage-users.sh start alice
./manage-users.sh start bob
./manage-users.sh start charlie

# 方法2：启动所有用户
./manage-all-users.sh start
```

### 步骤6：验证部署

```bash
# 检查服务状态
./manage-users.sh list

# 测试Alice的服务
curl http://localhost:5002/api/health

# 测试Bob的服务
curl http://localhost:5003/api/health

# 测试Charlie的服务
curl http://localhost:5004/api/health
```

## 🌐 访问地址

获取服务器公网IP：
```bash
curl ifconfig.me
```

然后通过浏览器访问：
- Alice: `http://YOUR_SERVER_IP:5002`
- Bob: `http://YOUR_SERVER_IP:5003`
- Charlie: `http://YOUR_SERVER_IP:5004`

## 🔧 日常管理命令

### 查看所有用户
```bash
./manage-users.sh list
```

### 查看服务状态
```bash
./manage-all-users.sh status
```

### 重启所有服务
```bash
./manage-all-users.sh restart
```

### 查看用户日志
```bash
docker-compose -f docker-compose.alice.yml logs -f
```

### 停止所有服务
```bash
./manage-all-users.sh stop
```

## 🔄 更新部署

当您需要更新代码时：

```bash
# 1. 本地上传新文件
rsync -avz --exclude='.git' --exclude='node_modules' --exclude='data' --exclude='logs' \
  /Users/ithpnb04254/Downloads/cursor/reddit-crawler/ \
  root@YOUR_SERVER_IP:/opt/reddit-crawler/

# 2. 云服务器上更新
ssh root@YOUR_SERVER_IP
cd /opt/reddit-crawler

# 3. 停止所有服务
./manage-all-users.sh stop

# 4. 重新构建镜像
docker-compose -f docker-compose.fast.yml build --no-cache

# 5. 启动所有服务
./manage-all-users.sh start
```

## 📊 监控命令

### 查看资源使用
```bash
docker stats
```

### 查看磁盘使用
```bash
du -sh data/users/*
```

### 查看日志大小
```bash
du -sh logs/users/*
```

## 🆘 故障排查

### 服务无法启动
```bash
# 查看详细日志
docker-compose -f docker-compose.alice.yml logs

# 重新构建
docker-compose -f docker-compose.alice.yml build --no-cache
docker-compose -f docker-compose.alice.yml up -d
```

### 端口冲突
```bash
# 检查端口占用
netstat -tuln | grep 5002

# 使用其他端口重新创建
./manage-users.sh remove alice
./manage-users.sh create alice 5010
```

### API连接失败
```bash
# 检查配置文件
cat config/users/alice/reddit_config.json

# 测试API连接
curl http://localhost:5002/api/test/reddit
```

## ✅ 部署完成

恭喜！您已成功部署多用户隔离系统。

每个用户现在拥有：
- ✅ 独立的服务实例
- ✅ 独立的端口访问
- ✅ 独立的配置文件
- ✅ 独立的数据存储
- ✅ 独立的Reddit API配额

---

需要帮助？查看详细文档：`MULTI-USER-DEPLOY.md`





