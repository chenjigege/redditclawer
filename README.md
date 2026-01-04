# 🔥 Reddit内容爬虫工具

专业的Reddit内容爬取和飞书推送工具，支持增量爬取、评论获取、定时任务等功能。

## ✨ 核心特性

### 🎯 重点功能：一键推送到飞书
- **突出显示** - 主要操作区域的大按钮设计，Reddit橙色渐变
- **智能推送** - 使用现有格式，完整评论内容推送
- **批量处理** - 一次性推送所有待推送内容
- **状态跟踪** - 推送成功/失败状态管理

### 🔍 智能爬取功能
- **Subreddit爬取** - 输入r/Python等社区名称
- **时间区间爬取** - 支持历史数据收集
- **增量更新** - 只爬取新内容，避免重复
- **完整评论** - 获取所有评论，不限制数量

### 📊 数据管理
- **本地存储** - 使用SQLite数据库
- **增量记录** - 避免重复爬取
- **状态管理** - 待推送/已推送/推送失败
- **智能筛选** - 按状态、时间、作者等筛选

### ⏰ 定时任务
- **自动爬取** - 定时增量爬取新内容
- **自动推送** - 定时推送到飞书
- **任务监控** - 任务执行状态和日志

## 🚀 快速开始

### 方法1: Docker部署（推荐）
```bash
# 克隆项目
git clone <your-repo-url>
cd reddit-crawler

# 一键部署
chmod +x deploy.sh
./deploy.sh
```

### 方法2: 本地开发
```bash
cd reddit-crawler
python3 start.py
```

### 2. 配置API
1. **Reddit API配置**
   - 访问 [Reddit应用设置](https://www.reddit.com/prefs/apps)
   - 创建应用获取Client ID和Client Secret

2. **飞书推送配置**
   - 在飞书群聊中添加自定义机器人
   - 复制Webhook地址

### 3. 开始使用
1. 在网页界面的设置中配置API
2. 输入subreddit名称 (如: Python, MachineLearning)
3. 点击"开始爬取"获取帖子和评论
4. 使用"一键推送到飞书"分享内容

## 🎨 界面特色

### Reddit橙色主题
- 延续Reddit品牌色彩
- 现代化卡片设计
- 响应式布局
- 暗色主题支持

### 操作流程
```
选择Subreddit → 开始爬取 → 查看结果 → 一键推送到飞书 → 完成
```

## 🗂️ 项目结构

```
reddit-crawler/
├── 🚀 start.py                   # 一键启动脚本
├── 📖 README.md                  # 项目说明
├── 📋 requirements.txt           # Python依赖
├── 🐍 backend/                   # 后端服务
│   ├── app.py                    # Flask API服务器
│   ├── reddit_crawler.py         # Reddit爬取核心
│   ├── database.py               # SQLite数据库管理
│   ├── feishu_push.py            # 飞书推送模块
│   └── scheduler.py              # 定时任务调度
├── 🎨 frontend/                  # 前端界面
│   ├── index.html                # 主页面
│   └── assets/
│       ├── css/reddit-style.css  # Reddit橙色主题
│       └── js/                   # JavaScript模块
├── ⚙️ config/                    # 配置文件
├── 📊 data/                      # 数据库文件
├── 📤 exports/                   # 导出文件
└── 📝 logs/                      # 日志文件
```

## 🐳 Docker部署

### 快速部署
```bash
# 一键部署到云服务器
./deploy.sh

# 生产环境部署
docker-compose -f docker-compose.prod.yml up -d

# 完整部署（包含Nginx）
docker-compose -f docker-compose.full.yml up -d
```

### 管理命令
```bash
# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f

# 更新服务
./update.sh

# 备份数据
./backup.sh

# 停止服务
docker-compose down
```

### 部署配置
- **基础部署**: `docker-compose.yml` - 适合开发和小规模使用
- **生产部署**: `docker-compose.prod.yml` - 适合生产环境
- **完整部署**: `docker-compose.full.yml` - 包含Nginx反向代理

详细部署说明请参考 [DEPLOY.md](DEPLOY.md)

## 🔧 技术架构

```
前端界面 (HTML/CSS/JS) 
    ↓ HTTP API
Flask后端服务
    ↓ 数据存储
SQLite数据库
    ↓ 定时任务
APScheduler调度器
    ↓ 推送集成  
飞书Webhook
```

## 🎯 使用场景

### 👨‍💼 团队协作
- 收集行业相关讨论
- 推送热点内容到团队群
- 定期分享技术动态

### 👨‍🎓 内容研究
- 跟踪特定话题讨论
- 收集用户反馈和观点
- 分析社区趋势

### 👨‍💻 开发者
- 关注技术社区动态
- 收集开源项目讨论
- 跟踪编程语言发展

## 📋 推送格式

推送到飞书的内容格式：
```
time: 2025-05-01 08:11:18
full_text: 📝 标题: Some of my prints!

🔗 链接: https://www.reddit.com/gallery/1kboy05

👤 作者: username
📍 子版块: r/Python
👍 评分: 123 (支持率: 95.0%)
💬 评论数: 45
📅 发布时间: 2025-05-01 03:21:34

💬 评论内容 (45 条):

1. 【user1】 (👍 12) - 2025-05-01 03:41:18
   评论内容...

2. 【user2】 (👍 8) - 2025-05-01 04:15:22
   评论内容...

...所有评论...
```

## ⚙️ 高级功能

### 增量爬取
- 自动检测上次爬取时间
- 只获取新内容
- 避免重复数据

### 历史数据爬取
- 按时间范围爬取
- 支持大量历史数据
- 可跳过已存在内容

### 定时任务
- 每小时增量爬取
- 每2小时自动推送
- 可自定义调度规则

## 🔒 数据安全

- ✅ **本地存储** - 所有数据存储在本地SQLite
- ✅ **API密钥安全** - 配置信息本地保存
- ✅ **无数据上传** - 不向第三方上传用户数据
- ✅ **开源透明** - 完全开源，可审计代码

## 🤝 技术支持

### 常见问题
1. **API配额限制** - Reddit API有每日配额限制
2. **推送失败** - 检查飞书Webhook地址是否正确
3. **爬取缓慢** - 可调整请求延迟设置

### 获取帮助
- 查看应用内帮助文档
- 检查日志文件排查问题
- 确保网络连接正常

## 📄 许可证

本项目采用 MIT 许可证

---

**开始体验Reddit内容爬取和飞书推送！** 🎉

运行 `python3 start.py` 立即开始使用# redditclawer
# redditclawer
