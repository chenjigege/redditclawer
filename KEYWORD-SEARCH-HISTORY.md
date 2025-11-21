# 关键词搜索保存到历史功能

## ✅ 功能说明

关键词搜索现在会自动保存到爬取历史中，用户可以：
- ✅ 查看搜索历史记录
- ✅ 查看搜索了哪些关键词
- ✅ 查看每次搜索找到多少结果
- ✅ 查看搜索在哪些subreddit中进行
- ✅ 每个用户的搜索历史独立隔离

---

## 🔧 实现细节

### 1. **数据库表结构变更**

在 `crawl_history` 表中添加了新字段：

```sql
CREATE TABLE crawl_history (
    ...
    crawl_type TEXT NOT NULL,  -- 新增类型: 'keyword_search'
    search_keyword TEXT,       -- 新增字段: 搜索关键词
    ...
)
```

**crawl_type 类型**:
- `manual` - 手动爬取
- `incremental` - 增量爬取
- `historical` - 历史爬取
- `keyword_search` - **新增：关键词搜索**

---

### 2. **关键词搜索API改造**

`POST /api/search/posts` - 搜索帖子API

**改造前**:
```python
# 使用全局爬虫
posts = reddit_crawler.search_posts(...)

# 可选保存
if save_results:
    db.save_posts_batch(posts)

# 没有记录到历史
```

**改造后**:
```python
# 1. 获取当前用户
user = get_current_user(db)

# 2. 使用用户配置（或默认配置）
if user_config and user_config.get('reddit'):
    reddit_config = user_config.get('reddit', {})
else:
    reddit_config = config_manager.config.get('reddit', {})

# 3. 创建临时爬虫实例
user_crawler = RedditCrawler({'reddit': reddit_config})

# 4. 执行搜索
posts = user_crawler.search_posts(...)

# 5. 保存结果到数据库（带user_id）
new_count, updated_count = db.save_posts_batch(posts, user_id=user_id)

# 6. 记录搜索历史
db.record_crawl_history(
    subreddit=search_target,
    crawl_type='keyword_search',
    posts_found=len(posts),
    new_posts=new_count,
    updated_posts=updated_count,
    user_id=user_id,
    search_keyword=query  # 保存搜索关键词
)
```

---

### 3. **搜索类型支持**

支持三种搜索类型，都会保存到历史：

#### 1) 单个Subreddit搜索
```json
{
  "search_type": "subreddit",
  "subreddit_names": ["python"],
  "query": "machine learning"
}
```

历史记录：
```
subreddit: "python"
crawl_type: "keyword_search"
search_keyword: "machine learning"
```

#### 2) 多个Subreddit搜索
```json
{
  "search_type": "multiple",
  "subreddit_names": ["python", "MachineLearning", "datascience"],
  "query": "neural network"
}
```

历史记录：
```
subreddit: "python+MachineLearning+datascience"
crawl_type: "keyword_search"
search_keyword: "neural network"
```

#### 3) 全站搜索
```json
{
  "search_type": "global",
  "query": "reddit api"
}
```

历史记录：
```
subreddit: "all (全站搜索)"
crawl_type: "keyword_search"
search_keyword: "reddit api"
```

---

## 📊 历史记录展示

### API返回格式

`GET /api/crawl-history` - 获取爬取历史

```json
{
  "success": true,
  "history": [
    {
      "id": 1,
      "crawl_type": "keyword_search",
      "subreddit": "python",
      "search_keyword": "machine learning",
      "posts_found": 50,
      "new_posts": 30,
      "updated_posts": 20,
      "crawled_at": "2025-11-03 17:30:00"
    },
    {
      "id": 2,
      "crawl_type": "manual",
      "subreddit": "programming",
      "search_keyword": null,
      "posts_found": 100,
      "new_posts": 80,
      "updated_posts": 20,
      "crawled_at": "2025-11-03 16:00:00"
    }
  ]
}
```

---

## 🎯 使用场景

### 场景1: 用户搜索并查看历史

