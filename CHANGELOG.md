# 更新日志

## [版本 2.1.0] - 2025-11-03

### ✨ 新功能

1. **用户系统**
   - 添加了邮箱/密码登录功能
   - 每个用户独立管理自己的爬取数据和配置
   - 默认密码：123

2. **配置隔离**
   - Reddit配置：默认统一配置，支持用户自定义修改
   - 飞书推送配置：每个用户独立配置自己的Webhook
   - 调度器配置：每个用户独立配置

3. **数据隔离**
   - 爬取历史按用户隔离
   - 推送历史按用户隔离
   - 历史数据（user_id=0）所有用户可见和推送

4. **搜索历史功能**
   - 关键词搜索结果自动保存到爬取历史
   - 历史页面显示搜索关键词
   - 支持详细视图和分组视图切换
   - 默认勾选"保存搜索结果到数据库"

### 🐛 Bug修复

1. **配置问题修复**
   - 修复了关键词搜索失败的问题（缺少crawler配置）
   - 修复了主题爬取无数据的问题（crawl_history表缺少字段）
   - 修复了飞书配置显示"未配置"的问题（enabled状态检查逻辑）

2. **权限问题修复**
   - 修复了历史数据无法推送的问题（user_id权限检查）
   - 修复了推送配置保存后消失的问题（缺少commit）

3. **数据库修复**
   - 为posts表添加user_id字段
   - 为comments表添加user_id字段
   - 为crawl_history表添加user_id和search_keyword字段

### 🔧 改进

1. **前端优化**
   - 爬取历史支持详细视图（显示每条记录的搜索关键词）
   - 飞书状态检查优化（只检查webhook_url，不检查enabled）
   - 搜索结果默认保存到数据库

2. **后端优化**
   - 推送API支持用户隔离
   - 手动推送时忽略enabled状态（用户明确点击了推送按钮）
   - 配置API支持详细列表和分组列表两种视图

3. **部署优化**
   - 添加update-docker.sh更新脚本
   - 优化Docker构建过程
   - 添加详细的日志输出

### 📊 数据库变更

```sql
-- 添加user_id到posts表
ALTER TABLE posts ADD COLUMN user_id INTEGER NOT NULL DEFAULT 0;

-- 添加user_id到comments表
ALTER TABLE comments ADD COLUMN user_id INTEGER NOT NULL DEFAULT 0;

-- 添加user_id到crawl_history表
ALTER TABLE crawl_history ADD COLUMN user_id INTEGER NOT NULL DEFAULT 0;

-- 添加search_keyword到crawl_history表
ALTER TABLE crawl_history ADD COLUMN search_keyword TEXT;
```

### 🔄 API变更

1. **新增用户认证API**
   - `POST /api/auth/register` - 用户注册
   - `POST /api/auth/login` - 用户登录
   - `POST /api/auth/logout` - 用户登出
   - `GET /api/auth/user` - 获取当前用户信息

2. **修改配置API**
   - `GET /api/config` - 支持用户隔离，返回用户自定义配置或默认配置
   - `PUT /api/config` - 保存用户配置到数据库
   - `POST /api/config/feishu` - 保存飞书配置到数据库

3. **修改爬取历史API**
   - `GET /api/crawl-history?view=detailed` - 获取详细历史列表
   - `GET /api/crawl-history?view=grouped` - 获取分组统计（默认）

4. **修改推送API**
   - 所有推送API现在支持用户隔离
   - 手动推送时强制启用（忽略enabled状态）

### 📝 文档

- 添加`CHANGELOG.md`更新日志
- 添加`update-docker.sh`部署脚本
- 添加`CONFIG-ISOLATION-GUIDE.md`配置隔离指南
- 添加`PUSH-ISOLATION-SUMMARY.md`推送隔离总结
- 添加`DEFAULT-CONFIG-SUPPORT.md`默认配置支持说明
- 添加`KEYWORD-SEARCH-HISTORY.md`搜索历史功能说明

### ⚙️ 部署说明

**本地开发**：
```bash
python3 run_dev.py
```

**Docker部署**：
```bash
./update-docker.sh
```

**Docker Compose**：
```bash
docker-compose build --no-cache
docker-compose up -d
```

### 🎯 下一步计划

- [ ] 添加用户权限管理
- [ ] 添加数据导出功能
- [ ] 添加更多爬取类型支持
- [ ] 添加数据可视化图表
- [ ] 添加邮件通知功能

---

## [版本 2.0.0] - 2025-10-22

### ✨ 初始版本

- Reddit爬虫基本功能
- 飞书推送功能
- 定时任务调度
- 前端UI界面
- Docker容器化部署




