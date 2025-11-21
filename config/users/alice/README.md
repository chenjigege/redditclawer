# 用户配置: alice

## 访问信息
- **用户名**: alice
- **端口**: 5002
- **访问地址**: http://45.251.64.175:5002

## 配置文件
- 配置文件位置: `config/users/alice/reddit_config.json`
- 数据目录: `data/users/alice/`
- 日志目录: `logs/users/alice/`
- 导出目录: `exports/users/alice/`

## Reddit API配置
请在 `reddit_config.json` 中填写您的Reddit API信息：
1. 访问 https://www.reddit.com/prefs/apps
2. 创建一个新应用（script类型）
3. 获取 client_id 和 client_secret
4. 填写到配置文件中

## 飞书机器人配置
请在 `reddit_config.json` 中填写您的飞书Webhook URL：
1. 在飞书群中添加机器人
2. 获取Webhook URL
3. 填写到配置文件中的 `feishu.webhook_url`
4. 设置 `feishu.enabled` 为 `true`

## 管理命令
```bash
# 启动服务
./manage-users.sh start alice

# 停止服务
./manage-users.sh stop alice

# 查看日志
docker-compose -f docker-compose.alice.yml logs -f

# 重启服务
docker-compose -f docker-compose.alice.yml restart
```

创建时间: Wed Oct 22 20:02:34 CST 2025