**用户Alice**:
1. 登录系统
2. 搜索关键词 "machine learning" 在 r/python
3. 找到50个结果，保存30个新帖子
4. 查看历史 → 看到搜索记录

**历史显示**:
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📍 关键词搜索: "machine learning"
🔍 搜索范围: r/python
📊 找到: 50个帖子 (新增30个)
⏰ 时间: 2025-11-03 17:30
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

### 场景2: 多次搜索同一关键词

**用户Bob**:
1. 第一次搜索 "python tutorial" → 找到 100个结果
2. 第二次搜索 "python tutorial" → 找到 120个结果（有新内容）
3. 查看历史 → 两次搜索记录都保存了

**历史显示**:
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📍 关键词搜索: "python tutorial"
🔍 搜索范围: r/python
📊 找到: 120个帖子 (新增20个, 更新100个)
⏰ 时间: 2025-11-03 18:00
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📍 关键词搜索: "python tutorial"
🔍 搜索范围: r/python
📊 找到: 100个帖子 (新增100个)
⏰ 时间: 2025-11-03 17:30
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

### 场景3: 全站搜索历史

**用户Carol**:
1. 进行全站搜索 "reddit api"
2. 找到 200个结果
3. 查看历史 → 显示为全站搜索

**历史显示**:
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📍 关键词搜索: "reddit api"
🔍 搜索范围: 全站 (all)
📊 找到: 200个帖子 (新增150个)
⏰ 时间: 2025-11-03 19:00
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

## 🔒 用户隔离

每个用户的搜索历史是独立的：

**用户A**:
- 搜索 "python" → 保存到 user_id=1
- 查看历史 → 只看到自己的搜索

**用户B**:
- 搜索 "java" → 保存到 user_id=2
- 查看历史 → 只看到自己的搜索

**互不干扰** ✅

---

## 📋 前端显示建议

### 爬取历史页面

```html
<div class="history-item keyword-search">
  <div class="history-header">
    <span class="history-type">🔍 关键词搜索</span>
    <span class="history-time">2025-11-03 17:30</span>
  </div>
  
  <div class="history-content">
    <div class="search-keyword">
      关键词: "machine learning"
    </div>
    <div class="search-target">
      搜索范围: r/python
    </div>
    <div class="search-results">
      找到 50个帖子，新增 30个
    </div>
  </div>
</div>
```

### 区分爬取类型

```javascript
function renderHistoryItem(item) {
  if (item.crawl_type === 'keyword_search') {
    // 关键词搜索
    return `
      🔍 关键词搜索: "${item.search_keyword}"
      范围: ${item.subreddit}
      结果: ${item.posts_found}个
    `;
  } else if (item.crawl_type === 'manual') {
    // 手动爬取
    return `
      📥 手动爬取: r/${item.subreddit}
      结果: ${item.posts_found}个
    `;
  }
  // ... 其他类型
}
```

---

## ✅ 改造内容总结

### Backend API (`backend/app.py`)
- ✅ `api_search_posts()` - 添加用户认证
- ✅ 使用用户配置（或默认配置）
- ✅ 保存搜索结果带user_id
- ✅ 记录搜索历史带search_keyword

### Database (`backend/database.py`)
- ✅ `crawl_history` 表添加 `search_keyword` 字段
- ✅ `record_crawl_history()` 支持 `search_keyword` 参数
- ✅ `get_crawl_history_by_subreddit()` 返回 `search_keyword`

---

## 🎉 总结

**功能**:
- ✅ 关键词搜索自动保存到历史
- ✅ 记录搜索关键词
- ✅ 记录搜索范围（单个/多个/全站）
- ✅ 记录搜索结果数量
- ✅ 用户隔离

**优点**:
- ✅ 用户可以回顾搜索历史
- ✅ 避免重复搜索相同关键词
- ✅ 追踪搜索效果
- ✅ 所有搜索类型统一处理

**使用**:
- 搜索关键词 → 自动保存
- 查看历史 → 看到搜索记录
- 区分类型 → keyword_search vs manual

🎊 **现在关键词搜索会默认保存到爬取历史！**




