#!/bin/bash

# 云服务器网络诊断脚本
echo "🔍 开始网络诊断..."

# 1. 基本网络测试
echo "📡 测试基本网络连接..."
ping -c 3 google.com
ping -c 3 www.reddit.com

# 2. DNS解析测试
echo "🌐 测试DNS解析..."
nslookup www.reddit.com
nslookup oauth.reddit.com

# 3. HTTPS连接测试
echo "🔒 测试HTTPS连接..."
curl -I --connect-timeout 10 https://www.reddit.com
curl -I --connect-timeout 10 https://oauth.reddit.com

# 4. 检查代理设置
echo "🔧 检查代理设置..."
echo "HTTP_PROXY: $HTTP_PROXY"
echo "HTTPS_PROXY: $HTTPS_PROXY"
echo "http_proxy: $http_proxy"
echo "https_proxy: $https_proxy"

# 5. 检查Docker容器网络
echo "🐳 检查Docker容器..."
docker ps
docker network ls

# 6. 测试容器内网络
echo "📦 测试容器内网络..."
docker exec reddit-crawler ping -c 3 www.reddit.com
docker exec reddit-crawler curl -I --connect-timeout 10 https://www.reddit.com

# 7. 测试API连接
echo "🔌 测试API连接..."
curl -X GET "http://localhost:5002/api/health"
curl -X GET "http://localhost:5002/api/test/reddit"

echo "✅ 诊断完成"
