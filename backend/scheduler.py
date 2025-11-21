"""
任务调度器模块
管理定时爬取和推送任务
"""

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import traceback

logger = logging.getLogger(__name__)

class TaskScheduler:
    def __init__(self, config: Dict, reddit_crawler, feishu_pusher, database):
        """初始化任务调度器"""
        self.config = config
        self.reddit_crawler = reddit_crawler
        self.feishu_pusher = feishu_pusher
        self.db = database
        
        self.scheduler = BackgroundScheduler(
            timezone='Asia/Shanghai',  # 设置时区
            job_defaults={
                'coalesce': True,  # 合并多个相同任务
                'max_instances': 1,  # 每个任务最多一个实例
                'misfire_grace_time': 300  # 错过任务的容忍时间(秒)
            }
        )
        
        self.is_running = False
        self.setup_default_tasks()
    
    def setup_default_tasks(self):
        """设置默认任务"""
        try:
            scheduler_config = self.config.get('scheduler', {})
            
            if scheduler_config.get('enabled', True):
                # 检查是否只运行每周任务
                if scheduler_config.get('only_weekly_task', False):
                    # 动态每周任务配置
                    days = scheduler_config.get('weekly_task_days', 'mon,wed,fri')
                    time_str = scheduler_config.get('weekly_task_time', '08:30')
                    subreddit = scheduler_config.get('weekly_task_subreddit', 'xToolOfficial')
                    
                    # 解析时间
                    hour, minute = map(int, time_str.split(':'))
                    
                    self.scheduler.add_job(
                        func=self.weekly_xtool_update_task,
                        trigger=CronTrigger(day_of_week=days, hour=hour, minute=minute),
                        id='weekly_xtool_update',
                        name=f'每周任务: {days} {time_str} 更新r/{subreddit}数据',
                        replace_existing=True
                    )
                    logger.info(f"仅设置每周任务: {days} {time_str} r/{subreddit}")
                else:
                    # 增量爬取任务
                    interval_hours = scheduler_config.get('incremental_interval_hours', 1)
                    self.scheduler.add_job(
                        func=self.incremental_crawl_task,
                        trigger=IntervalTrigger(hours=interval_hours),
                        id='incremental_crawl',
                        name='增量爬取任务',
                        replace_existing=True
                    )
                    
                    # 自动推送任务
                    push_interval_hours = scheduler_config.get('push_interval_hours', 2)
                    self.scheduler.add_job(
                        func=self.auto_push_task,
                        trigger=IntervalTrigger(hours=push_interval_hours),
                        id='auto_push',
                        name='自动推送任务',
                        replace_existing=True
                    )
                    
                    # 数据清理任务 (每天凌晨3点)
                    self.scheduler.add_job(
                        func=self.cleanup_task,
                        trigger=CronTrigger(hour=3, minute=0),
                        id='data_cleanup',
                        name='数据清理任务',
                        replace_existing=True
                    )

                    # 每天9点抓取"前一天"新帖（包含评论）
                    self.scheduler.add_job(
                        func=self.daily_yesterday_crawl_task,
                        trigger=CronTrigger(hour=9, minute=0),
                        id='daily_yesterday_crawl',
                        name='每日9点抓取前一日新帖',
                        replace_existing=True
                    )

                    # 每周任务（完整模式）
                    days = scheduler_config.get('weekly_task_days', 'mon,wed,fri')
                    time_str = scheduler_config.get('weekly_task_time', '08:30')
                    subreddit = scheduler_config.get('weekly_task_subreddit', 'xToolOfficial')
                    
                    # 解析时间
                    hour, minute = map(int, time_str.split(':'))
                    
                    self.scheduler.add_job(
                        func=self.weekly_xtool_update_task,
                        trigger=CronTrigger(day_of_week=days, hour=hour, minute=minute),
                        id='weekly_xtool_update',
                        name=f'每周任务: {days} {time_str} 更新r/{subreddit}数据',
                        replace_existing=True
                    )
                    
                    logger.info("默认定时任务设置完成")
        
        except Exception as e:
            logger.error(f"设置默认任务失败: {e}")
    
    def start(self):
        """启动调度器"""
        try:
            if not self.is_running:
                self.scheduler.start()
                self.is_running = True
                logger.info("任务调度器启动成功")
                self.log_scheduled_jobs()
        except Exception as e:
            logger.error(f"启动任务调度器失败: {e}")
    
    def stop(self):
        """停止调度器"""
        try:
            if self.is_running:
                self.scheduler.shutdown()
                self.is_running = False
                logger.info("任务调度器已停止")
        except Exception as e:
            logger.error(f"停止任务调度器失败: {e}")
    
    def is_running_status(self) -> bool:
        """检查调度器运行状态"""
        return self.is_running and self.scheduler.running
    
    def log_scheduled_jobs(self):
        """记录已安排的任务"""
        jobs = self.scheduler.get_jobs()
        logger.info(f"当前安排的任务数量: {len(jobs)}")
        for job in jobs:
            next_run = job.next_run_time
            logger.info(f"任务: {job.name} (ID: {job.id}), 下次运行: {next_run}")
    
    # ==================== 定时任务函数 ====================
    
    def incremental_crawl_task(self):
        """增量爬取任务"""
        try:
            if not self.reddit_crawler:
                logger.warning("Reddit爬虫未初始化，跳过增量爬取")
                return
            
            logger.info("开始执行定时增量爬取任务")
            
            # 获取需要监控的subreddit列表
            subreddits = self.config.get('crawler', {}).get('subreddits', [])
            
            if not subreddits:
                logger.warning("没有配置监控的subreddit")
                return
            
            total_new_posts = 0
            total_comments = 0
            
            for subreddit in subreddits:
                try:
                    # 获取上次爬取时间
                    last_crawl_time = self.db.get_last_crawl_time(subreddit, 'incremental')
                    if not last_crawl_time:
                        # 首次爬取，使用1小时前
                        last_crawl_time = int((datetime.now() - timedelta(hours=1)).timestamp())
                    
                    # 增量爬取
                    new_posts = self.reddit_crawler.get_posts_since(subreddit, last_crawl_time)
                    
                    if new_posts:
                        # 保存新帖子
                        new_count, updated_count = self.db.save_posts_batch(new_posts)
                        total_new_posts += new_count
                        
                        # 爬取评论
                        comments_crawled = 0
                        for post in new_posts:
                            try:
                                comments = self.reddit_crawler.get_all_comments(post['id'])
                                if comments:
                                    self.db.save_comments(post['id'], comments)
                                    comments_crawled += len(comments)
                            except Exception as e:
                                logger.error(f"爬取评论失败 {post['id']}: {e}")
                        
                        total_comments += comments_crawled
                        
                        # 记录爬取历史
                        self.db.record_crawl_history(
                            subreddit=subreddit,
                            crawl_type='incremental',
                            time_start=last_crawl_time,
                            time_end=int(datetime.now().timestamp()),
                            posts_found=len(new_posts),
                            new_posts=new_count,
                            updated_posts=updated_count,
                            comments_crawled=comments_crawled,
                            success=True
                        )
                        
                        logger.info(f"r/{subreddit} 增量爬取完成: {new_count} 新帖子, {comments_crawled} 评论")
                    else:
                        # 即使没有新帖子也记录历史
                        self.db.record_crawl_history(
                            subreddit=subreddit,
                            crawl_type='incremental',
                            time_start=last_crawl_time,
                            time_end=int(datetime.now().timestamp()),
                            posts_found=0,
                            new_posts=0,
                            success=True
                        )
                        logger.info(f"r/{subreddit} 没有新帖子")
                
                except Exception as e:
                    logger.error(f"增量爬取失败 r/{subreddit}: {e}")
                    self.db.record_crawl_history(
                        subreddit=subreddit,
                        crawl_type='incremental',
                        time_start=last_crawl_time,
                        time_end=int(datetime.now().timestamp()),
                        posts_found=0,
                        new_posts=0,
                        updated_posts=0,
                        comments_crawled=0,
                        success=False,
                        error=str(e)
                    )
            
            logger.info(f"定时增量爬取任务完成: 总计 {total_new_posts} 新帖子, {total_comments} 评论")
            
        except Exception as e:
            logger.error(f"增量爬取任务执行失败: {e}\n{traceback.format_exc()}")
    
    def auto_push_task(self):
        """自动推送任务"""
        try:
            if not self.feishu_pusher or not self.feishu_pusher.is_enabled():
                logger.warning("飞书推送未启用，跳过自动推送")
                return
            
            logger.info("开始执行定时推送任务")
            
            # 获取待推送帖子 (限制数量避免推送过多)
            pending_posts = self.db.get_pending_posts(limit=50)
            
            if not pending_posts:
                logger.info("没有待推送的帖子")
                return
            
            # 准备推送数据
            posts_and_comments = []
            for post in pending_posts:
                comments = self.db.get_post_comments(post['id'])
                posts_and_comments.append((post, comments))
            
            # 批量推送
            results = self.feishu_pusher.push_posts_batch(posts_and_comments)
            
            # 更新推送状态
            success_count = 0
            for result in results:
                if result.post_id:
                    if result.success:
                        self.db.update_push_status(result.post_id, 'pushed')
                        success_count += 1
                    else:
                        self.db.update_push_status(result.post_id, 'failed', error=result.error)
            
            logger.info(f"定时推送任务完成: {success_count}/{len(pending_posts)} 成功推送")
            
        except Exception as e:
            logger.error(f"自动推送任务执行失败: {e}\n{traceback.format_exc()}")
    
    def cleanup_task(self):
        """数据清理任务"""
        try:
            logger.info("开始执行数据清理任务")
            
            # 清理30天前的旧数据
            cleanup_days = self.config.get('database', {}).get('cleanup_days', 30)
            self.db.cleanup_old_data(cleanup_days)
            
            # 获取清理后的统计信息
            stats = self.db.get_stats()
            logger.info(f"数据清理完成, 当前数据统计: 帖子 {stats.get('total_posts', 0)}, 评论 {stats.get('total_comments', 0)}")
            
        except Exception as e:
            logger.error(f"数据清理任务执行失败: {e}\n{traceback.format_exc()}")
    
    def daily_yesterday_crawl_task(self):
        """每日9点抓取前一天的新帖子（包含评论，若帖已存在但未抓评论则补抓）"""
        try:
            if not self.reddit_crawler:
                logger.warning("Reddit爬虫未初始化，跳过每日任务")
                return

            from datetime import timezone
            # 以上海时区计算昨日 00:00 到 今日 00:00，再转为 UTC
            now_local = datetime.now()
            today_local = now_local.replace(hour=0, minute=0, second=0, microsecond=0)
            start_local = today_local - timedelta(days=1)
            end_local = today_local
            # 假定服务器本地为上海时区；转为UTC时间戳
            start_utc = start_local - timedelta(hours=8)
            end_utc = end_local - timedelta(hours=8)

            subreddits = self.config.get('crawler', {}).get('subreddits', ['xToolOfficial'])
            for subreddit in subreddits:
                try:
                    logger.info(f"每日任务: 抓取 r/{subreddit} {start_local}~{end_local} (本地) 前一日帖子")
                    posts = self.reddit_crawler.get_posts_by_time_range(
                        subreddit, start_utc, end_utc, max_posts=2000
                    )
                    new_count, updated_count = self.db.save_posts_batch(posts)

                    comments_crawled = 0
                    posts_for_comments = []
                    for post in posts:
                        try:
                            db_post = self.db.get_post_by_id(post['id'])
                        except Exception:
                            db_post = None
                        should_crawl = False
                        if not db_post:
                            should_crawl = True
                        else:
                            if (not db_post.get('comments_crawled')) and (db_post.get('num_comments', 0) > 0):
                                should_crawl = True
                        if (post.get('num_comments', 0) > 0) and should_crawl:
                            posts_for_comments.append(post)

                    logger.info(f"每日任务: 需抓评论 {len(posts_for_comments)}/{len(posts)}")
                    for i, post in enumerate(posts_for_comments):
                        try:
                            comments = self.reddit_crawler.get_all_comments(post['id'])
                            self.db.save_comments(post['id'], comments or [])
                            comments_crawled += len(comments or [])
                            if (i + 1) % 10 == 0:
                                logger.info(f"每日任务评论进度: {i+1}/{len(posts_for_comments)}")
                        except Exception as e:
                            logger.error(f"每日任务抓评论失败 {post['id']}: {e}")

                    self.db.record_crawl_history(
                        subreddit=subreddit,
                        crawl_type='daily_yesterday',
                        time_start=int(start_utc.timestamp()),
                        time_end=int(end_utc.timestamp()),
                        posts_found=len(posts),
                        new_posts=new_count,
                        updated_posts=updated_count,
                        comments_crawled=comments_crawled,
                        success=True
                    )

                except Exception as e:
                    logger.error(f"每日任务失败 r/{subreddit}: {e}")
                    self.db.record_crawl_history(
                        subreddit=subreddit,
                        crawl_type='daily_yesterday',
                        time_start=int(start_utc.timestamp()),
                        time_end=int(end_utc.timestamp()),
                        posts_found=0,
                        new_posts=0,
                        updated_posts=0,
                        comments_crawled=0,
                        success=False,
                        error=str(e)
                    )

        except Exception as e:
            logger.error(f"每日任务执行异常: {e}\n{traceback.format_exc()}")

    # ==================== 动态任务管理 ====================
    
    def add_custom_crawl_task(self, task_config: Dict) -> bool:
        """添加自定义爬取任务"""
        try:
            task_id = task_config.get('id', f"custom_crawl_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
            subreddit = task_config.get('subreddit')
            schedule_type = task_config.get('schedule_type', 'interval')  # interval, cron
            
            if not subreddit:
                logger.error("自定义任务缺少subreddit参数")
                return False
            
            # 创建任务函数
            def custom_crawl_job():
                try:
                    logger.info(f"执行自定义爬取任务: r/{subreddit}")
                    
                    if schedule_type == 'interval':
                        # 增量爬取
                        last_crawl_time = self.db.get_last_crawl_time(subreddit, 'incremental')
                        if not last_crawl_time:
                            last_crawl_time = int((datetime.now() - timedelta(hours=1)).timestamp())
                        
                        new_posts = self.reddit_crawler.get_posts_since(subreddit, last_crawl_time)
                    else:
                        # 常规爬取
                        limit = task_config.get('limit', 50)
                        sort_type = task_config.get('sort_type', 'hot')
                        new_posts = self.reddit_crawler.get_subreddit_posts(subreddit, sort_type, limit=limit)
                    
                    if new_posts:
                        new_count, updated_count = self.db.save_posts_batch(new_posts)
                        logger.info(f"自定义任务完成 r/{subreddit}: {new_count} 新帖子")
                    
                except Exception as e:
                    logger.error(f"自定义爬取任务失败 r/{subreddit}: {e}")
            
            # 添加到调度器
            if schedule_type == 'interval':
                hours = task_config.get('interval_hours', 1)
                trigger = IntervalTrigger(hours=hours)
            elif schedule_type == 'cron':
                hour = task_config.get('hour', 9)
                minute = task_config.get('minute', 0)
                trigger = CronTrigger(hour=hour, minute=minute)
            else:
                logger.error(f"不支持的调度类型: {schedule_type}")
                return False
            
            self.scheduler.add_job(
                func=custom_crawl_job,
                trigger=trigger,
                id=task_id,
                name=f"自定义爬取: r/{subreddit}",
                replace_existing=True
            )
            
            logger.info(f"添加自定义任务成功: {task_id}")
            return True
            
        except Exception as e:
            logger.error(f"添加自定义任务失败: {e}")
            return False
    
    def remove_task(self, task_id: str) -> bool:
        """移除任务"""
        try:
            self.scheduler.remove_job(task_id)
            logger.info(f"移除任务成功: {task_id}")
            return True
        except Exception as e:
            logger.error(f"移除任务失败 {task_id}: {e}")
            return False
    
    def get_all_jobs(self) -> List[Dict]:
        """获取所有任务信息"""
        try:
            jobs = self.scheduler.get_jobs()
            job_list = []
            
            for job in jobs:
                job_info = {
                    'id': job.id,
                    'name': job.name,
                    'next_run_time': job.next_run_time.isoformat() if job.next_run_time else None,
                    'trigger': str(job.trigger),
                    'func_name': job.func.__name__ if hasattr(job.func, '__name__') else str(job.func)
                }
                job_list.append(job_info)
            
            return job_list
            
        except Exception as e:
            logger.error(f"获取任务列表失败: {e}")
            return []
    
    def pause_job(self, job_id: str) -> bool:
        """暂停任务"""
        try:
            self.scheduler.pause_job(job_id)
            logger.info(f"暂停任务: {job_id}")
            return True
        except Exception as e:
            logger.error(f"暂停任务失败 {job_id}: {e}")
            return False
    
    def resume_job(self, job_id: str) -> bool:
        """恢复任务"""
        try:
            self.scheduler.resume_job(job_id)
            logger.info(f"恢复任务: {job_id}")
            return True
        except Exception as e:
            logger.error(f"恢复任务失败 {job_id}: {e}")
            return False
    
    def run_job_now(self, job_id: str) -> bool:
        """立即执行任务"""
        try:
            job = self.scheduler.get_job(job_id)
            if job:
                job.func()
                logger.info(f"手动执行任务完成: {job_id}")
                return True
            else:
                logger.error(f"任务不存在: {job_id}")
                return False
        except Exception as e:
            logger.error(f"手动执行任务失败 {job_id}: {e}")
            return False

    def weekly_xtool_update_task(self):
        """动态每周任务：根据配置更新指定subreddit数据并推送到飞书"""
        try:
            if not self.reddit_crawler:
                logger.warning("Reddit爬虫未初始化，跳过每周更新任务")
                return
            
            # 获取每周任务配置
            scheduler_config = self.config.get('scheduler', {})
            subreddit = scheduler_config.get('weekly_task_subreddit', 'xToolOfficial')
            max_posts = scheduler_config.get('weekly_task_max_posts', 100)
            include_comments = scheduler_config.get('weekly_task_include_comments', True)
            auto_push = scheduler_config.get('weekly_task_auto_push', True)
            
            logger.info(f"开始执行每周任务: r/{subreddit}")
            
            # 检查是否需要推送
            if auto_push and (not self.feishu_pusher or not self.feishu_pusher.is_enabled()):
                logger.warning("飞书推送未启用，但配置要求自动推送，跳过任务")
                return
            
            # 爬取指定subreddit的最新帖子（最近24小时）
            from datetime import timezone, timedelta
            now_utc = datetime.now(timezone.utc)
            start_utc = now_utc - timedelta(hours=24)
            
            logger.info(f"爬取r/{subreddit}最近24小时的新帖子")
            posts = self.reddit_crawler.get_posts_by_time_range(
                subreddit, start_utc, now_utc, max_posts=max_posts
            )
            
            if not posts:
                logger.info(f"没有找到新的r/{subreddit}帖子")
                return
            
            # 保存帖子到数据库
            new_count, updated_count = self.db.save_posts_batch(posts)
            logger.info(f"保存帖子: 新增 {new_count}, 更新 {updated_count}")
            
            # 爬取评论（如果配置要求）
            comments_crawled = 0
            if include_comments:
                for post in posts:
                    try:
                        comments = self.reddit_crawler.get_all_comments(post['id'])
                        self.db.save_comments(post['id'], comments or [])
                        comments_crawled += len(comments or [])
                    except Exception as e:
                        logger.error(f"爬取评论失败 {post['id']}: {e}")
            
            # 准备推送数据（如果配置要求自动推送）
            success_count = 0
            if auto_push:
                posts_and_comments = []
                for post in posts:
                    comments = self.db.get_post_comments(post['id']) if include_comments else []
                    posts_and_comments.append((post, comments))
                
                # 推送到飞书
                logger.info(f"开始推送 {len(posts_and_comments)} 个帖子到飞书")
                results = self.feishu_pusher.push_posts_batch(posts_and_comments)
                
                # 更新推送状态
                for result in results:
                    if result.post_id:
                        if result.success:
                            self.db.update_push_status(result.post_id, 'pushed')
                            success_count += 1
                        else:
                            self.db.update_push_status(result.post_id, 'failed', error=result.error)
            
            # 记录任务历史
            self.db.record_crawl_history(
                subreddit=subreddit,
                crawl_type='weekly_update',
                posts_found=len(posts),
                new_posts=new_count,
                updated_posts=updated_count,
                comments_crawled=comments_crawled,
                success=True
            )
            
            push_info = f", 成功推送 {success_count} 个" if auto_push else ""
            logger.info(f"每周任务完成: r/{subreddit} 找到 {len(posts)} 个帖子{push_info}")
            
        except Exception as e:
            logger.error(f"每周xTool更新任务执行失败: {e}\n{traceback.format_exc()}")
            
            # 记录失败历史
            try:
                self.db.record_crawl_history(
                    subreddit='xToolOfficial',
                    crawl_type='weekly_update',
                    posts_found=0,
                    new_posts=0,
                    updated_posts=0,
                    comments_crawled=0,
                    success=False
                )
            except Exception as record_error:
                logger.error(f"记录失败历史出错: {record_error}")