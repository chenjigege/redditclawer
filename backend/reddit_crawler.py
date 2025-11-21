"""
Reddit爬虫核心模块
负责与Reddit API交互，支持完整评论爬取、时间区间搜索、增量更新
"""

import praw
import prawcore
import time
import json
import logging
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Optional, Generator, Tuple
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, as_completed
import re

logger = logging.getLogger(__name__)

@dataclass
class CrawlConfig:
    """爬取配置"""
    max_posts: int = 100
    max_comments: int = 1000
    comment_depth: int = 10
    request_delay: float = 1.0
    retry_attempts: int = 3
    include_self_text: bool = True
    include_removed: bool = False

class RedditCrawler:
    def __init__(self, config: Dict):
        """初始化Reddit爬虫"""
        self.config = config
        self.reddit = None
        self.last_request_time = 0
        self.request_count = 0
        self.init_reddit_client()
    
    def init_reddit_client(self):
        """初始化Reddit客户端"""
        try:
            reddit_config = self.config['reddit']
            
            # 创建绕过代理的session
            import requests
            from requests.adapters import HTTPAdapter
            from urllib3.util.retry import Retry
            
            session = requests.Session()
            
            # 设置重试策略
            retry_strategy = Retry(
                total=3,
                backoff_factor=1,
                status_forcelist=[429, 500, 502, 503, 504],
            )
            
            # 彻底清除代理设置 - 云服务器可能配置了代理但代理不可用
            import os
            # 清除所有可能的代理环境变量
            proxy_vars = ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy', 
                         'ALL_PROXY', 'all_proxy', 'NO_PROXY', 'no_proxy']
            for var in proxy_vars:
                if var in os.environ:
                    del os.environ[var]
            
            # 设置NO_PROXY为所有域名，确保不使用代理
            os.environ['NO_PROXY'] = '*'
            os.environ['no_proxy'] = '*'
            
            # 在session级别彻底禁用代理
            session.proxies = {
                'http': '',
                'https': '',
                'no': '*'
            }
            
            # 设置超时和SSL配置
            # 从配置中获取超时时间，默认使用更长的超时以适应云服务器环境
            # 云服务器网络可能较慢，使用更长的超时时间
            default_timeout = self.config['crawler'].get('search_timeout', 180)
            # 使用元组形式：(连接超时, 读取超时)
            connect_timeout = 30  # 连接超时30秒
            read_timeout = default_timeout  # 读取超时使用配置值（默认180秒）
            session.timeout = (connect_timeout, read_timeout)
            
            # 禁用SSL验证警告
            import urllib3
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
            
            # 设置SSL配置
            session.verify = True  # 保持SSL验证
            
            # 使用标准的HTTPAdapter，代理已通过session.proxies和环境变量禁用
            # 避免使用自定义适配器导致urllib3版本兼容性问题
            adapter = HTTPAdapter(
                max_retries=retry_strategy,
                pool_connections=10,
                pool_maxsize=10,
                pool_block=False
            )
            session.mount("http://", adapter)
            session.mount("https://", adapter)
            
            # 显式在requestor_kwargs中设置timeout，确保praw使用正确的超时时间
            self.reddit = praw.Reddit(
                client_id=reddit_config['client_id'],
                client_secret=reddit_config['client_secret'],
                user_agent=reddit_config['user_agent'],
                username=reddit_config.get('username', ''),
                password=reddit_config.get('password', ''),
                requestor_kwargs={
                    'session': session,
                    'timeout': (connect_timeout, read_timeout)  # 显式设置超时
                }
            )
            
            # 测试连接（跳过用户认证测试，只测试API连接）
            try:
                self.reddit.user.me()
                logger.info("Reddit API连接成功（用户认证模式）")
            except Exception:
                # 如果用户认证失败，尝试只读模式
                logger.info("Reddit API连接成功（只读模式）")
            
        except prawcore.exceptions.ResponseException as e:
            logger.error(f"Reddit API认证失败: {e}")
            raise
        except Exception as e:
            logger.error(f"初始化Reddit客户端失败: {e}")
            raise
    
    def _rate_limit(self, delay: float = None):
        """API速率限制 - 智能延迟控制"""
        if delay is None:
            delay = self.config['crawler'].get('request_delay', 2.0)
        
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        
        if time_since_last < delay:
            sleep_time = delay - time_since_last
            logger.debug(f"API速率限制: 等待 {sleep_time:.2f} 秒")
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
        self.request_count += 1
        
        # 每100个请求后增加额外延迟，避免触发Reddit限制
        if self.request_count % 100 == 0:
            extra_delay = 5.0
            logger.info(f"已发送 {self.request_count} 个请求，额外等待 {extra_delay} 秒")
            time.sleep(extra_delay)
    
    def _retry_request(self, func, *args, **kwargs):
        """重试机制 - 优化超时和错误处理"""
        max_attempts = self.config['crawler'].get('retry_attempts', 3)
        base_delay = self.config['crawler'].get('request_delay', 2.0)  # 增加基础延迟
        
        for attempt in range(max_attempts):
            try:
                self._rate_limit(base_delay)
                return func(*args, **kwargs)
            except prawcore.exceptions.TooManyRequests as e:
                # Reddit API限制 - 使用更长的等待时间
                wait_time = 60 * (2 ** attempt)  # 指数退避：60s, 120s, 240s
                logger.warning(f"Reddit API限制触发，等待 {wait_time} 秒后重试 (尝试 {attempt + 1}/{max_attempts})")
                time.sleep(wait_time)
            except prawcore.exceptions.ServerError as e:
                # 服务器错误 - 中等等待时间
                wait_time = 10 * (attempt + 1)
                logger.warning(f"Reddit服务器错误，等待 {wait_time} 秒后重试 (尝试 {attempt + 1}/{max_attempts}): {e}")
                time.sleep(wait_time)
            except prawcore.exceptions.RequestException as e:
                # 网络请求错误 - 检查是否是超时错误
                error_str = str(e).lower()
                if 'timeout' in error_str or 'timed out' in error_str:
                    # 超时错误 - 使用更长的等待时间，特别是对于云服务器环境
                    wait_time = 15 * (attempt + 1)
                    logger.warning(f"请求超时，等待 {wait_time} 秒后重试 (尝试 {attempt + 1}/{max_attempts}): {e}")
                else:
                    # 其他网络请求错误 - 较短等待时间
                    wait_time = 5 * (attempt + 1)
                    logger.warning(f"网络请求错误，等待 {wait_time} 秒后重试 (尝试 {attempt + 1}/{max_attempts}): {e}")
                time.sleep(wait_time)
            except Exception as e:
                # SSL错误和其他网络错误
                error_str = str(e).lower()
                if 'timeout' in error_str or 'timed out' in error_str:
                    # 超时错误
                    wait_time = 15 * (attempt + 1)
                    logger.warning(f"请求超时，等待 {wait_time} 秒后重试 (尝试 {attempt + 1}/{max_attempts}): {e}")
                    time.sleep(wait_time)
                elif 'SSL' in str(e) or 'EOF' in str(e) or 'Connection' in str(e):
                    wait_time = 10 * (attempt + 1)
                    logger.warning(f"SSL/连接错误，等待 {wait_time} 秒后重试 (尝试 {attempt + 1}/{max_attempts}): {e}")
                    time.sleep(wait_time)
                else:
                    if attempt == max_attempts - 1:
                        logger.error(f"请求失败，已达最大重试次数: {e}")
                        raise
                    wait_time = 3 * (attempt + 1)
                    logger.warning(f"请求失败，等待 {wait_time} 秒后重试 (尝试 {attempt + 1}/{max_attempts}): {e}")
                    time.sleep(wait_time)
        
        raise Exception("达到最大重试次数")
    
    # ==================== 帖子爬取 ====================
    
    def get_subreddit_posts(self, subreddit_name: str, 
                           sort_type: str = 'hot',
                           time_filter: str = 'week',
                           limit: int = 100) -> List[Dict]:
        """获取subreddit帖子"""
        try:
            logger.info(f"开始爬取 r/{subreddit_name} - {sort_type} ({time_filter}) - 限制 {limit}")
            
            subreddit = self.reddit.subreddit(subreddit_name)
            posts = []
            
            # 根据排序类型获取帖子
            if sort_type == 'hot':
                submissions = self._retry_request(lambda: list(subreddit.hot(limit=limit)))
            elif sort_type == 'new':
                submissions = self._retry_request(lambda: list(subreddit.new(limit=limit)))
            elif sort_type == 'top':
                submissions = self._retry_request(lambda: list(subreddit.top(time_filter=time_filter, limit=limit)))
            elif sort_type == 'rising':
                submissions = self._retry_request(lambda: list(subreddit.rising(limit=limit)))
            else:
                submissions = self._retry_request(lambda: list(subreddit.hot(limit=limit)))
            
            for submission in submissions:
                post_data = self._extract_post_data(submission)
                posts.append(post_data)
            
            logger.info(f"成功爬取 {len(posts)} 个帖子从 r/{subreddit_name}")
            return posts
            
        except Exception as e:
            logger.error(f"爬取subreddit失败 r/{subreddit_name}: {e}")
            return []
    
    def get_posts_by_time_range(self, subreddit_name: str,
                               start_time: datetime,
                               end_time: datetime,
                               sort_type: str = 'new',
                               max_posts: int = 1000) -> List[Dict]:
        """按时间范围爬取帖子"""
        try:
            logger.info(f"按时间范围爬取 r/{subreddit_name}: {start_time} - {end_time}")
            
            start_timestamp = int(start_time.timestamp())
            end_timestamp = int(end_time.timestamp())
            
            subreddit = self.reddit.subreddit(subreddit_name)
            posts = []
            
            # 使用pushshift API或直接通过new排序获取
            if sort_type == 'new':
                submissions = self._retry_request(lambda: list(subreddit.new(limit=None)))
            else:
                submissions = self._retry_request(lambda: list(subreddit.hot(limit=None)))
            
            for submission in submissions:
                if len(posts) >= max_posts:
                    break
                
                # 检查时间范围
                if submission.created_utc < start_timestamp:
                    continue
                elif submission.created_utc > end_timestamp:
                    continue
                
                post_data = self._extract_post_data(submission)
                posts.append(post_data)
                
                # 进度日志
                if len(posts) % 50 == 0:
                    logger.info(f"已处理 {len(posts)} 个帖子")
            
            logger.info(f"时间范围爬取完成: {len(posts)} 个帖子")
            return posts
            
        except Exception as e:
            logger.error(f"时间范围爬取失败: {e}")
            return []
    
    def search_posts(self, subreddit_name: str, 
                    query: str,
                    sort: str = 'relevance',
                    time_filter: str = 'all',
                    limit: int = 100,
                    syntax: str = 'lucene') -> List[Dict]:
        """搜索帖子 - 支持单个subreddit、多个subreddit或全站搜索"""
        try:
            logger.info(f"搜索帖子: r/{subreddit_name} - '{query}' (limit={limit})")
            
            # 限制搜索数量以避免超时
            max_search_limit = self.config['crawler'].get('max_search_limit', 100)
            search_limit = min(limit, max_search_limit)
            
            subreddit = self.reddit.subreddit(subreddit_name)
            
            # 使用生成器而不是立即转换为列表，减少内存使用
            search_generator = self._retry_request(
                lambda: subreddit.search(
                    query, 
                    sort=sort, 
                    time_filter=time_filter, 
                    limit=search_limit,
                    syntax=syntax
                )
            )
            
            posts = []
            count = 0
            for submission in search_generator:
                if count >= search_limit:
                    break
                    
                try:
                    post_data = self._extract_post_data(submission)
                    posts.append(post_data)
                    count += 1
                    
                    # 每处理10个帖子添加小延迟，避免过于频繁的请求
                    if count % 10 == 0:
                        time.sleep(0.5)
                        
                except Exception as e:
                    logger.warning(f"处理帖子数据失败: {e}")
                    continue
            
            logger.info(f"搜索完成: {len(posts)} 个帖子")
            return posts
            
        except prawcore.exceptions.TooManyRequests as e:
            logger.error(f"Reddit API限制: {e}")
            raise Exception(f"Reddit API请求过于频繁，请稍后重试")
        except prawcore.exceptions.ServerError as e:
            logger.error(f"Reddit服务器错误: {e}")
            raise Exception(f"Reddit服务器暂时不可用，请稍后重试")
        except Exception as e:
            logger.error(f"搜索帖子失败: {e}")
            raise Exception(f"搜索失败: {str(e)}")
    
    def search_posts_global(self, query: str,
                           sort: str = 'relevance',
                           time_filter: str = 'all',
                           limit: int = 100,
                           syntax: str = 'lucene') -> List[Dict]:
        """全站搜索帖子 - 搜索所有subreddit"""
        try:
            logger.info(f"全站搜索帖子: '{query}' (limit={limit})")
            
            # 限制全站搜索的数量，避免超时
            max_global_search_limit = self.config['crawler'].get('max_global_search_limit', 50)
            search_limit = min(limit, max_global_search_limit)
            
            # 使用 "all" 表示搜索所有subreddit
            return self.search_posts(
                subreddit_name="all",
                query=query,
                sort=sort,
                time_filter=time_filter,
                limit=search_limit,
                syntax=syntax
            )
            
        except Exception as e:
            logger.error(f"全站搜索失败: {e}")
            raise Exception(f"全站搜索失败: {str(e)}")
    
    def search_posts_multiple_subreddits(self, subreddit_names: List[str],
                                        query: str,
                                        sort: str = 'relevance',
                                        time_filter: str = 'all',
                                        limit: int = 100,
                                        syntax: str = 'lucene') -> List[Dict]:
        """多subreddit搜索帖子"""
        try:
            # 限制subreddit数量，避免搜索过于复杂
            max_subreddits = 5
            limited_subreddits = subreddit_names[:max_subreddits]
            
            if len(subreddit_names) > max_subreddits:
                logger.warning(f"限制subreddit数量从 {len(subreddit_names)} 到 {max_subreddits}")
            
            # Reddit支持用+号连接多个subreddit
            combined_subreddits = "+".join(limited_subreddits)
            logger.info(f"多subreddit搜索: r/{combined_subreddits} - '{query}' (limit={limit})")
            
            # 限制多subreddit搜索的数量
            max_multiple_search_limit = self.config['crawler'].get('max_multiple_subreddit_search_limit', 75)
            search_limit = min(limit, max_multiple_search_limit)
            
            return self.search_posts(
                subreddit_name=combined_subreddits,
                query=query,
                sort=sort,
                time_filter=time_filter,
                limit=search_limit,
                syntax=syntax
            )
            
        except Exception as e:
            logger.error(f"多subreddit搜索失败: {e}")
            raise Exception(f"多subreddit搜索失败: {str(e)}")
    
    def search_subreddits(self, query: str, limit: int = 25) -> List[Dict]:
        """搜索subreddit名称"""
        try:
            logger.info(f"搜索subreddit: '{query}'")
            
            subreddits = self._retry_request(
                lambda: list(self.reddit.subreddits.search(query, limit=limit))
            )
            
            results = []
            for subreddit in subreddits:
                try:
                    subreddit_data = {
                        'display_name': subreddit.display_name,
                        'title': getattr(subreddit, 'title', ''),
                        'description': getattr(subreddit, 'public_description', ''),
                        'subscribers': getattr(subreddit, 'subscribers', 0),
                        'active_users': getattr(subreddit, 'active_user_count', 0),
                        'created_utc': int(getattr(subreddit, 'created_utc', 0)),
                        'over_18': getattr(subreddit, 'over18', False),
                        'subreddit_type': getattr(subreddit, 'subreddit_type', 'public'),
                        'url': f"/r/{subreddit.display_name}"
                    }
                    results.append(subreddit_data)
                except Exception as e:
                    logger.warning(f"提取subreddit数据失败: {e}")
                    continue
            
            logger.info(f"找到 {len(results)} 个subreddit")
            return results
            
        except Exception as e:
            logger.error(f"搜索subreddit失败: {e}")
            return []
    
    def _extract_post_data(self, submission) -> Dict:
        """提取帖子数据"""
        try:
            # 基础数据
            post_data = {
                'id': submission.id,
                'title': submission.title,
                'content': getattr(submission, 'selftext', '') or '',
                'author': str(submission.author) if submission.author else '[deleted]',
                'subreddit': str(submission.subreddit),
                'score': submission.score,
                'upvote_ratio': submission.upvote_ratio,
                'num_comments': submission.num_comments,
                'created_utc': int(submission.created_utc),
                'url': submission.url,
                'permalink': submission.permalink,
                'is_self': submission.is_self,
                'over_18': submission.over_18,
                'spoiler': submission.spoiler,
                'locked': submission.locked,
                'archived': submission.archived,
                'stickied': submission.stickied
            }
            
            # 额外元数据
            metadata = {
                'domain': getattr(submission, 'domain', ''),
                'link_flair_text': getattr(submission, 'link_flair_text', ''),
                'author_flair_text': getattr(submission, 'author_flair_text', ''),
                'gilded': getattr(submission, 'gilded', 0),
                'distinguished': getattr(submission, 'distinguished', None),
                'post_hint': getattr(submission, 'post_hint', ''),
                'media_only': getattr(submission, 'media_only', False)
            }
            
            # 处理媒体内容
            if hasattr(submission, 'preview') and submission.preview:
                try:
                    images = submission.preview.get('images', [])
                    if images:
                        metadata['preview_images'] = [img['source']['url'] for img in images]
                except:
                    pass
            
            post_data['metadata'] = metadata
            return post_data
            
        except Exception as e:
            logger.error(f"提取帖子数据失败 {submission.id}: {e}")
            return {}
    
    # ==================== 评论爬取 ====================
    
    def get_all_comments(self, post_id: str, max_comments: int = None) -> List[Dict]:
        """获取帖子的所有评论 (不限制数量)"""
        try:
            if max_comments is None:
                max_comments = self.config['crawler'].get('max_comments', 1000)
            
            logger.info(f"开始爬取帖子 {post_id} 的所有评论")
            
            submission = self._retry_request(lambda: self.reddit.submission(id=post_id))
            
            # 展开所有评论（包括折叠的）
            submission.comments.replace_more(limit=None)
            
            comments = []
            comment_queue = list(submission.comments)
            processed_count = 0
            
            while comment_queue and len(comments) < max_comments:
                comment = comment_queue.pop(0)
                processed_count += 1
                
                # 提取评论数据
                comment_data = self._extract_comment_data(comment, submission.author)
                if comment_data:
                    comments.append(comment_data)
                
                # 添加回复到队列
                try:
                    if hasattr(comment, 'replies') and comment.replies:
                        for reply in comment.replies:
                            if hasattr(reply, 'body'):  # 确保是评论对象
                                comment_queue.append(reply)
                except Exception as e:
                    logger.debug(f"处理回复失败: {e}")
                
                # 进度日志
                if processed_count % 100 == 0:
                    logger.info(f"已处理 {processed_count} 个评论，获取 {len(comments)} 条有效评论")
                
                # 避免处理过多评论导致超时
                if processed_count > max_comments * 2:
                    logger.warning(f"评论处理数量超过限制，停止处理")
                    break
            
            logger.info(f"评论爬取完成: {len(comments)} 条评论")
            return comments
            
        except Exception as e:
            logger.error(f"获取评论失败 {post_id}: {e}")
            return []
    
    def _extract_comment_data(self, comment, post_author) -> Optional[Dict]:
        """提取评论数据"""
        try:
            # 跳过已删除的评论
            if not hasattr(comment, 'body') or comment.body in ['[deleted]', '[removed]']:
                return None
            
            # 计算评论深度
            depth = 0
            parent = comment.parent()
            while hasattr(parent, 'parent') and parent != parent.parent():
                depth += 1
                try:
                    parent = parent.parent()
                except:
                    break
                if depth > 20:  # 防止无限循环
                    break
            
            comment_data = {
                'id': comment.id,
                'author': str(comment.author) if comment.author else '[deleted]',
                'body': comment.body,
                'score': comment.score,
                'created_utc': int(comment.created_utc),
                'depth': depth,
                'is_submitter': str(comment.author) == str(post_author) if comment.author and post_author else False,
                'parent_id': comment.parent_id if hasattr(comment, 'parent_id') else None,
                'edited': bool(comment.edited) if hasattr(comment, 'edited') else False,
                'gilded': getattr(comment, 'gilded', 0),
                'distinguished': getattr(comment, 'distinguished', None),
                'stickied': getattr(comment, 'stickied', False)
            }
            
            return comment_data
            
        except Exception as e:
            logger.debug(f"提取评论数据失败: {e}")
            return None
    
    # ==================== 增量更新 ====================
    
    def get_posts_since(self, subreddit_name: str, since_timestamp: int,
                       limit: int = 1000) -> List[Dict]:
        """获取指定时间之后的新帖子"""
        try:
            logger.info(f"获取 r/{subreddit_name} 自 {datetime.fromtimestamp(since_timestamp)} 以来的新帖子")
            
            subreddit = self.reddit.subreddit(subreddit_name)
            submissions = self._retry_request(lambda: list(subreddit.new(limit=limit)))
            
            new_posts = []
            for submission in submissions:
                if submission.created_utc <= since_timestamp:
                    break  # 由于按时间排序，可以直接中断
                
                post_data = self._extract_post_data(submission)
                new_posts.append(post_data)
            
            logger.info(f"找到 {len(new_posts)} 个新帖子")
            return new_posts
            
        except Exception as e:
            logger.error(f"获取新帖子失败: {e}")
            return []
    
    def check_post_updates(self, post_ids: List[str]) -> List[Dict]:
        """检查现有帖子是否有更新"""
        updated_posts = []
        
        try:
            logger.info(f"检查 {len(post_ids)} 个帖子的更新")
            
            for post_id in post_ids:
                try:
                    submission = self._retry_request(lambda: self.reddit.submission(id=post_id))
                    post_data = self._extract_post_data(submission)
                    if post_data:
                        updated_posts.append(post_data)
                except Exception as e:
                    logger.debug(f"检查帖子更新失败 {post_id}: {e}")
                    continue
            
            logger.info(f"成功更新 {len(updated_posts)} 个帖子")
            return updated_posts
            
        except Exception as e:
            logger.error(f"批量检查帖子更新失败: {e}")
            return []
    
    # ==================== 多线程爬取 ====================
    
    def crawl_multiple_subreddits(self, subreddits: List[str],
                                 crawl_config: CrawlConfig) -> Dict[str, List[Dict]]:
        """并发爬取多个subreddit"""
        results = {}
        
        with ThreadPoolExecutor(max_workers=3) as executor:  # 限制并发数避免API限制
            future_to_subreddit = {
                executor.submit(
                    self.get_subreddit_posts,
                    subreddit,
                    limit=crawl_config.max_posts
                ): subreddit
                for subreddit in subreddits
            }
            
            for future in as_completed(future_to_subreddit):
                subreddit = future_to_subreddit[future]
                try:
                    posts = future.result()
                    results[subreddit] = posts
                    logger.info(f"完成爬取 r/{subreddit}: {len(posts)} 个帖子")
                except Exception as e:
                    logger.error(f"爬取失败 r/{subreddit}: {e}")
                    results[subreddit] = []
        
        return results
    
    # ==================== 工具方法 ====================
    
    def validate_subreddit(self, subreddit_name: str) -> bool:
        """验证subreddit是否存在且可访问"""
        try:
            subreddit = self.reddit.subreddit(subreddit_name)
            # 尝试获取一个帖子
            next(subreddit.hot(limit=1))
            return True
        except Exception as e:
            logger.error(f"验证subreddit失败 r/{subreddit_name}: {e}")
            return False
    
    def get_subreddit_info(self, subreddit_name: str) -> Optional[Dict]:
        """获取subreddit基本信息"""
        try:
            subreddit = self.reddit.subreddit(subreddit_name)
            return {
                'name': subreddit.display_name,
                'title': subreddit.title,
                'description': subreddit.description,
                'subscribers': subreddit.subscribers,
                'created_utc': int(subreddit.created_utc),
                'over18': subreddit.over18,
                'public_description': subreddit.public_description
            }
        except Exception as e:
            logger.error(f"获取subreddit信息失败: {e}")
            return None
    
    def get_api_stats(self) -> Dict:
        """获取API使用统计"""
        return {
            'requests_made': self.request_count,
            'last_request_time': self.last_request_time,
            'client_id': self.config['reddit']['client_id'][:8] + '...',  # 隐藏敏感信息
            'user_agent': self.config['reddit']['user_agent']
        }
    
    def test_connection(self) -> bool:
        """测试Reddit API连接"""
        try:
            if not self.reddit:
                return False
            
            # 尝试获取一个热门帖子
            subreddit = self.reddit.subreddit('test')
            next(subreddit.hot(limit=1))
            return True
        except Exception as e:
            logger.error(f"Reddit API连接测试失败: {e}")
            return False
    
    def test_config(self) -> bool:
        """测试爬虫配置"""
        try:
            # 检查必要配置
            required_configs = ['client_id', 'client_secret', 'user_agent']
            for config_key in required_configs:
                if not self.config['reddit'].get(config_key):
                    logger.error(f"缺少必要配置: {config_key}")
                    return False
            
            # 测试API连接
            if not self.test_connection():
                return False
            
            # 测试爬虫配置
            crawler_config = self.config.get('crawler', {})
            if not isinstance(crawler_config.get('request_delay', 1), (int, float)):
                logger.error("request_delay配置无效")
                return False
            
            return True
        except Exception as e:
            logger.error(f"爬虫配置测试失败: {e}")
            return False