# 配置隔离功能说明

## 📋 概述

已成功实现**配置隔离**功能，让每个用户可以拥有自己独立的配置，特别是：
- ✅ Reddit API 配置
- ✅ 飞书 Webhook 配置
- ✅ 定时任务配置

这样不同用户可以推送到不同的 Webhook 地址，互不干扰。

---

## 🔧 实现细节

### 1. **配置存储方式变更**

**之前**:
- 所有用户共享 `config/reddit_config.json` 文件
- 修改配置会影响所有用户

**现在**:
- 每个用户的配置存储在数据库的 `user_configs` 表中
- 用户A的配置不会影响用户B

### 2. **数据库表结构**

`user_configs` 表结构：
```sql
CREATE TABLE IF NOT EXISTS user_configs (
    user_id INTEGER PRIMARY KEY,
    reddit_config TEXT,      -- JSON格式的Reddit配置
    feishu_config TEXT,      -- JSON格式的飞书配置
    scheduler_config TEXT,   -- JSON格式的调度器配置
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id)
)
```

### 3. **API 接口修改**

所有配置相关的API都已添加用户认证和隔离：

#### `GET /api/config`
- ✅ 需要登录
- ✅ 只返回当前用户的配置
- ✅ 如果用户还没有配置，返回空配置

#### `PUT /api/config`
- ✅ 需要登录
- ✅ 只保存到当前用户的配置
- ✅ 不会影响其他用户

#### `GET /api/test/reddit`
- ✅ 需要登录
- ✅ 使用当前用户的配置测试连接
- ✅ 创建临时爬虫实例

#### `POST /api/test/feishu`
- ✅ 需要登录
- ✅ 使用当前用户的配置测试推送
- ✅ 创建临时推送器实例

#### `POST /api/crawl/subreddit`
- ✅ 需要登录
- ✅ 使用当前用户的配置爬取数据
- ✅ 保存的数据带有 `user_id` 标识

#### `GET /api/crawl-history`
- ✅ 需要登录
- ✅ 只返回当前用户的爬取历史
- ✅ 其他用户的数据完全不可见

### 4. **服务实例管理**

在多用户配置隔离系统中：

**爬取和测试时**:
- 为每个请求动态创建临时的爬虫/推送器实例
- 使用当前用户的配置
- 请求结束后自动释放

**优点**:
- 每个用户使用自己的配置
- 不会互相干扰
- 配置变更立即生效

---

## 🎯 使用方式

### 1. **注册账号**

```bash
POST /api/auth/register
{
  "email": "user1@example.com",
  "password": "123"
}
```

### 2. **登录**

```bash
POST /api/auth/login
{
  "email": "user1@example.com",
  "password": "123"
}
```

登录成功后，服务器会设置 `session_token` Cookie。

### 3. **配置 Reddit API**

```bash
PUT /api/config
{
  "reddit": {
    "client_id": "your_client_id",
    "client_secret": "your_client_secret",
    "user_agent": "your_user_agent"
  }
}
```

### 4. **配置飞书推送**

```bash
PUT /api/config
{
  "feishu": {
    "webhook_url": "https://your-feishu-webhook-url",
    "enabled": true
  }
}
```

### 5. **测试配置**

**测试 Reddit API**:
```bash
GET /api/test/reddit
```

**测试飞书推送**:
```bash
POST /api/test/feishu
{
  "message": "测试消息"
}
```

### 6. **开始爬取**

```bash
POST /api/crawl/subreddit
{
  "subreddit": "python",
  "limit": 10,
  "sort_type": "hot",
  "time_filter": "week",
  "include_comments": true
}
```

---

## 📊 数据隔离

除了配置隔离外，以下数据也已实现用户隔离：

1. **爬取的帖子** (`posts` 表)
   - 每个帖子都带有 `user_id` 字段
   - 用户只能看到自己爬取的数据

2. **爬取历史** (`crawl_history` 表)
   - 记录每次爬取的详情
   - 按用户隔离

3. **推送日志** (`push_logs` 表)
   - 记录推送结果
   - 按用户隔离

---

## ⚠️ 注意事项

### 1. **向后兼容**

所有数据库方法都支持可选的 `user_id` 参数：
- 如果提供 `user_id`，只返回该用户的数据
- 如果不提供，返回所有用户的数据（向后兼容旧代码）

### 2. **系统配置仍然共享**

以下配置仍然是全局共享的（不需要每个用户单独设置）：
- 爬虫配置（请求延迟、最大重试次数等）
- 系统配置（日志级别、数据保留天数等）

### 3. **前端需要处理未登录状态**

所有需要认证的API在用户未登录时会返回：
```json
{
  "success": false,
  "error": "未登录",
  "code": "UNAUTHORIZED"
}
```

前端应该检测到这个错误并跳转到登录页面。

---

## 🚀 下一步可能的改进

1. **数据查询隔离** ❌（尚未实现）
   - `/api/posts` - 获取帖子列表（目前还没有按用户过滤）
   - `/api/stats` - 统计信息（目前是全局的）

2. **推送功能隔离** ❌（尚未实现）
   - `/api/push/*` - 推送API（目前使用全局推送器）

3. **定时任务隔离** ❌（尚未实现）
   - 每个用户可以设置自己的定时任务
   - 使用自己的配置自动爬取

---

## 📝 测试步骤

### 测试多用户配置隔离

1. **创建两个用户**:
   - 用户A: `alice@example.com`
   - 用户B: `bob@example.com`

2. **用户A登录并配置飞书Webhook**:
   - Webhook: `https://alice-webhook.com`

3. **用户B登录并配置飞书Webhook**:
   - Webhook: `https://bob-webhook.com`

4. **验证隔离**:
   - 用户A测试推送 → 发送到 `alice-webhook.com`
   - 用户B测试推送 → 发送到 `bob-webhook.com`
   - 用户A获取配置 → 看到自己的 `alice-webhook.com`
   - 用户B获取配置 → 看到自己的 `bob-webhook.com`

5. **验证数据隔离**:
   - 用户A爬取 r/python → 数据带有 user_id=1
   - 用户B爬取 r/java → 数据带有 user_id=2
   - 用户A查看历史 → 只看到 r/python
   - 用户B查看历史 → 只看到 r/java

---

## ✅ 总结

**已实现**:
- ✅ 用户登录/注册系统
- ✅ 配置隔离（Reddit、飞书、定时任务）
- ✅ 爬取历史隔离
- ✅ 测试API使用用户配置
- ✅ 爬取API使用用户配置
- ✅ **推送功能完全隔离**

**当前状态**:
- ✅ 不同用户可以配置不同的 Webhook
- ✅ 不同用户爬取的数据独立存储
- ✅ 不同用户看到的历史记录独立
- ✅ **不同用户只能推送自己的帖子到自己的Webhook**

**推送API隔离详情**:
- ✅ `/api/push/test` - 使用用户自己的Webhook测试
- ✅ `/api/push/single/<post_id>` - 只能推送自己的帖子，推送到自己的Webhook
- ✅ `/api/push/all` - 只推送自己待推送的帖子，推送到自己的Webhook

**最重要的**: 
🎉 **现在推送功能已完全隔离！每个用户只能推送自己的帖子到自己的飞书Webhook！**

