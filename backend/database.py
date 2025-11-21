"""
Reddit爬虫数据库管理模块
支持增量记录、时间区间爬取、推送状态跟踪
"""

import sqlite3
import json
import time
from datetime import datetime, timezone
from typing import List, Dict, Optional, Tuple
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

class RedditDatabase:
    def __init__(self, db_path: str = "data/reddit.db"):
        self.db_path = db_path
        # 确保数据目录存在
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.init_database()
    
    def get_connection(self):
        """获取数据库连接（优化版）"""
        conn = sqlite3.connect(
            self.db_path,
            timeout=30.0,  # 30秒超时
            check_same_thread=False  # 允许多线程访问
        )
        conn.row_factory = sqlite3.Row  # 使返回结果可以通过列名访问
        
        # 优化数据库性能和并发
        conn.execute("PRAGMA journal_mode=WAL")  # 启用WAL模式，允许并发读取
        conn.execute("PRAGMA busy_timeout=30000")  # 30秒忙等待
        conn.execute("PRAGMA synchronous=NORMAL")  # 性能优化
        conn.execute("PRAGMA cache_size=10000")  # 增加缓存
        conn.execute("PRAGMA temp_store=MEMORY")  # 临时表存储在内存
        conn.execute("PRAGMA mmap_size=268435456")  # 启用内存映射，256MB
        conn.execute("PRAGMA optimize")  # 自动优化查询
        
        return conn
    
    def init_database(self):
        """初始化数据库表结构"""
        with self.get_connection() as conn:
            # 用户表
            conn.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_login_at TIMESTAMP NULL,
                    is_active BOOLEAN DEFAULT 1
                )
            ''')
            
            # 用户会话表
            conn.execute('''
                CREATE TABLE IF NOT EXISTS user_sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    session_token TEXT UNIQUE NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP NOT NULL,
                    last_activity_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            ''')
            
            # 用户配置表
            conn.execute('''
                CREATE TABLE IF NOT EXISTS user_configs (
                    user_id INTEGER PRIMARY KEY,
                    reddit_config TEXT,  -- JSON格式的Reddit配置
                    feishu_config TEXT,  -- JSON格式的飞书配置
                    scheduler_config TEXT,  -- JSON格式的调度器配置
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            ''')
            
            # 帖子表
            conn.execute('''
                CREATE TABLE IF NOT EXISTS posts (
                    id TEXT PRIMARY KEY,
                    user_id INTEGER NOT NULL DEFAULT 0,
                    title TEXT NOT NULL,
                    content TEXT,
                    author TEXT,
                    subreddit TEXT NOT NULL,
                    score INTEGER DEFAULT 0,
                    upvote_ratio REAL DEFAULT 0.0,
                    num_comments INTEGER DEFAULT 0,
                    created_utc INTEGER NOT NULL,
                    url TEXT,
                    permalink TEXT NOT NULL,
                    
                    -- 增量记录字段
                    first_crawled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    comments_crawled BOOLEAN DEFAULT 0,
                    comments_count_when_crawled INTEGER DEFAULT 0,
                    
                    -- 推送状态
                    push_status TEXT DEFAULT 'pending',
                    pushed_at TIMESTAMP NULL,
                    push_retry_count INTEGER DEFAULT 0,
                    feishu_message_id TEXT NULL,
                    
                    -- 元数据
                    metadata TEXT,  -- JSON字符串存储额外信息
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            ''')
            
            # 评论表 (存储所有评论)
            conn.execute('''
                CREATE TABLE IF NOT EXISTS comments (
                    id TEXT PRIMARY KEY,
                    post_id TEXT NOT NULL,
                    parent_id TEXT,
                    author TEXT,
                    body TEXT,
                    score INTEGER DEFAULT 0,
                    created_utc INTEGER NOT NULL,
                    depth INTEGER DEFAULT 0,
                    is_submitter BOOLEAN DEFAULT 0,
                    crawled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (post_id) REFERENCES posts (id)
                )
            ''')
            
            # 爬取历史表 (增量控制)
            conn.execute('''
                CREATE TABLE IF NOT EXISTS crawl_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL DEFAULT 0,
                    subreddit TEXT NOT NULL,
                    crawl_type TEXT NOT NULL,  -- 'historical', 'incremental', 'manual', 'keyword_search'
                    time_range_start INTEGER,
                    time_range_end INTEGER,
                    posts_found INTEGER DEFAULT 0,
                    new_posts INTEGER DEFAULT 0,
                    updated_posts INTEGER DEFAULT 0,
                    comments_crawled INTEGER DEFAULT 0,
                    success BOOLEAN DEFAULT 1,
                    error_message TEXT,
                    search_keyword TEXT,  -- 搜索关键词（用于keyword_search类型）
                    crawled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            ''')
            
            # 推送日志表
            conn.execute('''
                CREATE TABLE IF NOT EXISTS push_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL DEFAULT 0,
                    post_id TEXT,
                    push_type TEXT NOT NULL,  -- 'single', 'batch', 'scheduled'
                    status TEXT NOT NULL,     -- 'success', 'failed', 'retry'
                    error_message TEXT,
                    response_data TEXT,       -- 推送响应数据
                    pushed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (id),
                    FOREIGN KEY (post_id) REFERENCES posts (id)
                )
            ''')
            
            # 定时任务配置表
            conn.execute('''
                CREATE TABLE IF NOT EXISTS scheduled_tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    task_type TEXT NOT NULL,  -- 'crawl', 'push'
                    subreddit TEXT,
                    schedule_expression TEXT, -- cron表达式或间隔
                    is_active BOOLEAN DEFAULT 1,
                    last_run_at TIMESTAMP,
                    next_run_at TIMESTAMP,
                    config TEXT,              -- JSON配置
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 创建主题配置表
            conn.execute('''
                CREATE TABLE IF NOT EXISTS theme_configs (
                    theme_id TEXT PRIMARY KEY,
                    theme_name TEXT NOT NULL,
                    theme_description TEXT,
                    theme_icon TEXT,
                    theme_color TEXT,
                    subreddits TEXT, -- JSON: ["eufyMakeOfficial", "lego"]
                    is_active INTEGER DEFAULT 1,
                    sort_order INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 创建用户主题偏好表
            conn.execute('''
                CREATE TABLE IF NOT EXISTS user_theme_preferences (
                    user_id TEXT DEFAULT 'default',
                    preferred_theme TEXT,
                    theme_order TEXT, -- JSON: 主题显示顺序
                    last_viewed_theme TEXT,
                    comparison_themes TEXT, -- JSON: 对比模式选中的主题
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (user_id)
                )
            ''')
            
            # 为现有表添加主题标记字段
            try:
                conn.execute('ALTER TABLE posts ADD COLUMN theme_tag TEXT DEFAULT "default"')
            except sqlite3.OperationalError:
                pass  # 字段已存在
                
            try:
                conn.execute('ALTER TABLE comments ADD COLUMN theme_tag TEXT DEFAULT "default"')
            except sqlite3.OperationalError:
                pass  # 字段已存在
            
            # 创建索引
            self._create_indexes(conn)
            
            # 插入默认主题配置
            self._insert_default_themes(conn)
            
            logger.info("数据库初始化完成")
    
    def _create_indexes(self, conn):
        """创建数据库索引"""
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_posts_subreddit ON posts (subreddit)",
            "CREATE INDEX IF NOT EXISTS idx_posts_created_utc ON posts (created_utc)",
            "CREATE INDEX IF NOT EXISTS idx_posts_push_status ON posts (push_status)",
            "CREATE INDEX IF NOT EXISTS idx_posts_last_updated ON posts (last_updated_at)",
            "CREATE INDEX IF NOT EXISTS idx_posts_theme_tag ON posts (theme_tag)",
            "CREATE INDEX IF NOT EXISTS idx_comments_post_id ON comments (post_id)",
            "CREATE INDEX IF NOT EXISTS idx_comments_parent_id ON comments (parent_id)",
            "CREATE INDEX IF NOT EXISTS idx_comments_theme_tag ON comments (theme_tag)",
            "CREATE INDEX IF NOT EXISTS idx_crawl_history_subreddit ON crawl_history (subreddit)",
            "CREATE INDEX IF NOT EXISTS idx_push_logs_post_id ON push_logs (post_id)",
            "CREATE INDEX IF NOT EXISTS idx_theme_configs_active ON theme_configs (is_active)"
        ]
        
        for index_sql in indexes:
            conn.execute(index_sql)
    
    def _insert_default_themes(self, conn):
        """插入默认主题配置"""
        default_themes = [
            ('all', '全部主题', '显示所有子版块的数据', '🏠', '#007bff', '[]', 1, 0),
            ('eufyMake', 'eufyMake', 'eufyMakeOfficial 子版块数据', '🎯', '#28a745', '["eufyMakeOfficial"]', 1, 1),
            ('lego', 'lego', 'lego 子版块数据', '🧱', '#ffc107', '["lego"]', 1, 2),
            ('xToolOfficial', 'xTool', 'xToolOfficial 子版块数据', '🔧', '#17a2b8', '["xToolOfficial"]', 1, 3),
            ('cricut', 'cricut', 'cricut 子版块数据', '✂️', '#6f42c1', '["cricut"]', 1, 4)
        ]
        
        cursor = conn.cursor()
        cursor.executemany('''
            INSERT OR IGNORE INTO theme_configs 
            (theme_id, theme_name, theme_description, theme_icon, theme_color, subreddits, is_active, sort_order)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', default_themes)
        
        # 插入默认用户偏好
        cursor.execute('''
            INSERT OR IGNORE INTO user_theme_preferences 
            (user_id, preferred_theme, last_viewed_theme)
            VALUES ('default', 'all', 'all')
        ''')
        
        conn.commit()
    
    # ==================== 帖子管理 ====================
    
    def save_post(self, post_data: Dict) -> bool:
        """保存单个帖子"""
        try:
            with self.get_connection() as conn:
                # 检查帖子是否已存在
                existing = conn.execute(
                    "SELECT id, num_comments FROM posts WHERE id = ?", 
                    (post_data['id'],)
                ).fetchone()
                
                # 自动检测主题标签
                theme_tag = self.detect_theme_tag(post_data)
                
                if existing:
                    # 更新现有帖子
                    conn.execute('''
                        UPDATE posts SET
                            title = ?, content = ?, score = ?, upvote_ratio = ?,
                            num_comments = ?, last_updated_at = CURRENT_TIMESTAMP,
                            metadata = ?, theme_tag = ?
                        WHERE id = ?
                    ''', (
                        post_data['title'],
                        post_data.get('content', ''),
                        post_data['score'],
                        post_data['upvote_ratio'],
                        post_data['num_comments'],
                        json.dumps(post_data.get('metadata', {})),
                        theme_tag,
                        post_data['id']
                    ))
                    logger.debug(f"更新帖子: {post_data['id']}, 主题: {theme_tag}")
                else:
                    # 插入新帖子
                    conn.execute('''
                        INSERT INTO posts (
                            id, title, content, author, subreddit, score, 
                            upvote_ratio, num_comments, created_utc, url, 
                            permalink, metadata, theme_tag
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        post_data['id'],
                        post_data['title'],
                        post_data.get('content', ''),
                        post_data['author'],
                        post_data['subreddit'],
                        post_data['score'],
                        post_data['upvote_ratio'],
                        post_data['num_comments'],
                        post_data['created_utc'],
                        post_data.get('url', ''),
                        post_data['permalink'],
                        json.dumps(post_data.get('metadata', {})),
                        theme_tag
                    ))
                    logger.debug(f"新增帖子: {post_data['id']}, 主题: {theme_tag}")
                
                return True
        except Exception as e:
            logger.error(f"保存帖子失败 {post_data.get('id', 'unknown')}: {e}")
            return False
    
    def save_posts_batch(self, posts: List[Dict], user_id: int = 0) -> Tuple[int, int]:
        """批量保存帖子（支持用户隔离）"""
        new_count = 0
        updated_count = 0
        
        try:
            with self.get_connection() as conn:
                for post_data in posts:
                    existing = conn.execute(
                        "SELECT id FROM posts WHERE id = ?", 
                        (post_data['id'],)
                    ).fetchone()
                    
                    if existing:
                        updated_count += 1
                    else:
                        new_count += 1
                    
                    # 添加user_id到post_data
                    post_data['user_id'] = user_id
                    self.save_post(post_data)
                
                logger.info(f"用户 {user_id} 批量保存帖子完成: 新增 {new_count}, 更新 {updated_count}")
                return new_count, updated_count
                
        except Exception as e:
            logger.error(f"批量保存帖子失败: {e}")
            return 0, 0
    
    def get_posts(self, subreddit: str = None, limit: int = 100, 
                  push_status: str = None, order_by: str = "created_utc DESC") -> List[Dict]:
        """获取帖子列表"""
        try:
            with self.get_connection() as conn:
                sql = "SELECT * FROM posts"
                params = []
                conditions = []
                
                if subreddit:
                    conditions.append("subreddit = ?")
                    params.append(subreddit)
                
                if push_status and push_status != 'all':
                    conditions.append("push_status = ?")
                    params.append(push_status)
                
                if conditions:
                    sql += " WHERE " + " AND ".join(conditions)
                
                sql += f" ORDER BY {order_by} LIMIT ?"
                params.append(limit)
                
                # 调试日志
                logger.info(f"执行SQL: {sql}")
                logger.info(f"参数: {params}")
                
                rows = conn.execute(sql, params).fetchall()
                result = [dict(row) for row in rows]
                logger.info(f"返回 {len(result)} 条记录")
                return result
                
        except Exception as e:
            logger.error(f"获取帖子列表失败: {e}")
            return []
    
    def get_posts_count(self, subreddit: str = None, push_status: str = None) -> int:
        """获取帖子总数"""
        try:
            with self.get_connection() as conn:
                sql = "SELECT COUNT(*) as count FROM posts"
                params = []
                conditions = []
                
                if subreddit:
                    conditions.append("subreddit = ?")
                    params.append(subreddit)
                
                if push_status and push_status != 'all':
                    conditions.append("push_status = ?")
                    params.append(push_status)
                
                if conditions:
                    sql += " WHERE " + " AND ".join(conditions)
                
                # 调试日志
                logger.info(f"get_posts_count SQL: {sql}")
                logger.info(f"get_posts_count 参数: {params}")
                
                result = conn.execute(sql, params).fetchone()
                count = result['count'] if result else 0
                logger.info(f"get_posts_count 返回: {count}")
                return count
                
        except Exception as e:
            logger.error(f"获取帖子总数失败: {e}")
            return 0
    
    def get_posts_paginated(self, subreddit: str = None, offset: int = 0, 
                            limit: int = 50, push_status: str = None, 
                            order_by: str = "created_utc DESC") -> List[Dict]:
        """获取分页的帖子列表"""
        try:
            with self.get_connection() as conn:
                sql = "SELECT * FROM posts"
                params = []
                conditions = []
                
                if subreddit:
                    conditions.append("subreddit = ?")
                    params.append(subreddit)
                
                if push_status and push_status != 'all':
                    conditions.append("push_status = ?")
                    params.append(push_status)
                
                if conditions:
                    sql += " WHERE " + " AND ".join(conditions)
                
                sql += f" ORDER BY {order_by} LIMIT ? OFFSET ?"
                params.extend([limit, offset])
                
                logger.info(f"执行分页SQL: {sql}, 参数: {params}")
                
                rows = conn.execute(sql, params).fetchall()
                result = [dict(row) for row in rows]
                logger.info(f"返回 {len(result)} 条记录 (第 {offset//limit + 1} 页)")
                return result
                
        except Exception as e:
            logger.error(f"获取分页帖子列表失败: {e}")
            return []
    
    def get_subreddits(self) -> List[Dict]:
        """获取所有subreddit及其帖子数量"""
        try:
            with self.get_connection() as conn:
                sql = """
                SELECT 
                    subreddit,
                    COUNT(*) as count,
                    MAX(created_utc) as latest_post
                FROM posts 
                GROUP BY subreddit 
                ORDER BY count DESC
                """
                
                rows = conn.execute(sql).fetchall()
                result = [dict(row) for row in rows]
                logger.info(f"返回 {len(result)} 个subreddit")
                return result
                
        except Exception as e:
            logger.error(f"获取subreddit列表失败: {e}")
            return []
    
    def get_post_by_id(self, post_id: str) -> Optional[Dict]:
        """根据ID获取帖子详情"""
        try:
            with self.get_connection() as conn:
                row = conn.execute(
                    "SELECT * FROM posts WHERE id = ?", 
                    (post_id,)
                ).fetchone()
                return dict(row) if row else None
        except Exception as e:
            logger.error(f"获取帖子详情失败 {post_id}: {e}")
            return None
    
    # ==================== 评论管理 ====================
    
    def save_comments(self, post_id: str, comments: List[Dict]) -> int:
        """保存帖子的所有评论"""
        saved_count = 0
        
        try:
            with self.get_connection() as conn:
                # 获取帖子的主题标签
                post_theme = conn.execute(
                    "SELECT theme_tag FROM posts WHERE id = ?", 
                    (post_id,)
                ).fetchone()
                theme_tag = post_theme[0] if post_theme else 'default'
                
                # 先删除现有评论（如果需要完全重新爬取）
                # conn.execute("DELETE FROM comments WHERE post_id = ?", (post_id,))
                
                for comment in comments:
                    # 检查评论是否已存在
                    existing = conn.execute(
                        "SELECT id FROM comments WHERE id = ?",
                        (comment['id'],)
                    ).fetchone()
                    
                    if not existing:
                        conn.execute('''
                            INSERT INTO comments (
                                id, post_id, parent_id, author, body, score,
                                created_utc, depth, is_submitter, theme_tag
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ''', (
                            comment['id'],
                            post_id,
                            comment.get('parent_id'),
                            comment['author'],
                            comment['body'],
                            comment['score'],
                            comment['created_utc'],
                            comment.get('depth', 0),
                            comment.get('is_submitter', False),
                            theme_tag
                        ))
                        saved_count += 1
                
                # 更新帖子的评论爬取状态
                conn.execute('''
                    UPDATE posts SET 
                        comments_crawled = 1,
                        comments_count_when_crawled = ?,
                        last_updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                ''', (len(comments), post_id))
                
                logger.info(f"保存评论完成 {post_id}: {saved_count} 条新评论")
                return saved_count
                
        except Exception as e:
            logger.error(f"保存评论失败 {post_id}: {e}")
            return 0
    
    def get_post_comments(self, post_id: str, order_by: str = "score DESC") -> List[Dict]:
        """获取帖子的所有评论"""
        try:
            with self.get_connection() as conn:
                rows = conn.execute(f'''
                    SELECT * FROM comments 
                    WHERE post_id = ? 
                    ORDER BY {order_by}
                ''', (post_id,)).fetchall()
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"获取评论失败 {post_id}: {e}")
            return []
    
    # ==================== 推送状态管理 ====================
    
    def update_push_status(self, post_id: str, status: str, 
                          message_id: str = None, error: str = None) -> bool:
        """更新帖子推送状态"""
        try:
            with self.get_connection() as conn:
                if status == 'pushed':
                    conn.execute('''
                        UPDATE posts SET 
                            push_status = ?, 
                            pushed_at = CURRENT_TIMESTAMP,
                            feishu_message_id = ?
                        WHERE id = ?
                    ''', (status, message_id, post_id))
                elif status == 'failed':
                    conn.execute('''
                        UPDATE posts SET 
                            push_status = ?, 
                            push_retry_count = push_retry_count + 1
                        WHERE id = ?
                    ''', (status, post_id))
                else:
                    conn.execute('''
                        UPDATE posts SET push_status = ? WHERE id = ?
                    ''', (status, post_id))
                
                # 异步记录推送日志，避免数据库锁定
                import threading
                threading.Thread(
                    target=self.log_push_attempt, 
                    args=(post_id, status, error),
                    daemon=True
                ).start()
                return True
                
        except Exception as e:
            logger.error(f"更新推送状态失败 {post_id}: {e}")
            return False
    
    def get_pending_posts(self, limit: int = None) -> List[Dict]:
        """获取待推送的帖子
        Args:
            limit: 获取数量限制，None表示获取所有
        """
        if limit is None:
            # 获取所有待推送的帖子
            limit = 10000  # 设置一个很大的数字作为上限
        return self.get_posts(push_status='pending', limit=limit)
    
    def get_pending_posts_by_subreddit(self, subreddit: str = None, limit: int = None, user_id: int = None) -> List[Dict]:
        """获取指定subreddit的待推送帖子（支持用户隔离）
        Args:
            subreddit: subreddit名称，None表示所有
            limit: 获取数量限制，None表示获取所有
            user_id: 用户ID，用于过滤用户自己的帖子
        """
        if limit is None:
            limit = 10000  # 设置一个很大的数字作为上限
        
        try:
            with self.get_connection() as conn:
                sql = "SELECT * FROM posts WHERE push_status = 'pending'"
                params = []
                
                if subreddit:
                    sql += " AND subreddit = ?"
                    params.append(subreddit)
                
                if user_id is not None:
                    sql += " AND user_id = ?"
                    params.append(user_id)
                
                sql += " ORDER BY created_utc DESC LIMIT ?"
                params.append(limit)
                
                rows = conn.execute(sql, params).fetchall()
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"获取待推送帖子失败: {e}")
            return []
    
    def log_push_attempt(self, post_id: str, status: str, error: str = None, 
                        push_type: str = 'single', response_data: str = None):
        """记录推送尝试（异步，避免数据库锁定）"""
        try:
            # 使用单独的连接避免锁定
            conn = sqlite3.connect(
                self.db_path,
                timeout=10.0,
                check_same_thread=False
            )
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=10000")
            
            conn.execute('''
                INSERT INTO push_logs (
                    post_id, push_type, status, error_message, response_data
                ) VALUES (?, ?, ?, ?, ?)
            ''', (post_id, push_type, status, error, response_data))
            
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"记录推送日志失败: {e}")
    
    def record_push_log(self, user_id: int, post_id: str, push_type: str, status: str, 
                       error: str = None, response_data: str = None):
        """记录推送日志（支持用户隔离）"""
        try:
            with self.get_connection() as conn:
                conn.execute('''
                    INSERT INTO push_logs (
                        user_id, post_id, push_type, status, error_message, response_data
                    ) VALUES (?, ?, ?, ?, ?, ?)
                ''', (user_id, post_id, push_type, status, error, response_data))
                conn.commit()
        except Exception as e:
            logger.error(f"记录推送日志失败: {e}")
    
    # ==================== 增量爬取支持 ====================
    
    def get_last_crawl_time(self, subreddit: str, crawl_type: str = 'incremental') -> Optional[int]:
        """获取最后爬取时间"""
        try:
            with self.get_connection() as conn:
                row = conn.execute('''
                    SELECT MAX(time_range_end) as last_time
                    FROM crawl_history 
                    WHERE subreddit = ? AND crawl_type = ? AND success = 1
                ''', (subreddit, crawl_type)).fetchone()
                
                return row['last_time'] if row and row['last_time'] else None
        except Exception as e:
            logger.error(f"获取最后爬取时间失败: {e}")
            return None
    
    def record_crawl_history(self, subreddit: str, crawl_type: str,
                           time_start: int = None, time_end: int = None,
                           posts_found: int = 0, new_posts: int = 0, 
                           updated_posts: int = 0, comments_crawled: int = 0,
                           success: bool = True, error: str = None, user_id: int = 0,
                           search_keyword: str = None) -> int:
        """记录爬取历史（支持用户隔离和关键词搜索）"""
        try:
            with self.get_connection() as conn:
                cursor = conn.execute('''
                    INSERT INTO crawl_history (
                        user_id, subreddit, crawl_type, time_range_start, time_range_end,
                        posts_found, new_posts, updated_posts, comments_crawled,
                        success, error_message, search_keyword
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    user_id, subreddit, crawl_type, time_start, time_end,
                    posts_found, new_posts, updated_posts, comments_crawled,
                    success, error, search_keyword
                ))
                return cursor.lastrowid
        except Exception as e:
            logger.error(f"记录爬取历史失败: {e}")
            return 0
    
    def check_post_exists(self, post_id: str) -> bool:
        """检查帖子是否已存在"""
        try:
            with self.get_connection() as conn:
                row = conn.execute(
                    "SELECT 1 FROM posts WHERE id = ? LIMIT 1",
                    (post_id,)
                ).fetchone()
                return row is not None
        except Exception as e:
            logger.error(f"检查帖子存在性失败: {e}")
            return False
    
    # ==================== 统计和查询 ====================
    
    def get_stats(self) -> Dict:
        """获取数据库统计信息"""
        try:
            with self.get_connection() as conn:
                stats = {}
                
                # 帖子统计
                row = conn.execute('''
                    SELECT 
                        COUNT(*) as total_posts,
                        COUNT(CASE WHEN push_status = 'pending' THEN 1 END) as pending_posts,
                        COUNT(CASE WHEN push_status = 'pushed' THEN 1 END) as pushed_posts,
                        COUNT(CASE WHEN push_status = 'failed' THEN 1 END) as failed_posts,
                        COUNT(CASE WHEN comments_crawled = 1 THEN 1 END) as posts_with_comments
                    FROM posts
                ''').fetchone()
                stats.update(dict(row))
                
                # 评论统计
                row = conn.execute('SELECT COUNT(*) as total_comments FROM comments').fetchone()
                stats['total_comments'] = row['total_comments']
                
                # 爬取历史统计
                row = conn.execute('''
                    SELECT 
                        COUNT(*) as total_crawls,
                        COUNT(CASE WHEN success = 1 THEN 1 END) as successful_crawls,
                        MAX(crawled_at) as last_crawl_time
                    FROM crawl_history
                ''').fetchone()
                stats.update(dict(row))
                
                # 各subreddit统计
                rows = conn.execute('''
                    SELECT subreddit, COUNT(*) as count 
                    FROM posts 
                    GROUP BY subreddit 
                    ORDER BY count DESC
                ''').fetchall()
                stats['subreddit_counts'] = {row['subreddit']: row['count'] for row in rows}
                
                return stats
                
        except Exception as e:
            logger.error(f"获取统计信息失败: {e}")
            return {}
    
    def cleanup_old_data(self, days: int = 30):
        """清理旧数据"""
        try:
            with self.get_connection() as conn:
                # 清理旧的推送日志
                conn.execute('''
                    DELETE FROM push_logs 
                    WHERE pushed_at < datetime('now', '-{} days')
                '''.format(days))
                
                # 清理旧的爬取历史
                conn.execute('''
                    DELETE FROM crawl_history 
                    WHERE crawled_at < datetime('now', '-{} days')
                '''.format(days))
                
                logger.info(f"清理 {days} 天前的旧数据完成")
        except Exception as e:
            logger.error(f"清理旧数据失败: {e}")
    
    # ==================== 主题管理 ====================
    
    def get_all_themes(self) -> List[Dict]:
        """获取所有主题配置"""
        try:
            with self.get_connection() as conn:
                rows = conn.execute('''
                    SELECT theme_id, theme_name, theme_description, theme_icon, theme_color, 
                           subreddits, is_active, sort_order
                    FROM theme_configs 
                    WHERE is_active = 1
                    ORDER BY sort_order, theme_name
                ''').fetchall()
                
                themes = []
                for row in rows:
                    theme = {
                        'theme_id': row[0],
                        'theme_name': row[1],
                        'theme_description': row[2],
                        'theme_icon': row[3],
                        'theme_color': row[4],
                        'subreddits': json.loads(row[5] or '[]'),
                        'is_active': bool(row[6]),
                        'sort_order': row[7]
                    }
                    themes.append(theme)
                
                return themes
        except Exception as e:
            logger.error(f"获取主题列表失败: {e}")
            return []
    
    def get_theme_stats(self) -> Dict[str, Dict]:
        """获取主题统计信息"""
        try:
            with self.get_connection() as conn:
                stats = {}
                
                # 获取所有活跃主题
                themes = self.get_all_themes()
                
                for theme in themes:
                    theme_id = theme['theme_id']
                    
                    if theme_id == 'all':
                        # 全部主题：统计所有数据
                        posts_count = conn.execute('SELECT COUNT(*) FROM posts').fetchone()[0]
                        comments_count = conn.execute('SELECT COUNT(*) FROM comments').fetchone()[0]
                    else:
                        # 特定主题：按theme_tag过滤
                        posts_count = conn.execute(
                            'SELECT COUNT(*) FROM posts WHERE theme_tag = ?', 
                            (theme_id,)
                        ).fetchone()[0]
                        comments_count = conn.execute(
                            'SELECT COUNT(*) FROM comments WHERE theme_tag = ?', 
                            (theme_id,)
                        ).fetchone()[0]
                    
                    stats[theme_id] = {
                        'total': posts_count + comments_count,
                        'posts': posts_count,
                        'comments': comments_count,
                        'hasNew': False  # 可以添加新数据检测逻辑
                    }
                
                return stats
        except Exception as e:
            logger.error(f"获取主题统计失败: {e}")
            return {}
    
    def get_theme_data(self, theme_id: str, page: int = 1, per_page: int = 20, 
                      subreddits: Optional[List[str]] = None) -> Dict:
        """获取特定主题的数据"""
        try:
            with self.get_connection() as conn:
                offset = (page - 1) * per_page
                
                posts = []
                comments = []
                
                if theme_id == 'all':
                    # 获取所有数据
                    subreddit_filter = ''
                    params = []
                    
                    if subreddits:
                        placeholders = ','.join(['?' for _ in subreddits])
                        subreddit_filter = f' WHERE subreddit IN ({placeholders})'
                        params.extend(subreddits)
                    
                    params.extend([per_page, offset])
                    
                    rows = conn.execute(f'''
                        SELECT id, title, content, author, subreddit, score, upvote_ratio, 
                               num_comments, created_utc, url, permalink, push_status, 
                               pushed_at, theme_tag, first_crawled_at
                        FROM posts{subreddit_filter}
                        ORDER BY created_utc DESC
                        LIMIT ? OFFSET ?
                    ''', params).fetchall()
                else:
                    # 获取特定主题数据
                    subreddit_filter = ''
                    params = [theme_id]
                    
                    if subreddits:
                        placeholders = ','.join(['?' for _ in subreddits])
                        subreddit_filter = f' AND subreddit IN ({placeholders})'
                        params.extend(subreddits)
                    
                    params.extend([per_page, offset])
                    
                    rows = conn.execute(f'''
                        SELECT id, title, content, author, subreddit, score, upvote_ratio, 
                               num_comments, created_utc, url, permalink, push_status, 
                               pushed_at, theme_tag, first_crawled_at
                        FROM posts
                        WHERE theme_tag = ?{subreddit_filter}
                        ORDER BY created_utc DESC
                        LIMIT ? OFFSET ?
                    ''', params).fetchall()
                
                # 转换为字典格式
                for row in rows:
                    post = {
                        'id': row[0], 'title': row[1], 'content': row[2], 'author': row[3],
                        'subreddit': row[4], 'score': row[5], 'upvote_ratio': row[6],
                        'num_comments': row[7], 'created_utc': row[8], 'url': row[9],
                        'permalink': row[10], 'push_status': row[11], 'pushed_at': row[12],
                        'theme_tag': row[13], 'first_crawled_at': row[14], 'platform': 'reddit'
                    }
                    posts.append(post)
                
                return {
                    'success': True,
                    'theme_id': theme_id,
                    'data': {
                        'posts': posts,
                        'comments': comments
                    },
                    'total': len(posts),
                    'pagination': {
                        'page': page,
                        'per_page': per_page,
                        'has_more': len(posts) == per_page
                    }
                }
        except Exception as e:
            logger.error(f"获取主题数据失败: {e}")
            return {'success': False, 'error': str(e)}
    
    def detect_theme_tag(self, post_data: Dict) -> str:
        """根据帖子数据自动检测主题标签"""
        subreddit = post_data.get('subreddit', '').lower()
        
        # 主题映射规则
        theme_mapping = {
            'eufymakeofficial': 'eufyMake',
            'lego': 'lego',
            'xtoolofficial': 'xToolOfficial',
            'cricut': 'cricut'
        }
        
        # 检查子版块映射
        for key, theme in theme_mapping.items():
            if key == subreddit:
                return theme
        
        # 如果没有匹配到特定主题，返回默认值
        return 'default'
    
    def save_user_theme_preference(self, user_id: str, theme_id: str) -> bool:
        """保存用户主题偏好"""
        try:
            with self.get_connection() as conn:
                conn.execute('''
                    INSERT OR REPLACE INTO user_theme_preferences 
                    (user_id, preferred_theme, last_viewed_theme, updated_at)
                    VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                ''', (user_id, theme_id, theme_id))
                
                return True
        except Exception as e:
            logger.error(f"保存用户主题偏好失败: {e}")
            return False
    
    def get_user_theme_preferences(self, user_id: str) -> Dict:
        """获取用户主题偏好"""
        try:
            with self.get_connection() as conn:
                row = conn.execute('''
                    SELECT preferred_theme, last_viewed_theme, theme_order, comparison_themes
                    FROM user_theme_preferences
                    WHERE user_id = ?
                ''', (user_id,)).fetchone()
                
                if row:
                    return {
                        'preferred_theme': row[0],
                        'last_viewed_theme': row[1],
                        'theme_order': json.loads(row[2] or '[]'),
                        'comparison_themes': json.loads(row[3] or '[]')
                    }
                else:
                    return {
                        'preferred_theme': 'all',
                        'last_viewed_theme': 'all',
                        'theme_order': [],
                        'comparison_themes': []
                    }
        except Exception as e:
            logger.error(f"获取用户主题偏好失败: {e}")
            return {
                'preferred_theme': 'all',
                'last_viewed_theme': 'all',
                'theme_order': [],
                'comparison_themes': []
            }

    def get_crawl_history_grouped(self, limit: int = 50, user_id: int = None) -> List[Dict]:
        """获取按Subreddit分组的爬取历史（支持用户隔离）"""
        try:
            with self.get_connection() as conn:
                # 获取每个subreddit的最新爬取记录和统计
                if user_id is not None:
                    # 仅获取指定用户的历史
                    rows = conn.execute('''
                        SELECT 
                            subreddit,
                            COUNT(*) as total_crawls,
                            SUM(posts_found) as total_posts_found,
                            SUM(new_posts) as total_new_posts,
                            SUM(comments_crawled) as total_comments_crawled,
                            MAX(crawled_at) as last_crawl_time,
                            MIN(crawled_at) as first_crawl_time,
                            SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as successful_crawls,
                            SUM(CASE WHEN success = 0 THEN 1 ELSE 0 END) as failed_crawls
                        FROM crawl_history
                        WHERE user_id = ?
                        GROUP BY subreddit
                        ORDER BY last_crawl_time DESC
                        LIMIT ?
                    ''', (user_id, limit)).fetchall()
                else:
                    # 获取所有用户的历史（向后兼容）
                    rows = conn.execute('''
                        SELECT 
                            subreddit,
                            COUNT(*) as total_crawls,
                            SUM(posts_found) as total_posts_found,
                            SUM(new_posts) as total_new_posts,
                            SUM(comments_crawled) as total_comments_crawled,
                            MAX(crawled_at) as last_crawl_time,
                            MIN(crawled_at) as first_crawl_time,
                            SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as successful_crawls,
                            SUM(CASE WHEN success = 0 THEN 1 ELSE 0 END) as failed_crawls
                        FROM crawl_history
                        GROUP BY subreddit
                        ORDER BY last_crawl_time DESC
                        LIMIT ?
                    ''', (limit,)).fetchall()
                
                history = []
                for row in rows:
                    history.append({
                        'subreddit': row[0],
                        'total_crawls': row[1],
                        'total_posts_found': row[2] or 0,
                        'total_new_posts': row[3] or 0,
                        'total_comments_crawled': row[4] or 0,
                        'last_crawl_time': row[5],
                        'first_crawl_time': row[6],
                        'successful_crawls': row[7] or 0,
                        'failed_crawls': row[8] or 0,
                        'success_rate': round((row[7] or 0) / row[1] * 100, 1) if row[1] > 0 else 0
                    })
                
                return history
        except Exception as e:
            logger.error(f"获取爬取历史分组失败: {e}")
            return []

    def get_crawl_history_by_subreddit(self, subreddit: str, limit: int = 50, user_id: int = None) -> List[Dict]:
        """获取特定Subreddit的爬取历史（支持用户隔离）"""
        try:
            with self.get_connection() as conn:
                if user_id is not None:
                    # 仅获取指定用户的历史
                    rows = conn.execute('''
                        SELECT 
                            id, crawl_type, time_range_start, time_range_end,
                            posts_found, new_posts, updated_posts, comments_crawled,
                            success, error_message, search_keyword, crawled_at
                        FROM crawl_history
                        WHERE subreddit = ? AND user_id = ?
                        ORDER BY crawled_at DESC
                        LIMIT ?
                    ''', (subreddit, user_id, limit)).fetchall()
                else:
                    # 获取所有用户的历史（向后兼容）
                    rows = conn.execute('''
                        SELECT 
                            id, crawl_type, time_range_start, time_range_end,
                            posts_found, new_posts, updated_posts, comments_crawled,
                            success, error_message, search_keyword, crawled_at
                        FROM crawl_history
                        WHERE subreddit = ?
                        ORDER BY crawled_at DESC
                        LIMIT ?
                    ''', (subreddit, limit)).fetchall()
                
                history = []
                for row in rows:
                    history.append({
                        'id': row[0],
                        'crawl_type': row[1],
                        'time_range_start': row[2],
                        'time_range_end': row[3],
                        'posts_found': row[4] or 0,
                        'new_posts': row[5] or 0,
                        'updated_posts': row[6] or 0,
                        'comments_crawled': row[7] or 0,
                        'success': bool(row[8]),
                        'error_message': row[9],
                        'search_keyword': row[10],
                        'crawled_at': row[11]
                    })
                
                return history
        except Exception as e:
            logger.error(f"获取subreddit爬取历史失败: {e}")
            return []
    
    def get_crawl_history_detailed(self, limit: int = 50, user_id: int = None) -> List[Dict]:
        """获取详细的爬取历史列表（包括搜索关键词等所有信息）"""
        try:
            with self.get_connection() as conn:
                if user_id is not None:
                    # 仅获取指定用户的历史
                    rows = conn.execute('''
                        SELECT 
                            id, subreddit, crawl_type, time_range_start, time_range_end,
                            posts_found, new_posts, updated_posts, comments_crawled,
                            success, error_message, search_keyword, crawled_at
                        FROM crawl_history
                        WHERE user_id = ?
                        ORDER BY crawled_at DESC
                        LIMIT ?
                    ''', (user_id, limit)).fetchall()
                else:
                    # 获取所有用户的历史（向后兼容）
                    rows = conn.execute('''
                        SELECT 
                            id, subreddit, crawl_type, time_range_start, time_range_end,
                            posts_found, new_posts, updated_posts, comments_crawled,
                            success, error_message, search_keyword, crawled_at
                        FROM crawl_history
                        ORDER BY crawled_at DESC
                        LIMIT ?
                    ''', (limit,)).fetchall()
                
                history = []
                for row in rows:
                    history.append({
                        'id': row[0],
                        'subreddit': row[1],
                        'crawl_type': row[2],
                        'time_range_start': row[3],
                        'time_range_end': row[4],
                        'posts_found': row[5] or 0,
                        'new_posts': row[6] or 0,
                        'updated_posts': row[7] or 0,
                        'comments_crawled': row[8] or 0,
                        'success': bool(row[9]),
                        'error_message': row[10],
                        'search_keyword': row[11],
                        'crawled_at': row[12]
                    })
                
                return history
        except Exception as e:
            logger.error(f"获取详细爬取历史失败: {e}")
            return []

    def get_all_subreddit_stats(self) -> List[Dict]:
        """获取所有Subreddit的统计信息"""
        try:
            with self.get_connection() as conn:
                rows = conn.execute('''
                    SELECT 
                        subreddit,
                        COUNT(*) as total_posts,
                        SUM(num_comments) as total_comments,
                        AVG(score) as avg_score,
                        MAX(created_utc) as latest_post_time,
                        MIN(created_utc) as earliest_post_time,
                        SUM(CASE WHEN push_status = 'pushed' THEN 1 ELSE 0 END) as pushed_posts,
                        SUM(CASE WHEN push_status = 'pending' THEN 1 ELSE 0 END) as pending_posts
                    FROM posts
                    GROUP BY subreddit
                    ORDER BY total_posts DESC
                ''').fetchall()
                
                stats = []
                for row in rows:
                    stats.append({
                        'subreddit': row[0],
                        'total_posts': row[1],
                        'total_comments': row[2] or 0,
                        'avg_score': round(row[3] or 0, 1),
                        'latest_post_time': row[4],
                        'earliest_post_time': row[5],
                        'pushed_posts': row[6] or 0,
                        'pending_posts': row[7] or 0,
                        'push_rate': round((row[6] or 0) / row[1] * 100, 1) if row[1] > 0 else 0
                    })
                
                return stats
        except Exception as e:
            logger.error(f"获取subreddit统计失败: {e}")
            return []

    def get_subreddit_stats(self, subreddit: str) -> Dict:
        """获取特定Subreddit的统计信息"""
        try:
            with self.get_connection() as conn:
                row = conn.execute('''
                    SELECT 
                        COUNT(*) as total_posts,
                        SUM(num_comments) as total_comments,
                        AVG(score) as avg_score,
                        MAX(created_utc) as latest_post_time,
                        MIN(created_utc) as earliest_post_time,
                        SUM(CASE WHEN push_status = 'pushed' THEN 1 ELSE 0 END) as pushed_posts,
                        SUM(CASE WHEN push_status = 'pending' THEN 1 ELSE 0 END) as pending_posts,
                        SUM(CASE WHEN comments_crawled = 1 THEN 1 ELSE 0 END) as posts_with_comments
                    FROM posts
                    WHERE subreddit = ?
                ''', (subreddit,)).fetchone()
                
                if row:
                    return {
                        'subreddit': subreddit,
                        'total_posts': row[0],
                        'total_comments': row[1] or 0,
                        'avg_score': round(row[2] or 0, 1),
                        'latest_post_time': row[3],
                        'earliest_post_time': row[4],
                        'pushed_posts': row[5] or 0,
                        'pending_posts': row[6] or 0,
                        'posts_with_comments': row[7] or 0,
                        'push_rate': round((row[5] or 0) / row[0] * 100, 1) if row[0] > 0 else 0,
                        'comment_rate': round((row[7] or 0) / row[0] * 100, 1) if row[0] > 0 else 0
                    }
                else:
                    return {
                        'subreddit': subreddit,
                        'total_posts': 0,
                        'total_comments': 0,
                        'avg_score': 0,
                        'latest_post_time': None,
                        'earliest_post_time': None,
                        'pushed_posts': 0,
                        'pending_posts': 0,
                        'posts_with_comments': 0,
                        'push_rate': 0,
                        'comment_rate': 0
                    }
        except Exception as e:
            logger.error(f"获取subreddit统计失败: {e}")
            return {}

    def get_push_history(self, filter_type: str = 'all', limit: int = 50) -> List[Dict]:
        """获取推送历史"""
        try:
            with self.get_connection() as conn:
                # 确保push_logs表存在
                conn.execute('''
                    CREATE TABLE IF NOT EXISTS push_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        post_id TEXT NOT NULL,
                        push_type TEXT NOT NULL,
                        status TEXT NOT NULL,
                        error_message TEXT,
                        response_data TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # 构建查询条件
                where_clause = ""
                params = []
                
                if filter_type == 'success':
                    where_clause = "WHERE status = 'success'"
                elif filter_type == 'failed':
                    where_clause = "WHERE status = 'failed'"
                
                # 获取推送历史
                rows = conn.execute(f'''
                    SELECT 
                        pl.id,
                        pl.post_id,
                        pl.push_type,
                        pl.status,
                        pl.error_message,
                        pl.response_data,
                        pl.created_at,
                        p.title,
                        p.subreddit
                    FROM push_logs pl
                    LEFT JOIN posts p ON pl.post_id = p.id
                    {where_clause}
                    ORDER BY pl.created_at DESC
                    LIMIT ?
                ''', params + [limit]).fetchall()
                
                history = []
                for row in rows:
                    history.append({
                        'id': row[0],
                        'post_id': row[1],
                        'push_type': row[2],
                        'status': row[3],
                        'error_message': row[4],
                        'response_data': row[5],
                        'created_at': row[6],
                        'title': row[7] or '未知标题',
                        'subreddit': row[8] or '未知子版块',
                        'success': row[3] == 'success',
                        'response_time': 0  # 这里可以从response_data中解析
                    })
                
                return history
        except Exception as e:
            logger.error(f"获取推送历史失败: {e}")
            return []
    
    def get_push_stats(self) -> Dict:
        """获取推送统计"""
        try:
            with self.get_connection() as conn:
                # 确保push_logs表存在
                conn.execute('''
                    CREATE TABLE IF NOT EXISTS push_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        post_id TEXT NOT NULL,
                        push_type TEXT NOT NULL,
                        status TEXT NOT NULL,
                        error_message TEXT,
                        response_data TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # 获取推送统计
                row = conn.execute('''
                    SELECT 
                        COUNT(*) as total_pushes,
                        COUNT(CASE WHEN status = 'success' THEN 1 END) as successful_pushes,
                        COUNT(CASE WHEN status = 'failed' THEN 1 END) as failed_pushes,
                        COUNT(CASE WHEN DATE(created_at) = DATE('now') THEN 1 END) as today_pushes
                    FROM push_logs
                ''').fetchone()
                
                if row:
                    total = row[0]
                    success_rate = (row[1] / total * 100) if total > 0 else 0
                    
                    return {
                        'total_pushes': total,
                        'successful_pushes': row[1],
                        'failed_pushes': row[2],
                        'today_pushes': row[3],
                        'success_rate': round(success_rate, 1),
                        'avg_response_time': 0  # 这里可以从response_data中计算
                    }
                else:
                    return {
                        'total_pushes': 0,
                        'successful_pushes': 0,
                        'failed_pushes': 0,
                        'today_pushes': 0,
                        'success_rate': 0,
                        'avg_response_time': 0
                    }
        except Exception as e:
            logger.error(f"获取推送统计失败: {e}")
            return {
                'total_pushes': 0,
                'successful_pushes': 0,
                'failed_pushes': 0,
                'today_pushes': 0,
                'success_rate': 0,
                'avg_response_time': 0
            }

    def clear_push_history(self) -> int:
        """清理推送历史"""
        try:
            with self.get_connection() as conn:
                # 确保push_logs表存在
                conn.execute('''
                    CREATE TABLE IF NOT EXISTS push_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        post_id TEXT NOT NULL,
                        push_type TEXT NOT NULL,
                        status TEXT NOT NULL,
                        error_message TEXT,
                        response_data TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # 删除所有推送历史记录
                cursor = conn.execute('DELETE FROM push_logs')
                cleared_count = cursor.rowcount
                
                # 重置帖子推送状态
                conn.execute('''
                    UPDATE posts 
                    SET push_status = 'pending', 
                        pushed_at = NULL, 
                        push_retry_count = 0, 
                        feishu_message_id = NULL
                ''')
                
                logger.info(f"清理了 {cleared_count} 条推送历史记录")
                return cleared_count
                
        except Exception as e:
            logger.error(f"清理推送历史失败: {e}")
            return 0

    def delete_posts(self, post_ids: List[str]) -> int:
        """删除指定的帖子"""
        try:
            if not post_ids:
                return 0
                
            with self.get_connection() as conn:
                # 先删除相关的评论
                placeholders = ','.join(['?' for _ in post_ids])
                conn.execute(f'''
                    DELETE FROM comments 
                    WHERE post_id IN ({placeholders})
                ''', post_ids)
                
                # 删除相关的推送日志
                conn.execute(f'''
                    DELETE FROM push_logs 
                    WHERE post_id IN ({placeholders})
                ''', post_ids)
                
                # 删除帖子
                cursor = conn.execute(f'''
                    DELETE FROM posts 
                    WHERE id IN ({placeholders})
                ''', post_ids)
                
                deleted_count = cursor.rowcount
                logger.info(f"成功删除 {deleted_count} 个帖子")
                return deleted_count
                
        except Exception as e:
            logger.error(f"删除帖子失败: {e}")
            return 0

    def delete_post(self, post_id: str) -> bool:
        """删除单个帖子"""
        try:
            deleted_count = self.delete_posts([post_id])
            return deleted_count > 0
        except Exception as e:
            logger.error(f"删除帖子失败: {e}")
            return False
    
    # ==================== 用户管理方法 ====================
    
    def create_user(self, email: str, password: str) -> Optional[int]:
        """创建新用户"""
        try:
            with self.get_connection() as conn:
                cursor = conn.execute(
                    'INSERT INTO users (email, password) VALUES (?, ?)',
                    (email, password)
                )
                user_id = cursor.lastrowid
                logger.info(f"创建用户成功: {email} (ID: {user_id})")
                return user_id
        except sqlite3.IntegrityError:
            logger.warning(f"用户已存在: {email}")
            return None
        except Exception as e:
            logger.error(f"创建用户失败: {e}")
            return None
    
    def get_user_by_email(self, email: str) -> Optional[Dict]:
        """根据邮箱获取用户"""
        try:
            with self.get_connection() as conn:
                cursor = conn.execute(
                    'SELECT id, email, password, created_at, last_login_at, is_active FROM users WHERE email = ?',
                    (email,)
                )
                row = cursor.fetchone()
                if row:
                    return {
                        'id': row[0],
                        'email': row[1],
                        'password': row[2],
                        'created_at': row[3],
                        'last_login_at': row[4],
                        'is_active': row[5]
                    }
                return None
        except Exception as e:
            logger.error(f"获取用户失败: {e}")
            return None
    
    def update_last_login(self, user_id: int):
        """更新用户最后登录时间"""
        try:
            with self.get_connection() as conn:
                conn.execute(
                    'UPDATE users SET last_login_at = CURRENT_TIMESTAMP WHERE id = ?',
                    (user_id,)
                )
        except Exception as e:
            logger.error(f"更新登录时间失败: {e}")
    
    def create_session(self, user_id: int, session_token: str, expires_at: str) -> bool:
        """创建用户会话"""
        try:
            with self.get_connection() as conn:
                conn.execute(
                    'INSERT INTO user_sessions (user_id, session_token, expires_at) VALUES (?, ?, ?)',
                    (user_id, session_token, expires_at)
                )
                return True
        except Exception as e:
            logger.error(f"创建会话失败: {e}")
            return False
    
    def get_session(self, session_token: str) -> Optional[Dict]:
        """获取会话信息"""
        try:
            with self.get_connection() as conn:
                cursor = conn.execute('''
                    SELECT s.id, s.user_id, s.expires_at, u.email, u.is_active
                    FROM user_sessions s
                    JOIN users u ON s.user_id = u.id
                    WHERE s.session_token = ? AND s.expires_at > CURRENT_TIMESTAMP AND u.is_active = 1
                ''', (session_token,))
                row = cursor.fetchone()
                if row:
                    return {
                        'session_id': row[0],
                        'user_id': row[1],
                        'expires_at': row[2],
                        'email': row[3],
                        'is_active': row[4]
                    }
                return None
        except Exception as e:
            logger.error(f"获取会话失败: {e}")
            return None
    
    def delete_session(self, session_token: str) -> bool:
        """删除会话（登出）"""
        try:
            with self.get_connection() as conn:
                conn.execute('DELETE FROM user_sessions WHERE session_token = ?', (session_token,))
                return True
        except Exception as e:
            logger.error(f"删除会话失败: {e}")
            return False
    
    def update_session_activity(self, session_token: str):
        """更新会话活动时间"""
        try:
            with self.get_connection() as conn:
                conn.execute(
                    'UPDATE user_sessions SET last_activity_at = CURRENT_TIMESTAMP WHERE session_token = ?',
                    (session_token,)
                )
        except Exception as e:
            logger.error(f"更新会话活动时间失败: {e}")
    
    def get_user_config(self, user_id: int) -> Optional[Dict]:
        """获取用户配置"""
        try:
            with self.get_connection() as conn:
                cursor = conn.execute(
                    'SELECT reddit_config, feishu_config, scheduler_config FROM user_configs WHERE user_id = ?',
                    (user_id,)
                )
                row = cursor.fetchone()
                if row:
                    return {
                        'reddit': json.loads(row[0]) if row[0] else {},
                        'feishu': json.loads(row[1]) if row[1] else {},
                        'scheduler': json.loads(row[2]) if row[2] else {}
                    }
                return None
        except Exception as e:
            logger.error(f"获取用户配置失败: {e}")
            return None
    
    def save_user_config(self, user_id: int, config_type: str, config_data: Dict) -> bool:
        """保存用户配置"""
        try:
            config_json = json.dumps(config_data, ensure_ascii=False)
            with self.get_connection() as conn:
                # 检查配置是否存在
                cursor = conn.execute('SELECT user_id FROM user_configs WHERE user_id = ?', (user_id,))
                exists = cursor.fetchone() is not None
                
                if exists:
                    # 更新配置
                    conn.execute(
                        f'UPDATE user_configs SET {config_type}_config = ?, updated_at = CURRENT_TIMESTAMP WHERE user_id = ?',
                        (config_json, user_id)
                    )
                else:
                    # 插入新配置
                    conn.execute(
                        f'INSERT INTO user_configs (user_id, {config_type}_config) VALUES (?, ?)',
                        (user_id, config_json)
                    )
                
                conn.commit()  # 提交事务
                logger.info(f"用户 {user_id} 的 {config_type} 配置已保存")
                return True
        except Exception as e:
            logger.error(f"保存用户配置失败: {e}")
            return False
    
    def clean_expired_sessions(self):
        """清理过期会话"""
        try:
            with self.get_connection() as conn:
                cursor = conn.execute('DELETE FROM user_sessions WHERE expires_at < CURRENT_TIMESTAMP')
                deleted_count = cursor.rowcount
                if deleted_count > 0:
                    logger.info(f"清理了 {deleted_count} 个过期会话")
        except Exception as e:
            logger.error(f"清理过期会话失败: {e}")

# 创建全局数据库实例
db = RedditDatabase()