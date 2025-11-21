# 本地开发指南

本文档介绍如何在本地进行Reddit爬虫工具的开发和调试。

## 🚀 快速开始

### 启动开发服务器

```bash
./dev-start.sh
```

服务启动后，访问：
- **前端界面**: http://localhost:5002
- **API接口**: http://localhost:5002/api

### 查看服务状态

```bash
./dev-status.sh
```

### 停止开发服务器

```bash
./dev-stop.sh
```

### 重启开发服务器

```bash
./dev-restart.sh
```

## 📁 项目结构

```
reddit-crawler/
├── backend/                 # 后端代码
│   ├── app.py              # Flask主应用
│   ├── database.py         # 数据库操作
│   ├── reddit_crawler.py   # Reddit爬虫核心
│   ├── feishu_push.py      # 飞书推送
│   ├── scheduler.py        # 定时任务调度
│   ├── config_manager.py   # 配置管理
│   ├── config/             # 配置文件
│   │   └── reddit_config.json
│   └── data/               # 数据库文件
│       └── reddit.db
├── frontend/               # 前端代码
│   ├── index.html         # 主页面
│   └── assets/
│       ├── css/           # 样式文件
│       └── js/            # JavaScript文件
│           ├── app.js              # 主应用逻辑
│           ├── config-manager.js   # 配置管理
│           ├── reddit-api.js       # API调用封装
│           └── ...
├── logs/                   # 日志文件
├── data/                   # 数据文件
├── exports/                # 导出文件
├── run_dev.py             # 开发服务器启动脚本
├── dev-start.sh           # 启动脚本
├── dev-stop.sh            # 停止脚本
├── dev-restart.sh         # 重启脚本
└── dev-status.sh          # 状态查看脚本
```

## 🛠️ 开发工作流

### 1. 修改代码

#### 修改后端代码
修改 `backend/` 目录下的Python文件，Flask的开发模式会自动重载代码（热重载）。

```bash
# 修改后端代码后，Flask会自动重启
# 无需手动操作
```

#### 修改前端代码
修改 `frontend/` 目录下的HTML/CSS/JavaScript文件后，刷新浏览器即可看到效果。

```bash
# 在浏览器中按 Ctrl+F5 强制刷新
```

### 2. 查看日志

开发服务器的日志会实时输出到 `logs/dev.log`：

```bash
# 实时查看日志
tail -f logs/dev.log

# 查看最近的错误
grep ERROR logs/dev.log | tail -20
```

### 3. 调试技巧

#### 后端调试
在代码中添加日志输出：

```python
import logging
logger = logging.getLogger(__name__)

# 在代码中添加调试信息
logger.debug("调试信息")
logger.info("一般信息")
logger.warning("警告信息")
logger.error("错误信息")
```

#### 前端调试
在浏览器中按 `F12` 打开开发者工具：

```javascript
// 在JavaScript代码中添加调试信息
console.log('调试信息:', data);
console.error('错误信息:', error);

// 使用断点调试
debugger;  // 代码会在这里暂停
```

### 4. 测试API

使用 curl 测试API接口：

```bash
# 健康检查
curl http://localhost:5002/api/health | python3 -m json.tool

# 获取配置
curl http://localhost:5002/api/config | python3 -m json.tool

# 获取爬取历史
curl http://localhost:5002/api/crawl-history | python3 -m json.tool

# 获取帖子列表
curl http://localhost:5002/api/posts | python3 -m json.tool
```

## 🔧 常见问题

### 1. 端口被占用

如果提示端口5002被占用，可以：

```bash
# 查看占用端口的进程
lsof -i :5002

# 停止占用端口的进程
./dev-stop.sh

# 或者手动停止
pkill -f "run_dev.py"
```

### 2. Docker服务冲突

开发服务器和Docker服务不能同时运行（端口冲突），需要先停止Docker：

```bash
# 停止Docker服务
docker-compose -f docker-compose.alice.yml down

# 或者使用dev-start.sh会自动停止Docker
./dev-start.sh
```

### 3. 模块导入错误

如果遇到 `ModuleNotFoundError` 或 `ImportError`：

```bash
# 确保使用run_dev.py启动
python3 run_dev.py

# 或者使用启动脚本
./dev-start.sh
```

### 4. 数据库锁定

如果遇到数据库锁定错误：

```bash
# 停止所有使用数据库的进程
./dev-stop.sh
docker-compose -f docker-compose.alice.yml down

# 删除数据库锁文件
rm backend/data/reddit.db-wal
rm backend/data/reddit.db-shm

# 重新启动
./dev-start.sh
```

## 📝 开发规范

### 代码风格

#### Python (后端)
- 使用 PEP 8 代码风格
- 函数和变量使用下划线命名：`get_user_data()`
- 类使用驼峰命名：`RedditCrawler`
- 添加文档字符串和类型提示

```python
def get_user_data(user_id: int) -> dict:
    """
    获取用户数据
    
    Args:
        user_id: 用户ID
        
    Returns:
        包含用户信息的字典
    """
    pass
```

#### JavaScript (前端)
- 使用驼峰命名：`getUserData()`
- 类使用大写驼峰：`ConfigManager`
- 添加JSDoc注释

```javascript
/**
 * 获取用户数据
 * @param {number} userId - 用户ID
 * @returns {Promise<Object>} 用户信息对象
 */
async function getUserData(userId) {
    // ...
}
```

### 提交规范

提交消息格式：

```
<type>: <subject>

<body>

<footer>
```

类型（type）：
- `feat`: 新功能
- `fix`: 修复bug
- `docs`: 文档更新
- `style`: 代码格式调整
- `refactor`: 代码重构
- `test`: 测试相关
- `chore`: 构建/工具相关

示例：

```
feat: 添加爬取历史统计功能

- 新增爬取历史API端点
- 前端展示爬取统计数据
- 添加数据可视化图表

Closes #123
```

## 🚀 部署到生产环境

开发完成并测试通过后，部署到生产环境：

### 1. 更新Docker镜像

```bash
# 停止开发服务器
./dev-stop.sh

# 重新构建Docker镜像
docker-compose -f docker-compose.alice.yml build

# 启动Docker服务
docker-compose -f docker-compose.alice.yml up -d

# 查看日志
docker-compose -f docker-compose.alice.yml logs -f
```

### 2. 验证部署

```bash
# 检查服务状态
docker-compose -f docker-compose.alice.yml ps

# 测试API
curl http://localhost:5002/api/health | python3 -m json.tool

# 访问前端
open http://localhost:5002
```

## 📚 参考资源

- [Flask文档](https://flask.palletsprojects.com/)
- [PRAW (Reddit API)文档](https://praw.readthedocs.io/)
- [APScheduler文档](https://apscheduler.readthedocs.io/)
- [SQLite文档](https://www.sqlite.org/docs.html)

## 💡 提示

1. **修改后端代码**：Flask开发模式会自动重载，无需重启服务器
2. **修改前端代码**：刷新浏览器即可看到效果（Ctrl+F5强制刷新）
3. **查看实时日志**：`tail -f logs/dev.log`
4. **API测试**：使用浏览器开发者工具的Network标签
5. **数据库调试**：使用SQLite客户端工具（如DB Browser for SQLite）

## 🎯 下一步

现在你已经了解了基本的开发流程，可以开始添加新功能了！

如果有任何问题，请查看日志文件或联系开发团队。

祝开发愉快！🎉




