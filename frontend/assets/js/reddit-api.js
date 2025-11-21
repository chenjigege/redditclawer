/**
 * Reddit API调用模块
 * 负责与后端Flask API通信
 */

class RedditAPI {
    constructor() {
        this.requestCount = 0;
        this.lastRequestTime = 0;
        this._configPromise = null;
    }
    
    async _getConfig() {
        if (!this._configPromise) {
            this._configPromise = Config.getConfig();
        }
        return await this._configPromise;
    }
    
    async _getApiEndpoint() {
        const config = await this._getConfig();
        return config.apiEndpoint;
    }

    /**
     * 通用HTTP请求方法（带重试机制）
     */
    async makeRequest(endpoint, options = {}, retryCount = 0) {
        const apiEndpoint = await this._getApiEndpoint();
        const url = `${apiEndpoint}${endpoint}`;
        const defaultOptions = {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            },
            // 添加超时设置 - 搜索和爬取操作需要更长时间
            // 云服务器网络可能较慢，使用更长的超时时间
            signal: AbortSignal.timeout(
                endpoint.includes('/crawl/') ? 300000 : // 爬取5分钟
                endpoint.includes('/search/') ? 240000 : // 搜索4分钟（匹配后端180秒+缓冲）
                60000 // 其他60秒
            )
        };

        const requestOptions = { ...defaultOptions, ...options };
        
        // 请求计数
        this.requestCount++;
        this.lastRequestTime = Date.now();

        try {
            console.log(`🌐 API请求: ${requestOptions.method} ${endpoint} (尝试 ${retryCount + 1}/3)`);
            
            const response = await fetch(url, requestOptions);
            
            if (!response.ok) {
                const errorText = await response.text();
                let errorMessage;
                
                try {
                    const errorData = JSON.parse(errorText);
                    errorMessage = errorData.error || `HTTP ${response.status}`;
                } catch {
                    errorMessage = `HTTP ${response.status}: ${response.statusText}`;
                }
                
                console.error(`❌ API请求失败: ${errorMessage}`);
                throw new Error(errorMessage);
            }

            const data = await response.json();
            console.log(`✅ API响应成功: ${endpoint}`);
            return data;

        } catch (error) {
            console.error(`❌ API请求异常 ${endpoint}:`, error);
            
            // 如果是AbortError或网络错误，且重试次数小于3次，则重试
            if ((error.name === 'AbortError' || error.message.includes('Failed to fetch') || error.message.includes('NetworkError') || error.message.includes('ERR_CONNECTION_REFUSED')) && retryCount < 2) {
                console.log(`🔄 重试请求 ${endpoint} (${retryCount + 1}/3)`);
                // 等待2秒后重试
                await new Promise(resolve => setTimeout(resolve, 2000));
                return this.makeRequest(endpoint, options, retryCount + 1);
            }
            
            throw error;
        }
    }

    /**
     * GET请求
     */
    async get(endpoint, params = {}) {
        const queryString = Object.keys(params).length > 0 
            ? '?' + new URLSearchParams(params).toString()
            : '';
        
        return this.makeRequest(`${endpoint}${queryString}`);
    }

    /**
     * POST请求
     */
    async post(endpoint, data = {}) {
        return this.makeRequest(endpoint, {
            method: 'POST',
            body: JSON.stringify(data)
        });
    }

    /**
     * PUT请求
     */
    async put(endpoint, data = {}) {
        return this.makeRequest(endpoint, {
            method: 'PUT',
            body: JSON.stringify(data)
        });
    }

    /**
     * DELETE请求
     */
    async delete(endpoint) {
        return this.makeRequest(endpoint, {
            method: 'DELETE'
        });
    }

    // ==================== 系统API ====================

    /**
     * 健康检查
     */
    async healthCheck() {
        return this.get('/health');
    }

    /**
     * 获取系统配置
     */
    async getConfig() {
        return this.get('/config');
    }

    /**
     * 获取系统统计
     */
    async getStats() {
        return this.get('/stats');
    }

    // ==================== 爬取API ====================

    /**
     * 爬取指定subreddit
     */
    async crawlSubreddit(subreddit, options = {}) {
        const data = {
            subreddit: subreddit,
            sort_type: options.sortType || options.sort_type || 'hot',
            time_filter: options.timeFilter || options.time_filter || 'week',
            limit: options.limit || 50,
            include_comments: options.includeComments !== false
        };

        return this.post('/crawl/subreddit', data);
    }

    /**
     * 按时间范围爬取
     */
    async crawlTimeRange(subreddit, startTime, endTime, options = {}) {
        const data = {
            subreddit: subreddit,
            start_time: startTime,
            end_time: endTime,
            include_comments: options.includeComments !== false,
            skip_existing: options.skipExisting !== false,
            max_posts: options.maxPosts || 1000
        };

        return this.post('/crawl/time-range', data);
    }

    /**
     * 增量爬取
     */
    async crawlIncremental(subreddit) {
        return this.post('/crawl/incremental', { subreddit });
    }

    // ==================== 数据管理API ====================

    /**
     * 获取帖子列表
     */
    async getPosts(options = {}) {
        const params = {};
        
        if (options.subreddit) params.subreddit = options.subreddit;
        if (options.push_status) params.push_status = options.push_status;
        if (options.order_by) params.order_by = options.order_by;
        
        // 支持新的分页参数
        if (options.page) {
            params.page = options.page;
            params.per_page = options.per_page || 50;
        } else if (options.limit) {
            // 兼容旧的limit参数
            params.limit = options.limit;
        }

        return this.get('/posts', params);
    }

    /**
     * 获取所有subreddit列表
     */
    async getSubreddits() {
        return this.get('/subreddits');
    }

    /**
     * 获取爬取历史
     */
    async getCrawlHistory(options = {}) {
        const params = {};
        
        if (options.subreddit) params.subreddit = options.subreddit;
        if (options.limit) params.limit = options.limit;
        
        return this.get('/crawl-history', params);
    }

    /**
     * 获取Subreddit统计信息
     */
    async getSubredditStats(options = {}) {
        const params = {};
        
        if (options.subreddit) params.subreddit = options.subreddit;
        
        return this.get('/subreddit-stats', params);
    }

    /**
     * 获取帖子详情
     */
    async getPostDetail(postId) {
        return this.get(`/posts/${postId}`);
    }

    /**
     * 爬取帖子评论
     */
    async crawlPostComments(postId) {
        return this.post(`/posts/${postId}/comments`);
    }

    /**
     * 删除单个帖子
     */
    async deletePost(postId) {
        return this.delete(`/posts/${postId}/delete`);
    }

    /**
     * 批量删除帖子
     */
    async deleteMultiplePosts(postIds) {
        return this.post('/posts/batch-delete', { post_ids: postIds });
    }

    // ==================== 推送API ====================

    /**
     * 测试飞书推送
     */
    async testFeishuPush() {
        return this.post('/push/test');
    }

    /**
     * 推送单个帖子
     */
    async pushSinglePost(postId) {
        return this.post(`/push/single/${postId}`);
    }

    /**
     * 一键推送所有待推送帖子
     */
    async pushAllPending(options = {}) {
        const data = {};
        if (options.limit) data.limit = options.limit;
        if (options.subreddit) data.subreddit = options.subreddit;
        return this.post('/push/all', data);
    }

    /**
     * 批量推送帖子
     */
    async pushBatchPosts(postIds, options = {}) {
        const results = [];
        const total = postIds.length;
        const batchSize = options.batchSize || 1; // 一次处理一个避免过载

        for (let i = 0; i < postIds.length; i += batchSize) {
            const batch = postIds.slice(i, i + batchSize);
            
            for (const postId of batch) {
                try {
                    const result = await this.pushSinglePost(postId);
                    results.push({
                        postId,
                        success: result.success,
                        message: result.message
                    });

                    // 推送间隔
                    if (options.delay && i < postIds.length - 1) {
                        await new Promise(resolve => setTimeout(resolve, options.delay));
                    }

                } catch (error) {
                    console.error(`推送失败 ${postId}:`, error);
                    results.push({
                        postId,
                        success: false,
                        error: error.message
                    });
                }
            }
        }

        return results;
    }

    // ==================== 搜索API ====================

    /**
     * 搜索帖子
     */
    async searchPosts(options = {}) {
        const data = {
            query: options.query || '',
            search_type: options.search_type || 'subreddit',
            subreddit_names: options.subreddit_names || [],
            sort: options.sort || 'relevance',
            time_filter: options.time_filter || 'all',
            limit: options.limit || 50,
            syntax: options.syntax || 'lucene',
            save_results: options.save_results || false
        };
        
        return this.post('/search/posts', data);
    }

    /**
     * 搜索Subreddit
     */
    async searchSubreddits(options = {}) {
        const data = {
            query: options.query || '',
            limit: options.limit || 25
        };
        
        return this.post('/search/subreddits', data);
    }

    // ==================== 工具方法 ====================

    /**
     * 获取API使用统计
     */
    getApiStats() {
        return {
            requests_made: this.requestCount,
            last_request_time: this.lastRequestTime,
            base_url: this.baseUrl
        };
    }

    /**
     * 重置统计
     */
    resetStats() {
        this.requestCount = 0;
        this.lastRequestTime = 0;
    }
}

// ==================== 高级API工具类 ====================

class RedditCrawlerAPI {
    constructor() {
        this.api = new RedditAPI();
        this.onProgress = null;
        this.onStatusUpdate = null;
    }

    /**
     * 设置进度回调
     */
    setProgressCallback(callback) {
        this.onProgress = callback;
    }

    /**
     * 设置状态更新回调
     */
    setStatusCallback(callback) {
        this.onStatusUpdate = callback;
    }

    /**
     * 批量爬取多个subreddit
     */
    async crawlMultipleSubreddits(subreddits, options = {}) {
        const results = [];
        const total = subreddits.length;

        for (let i = 0; i < subreddits.length; i++) {
            const subreddit = subreddits[i];
            
            try {
                // 更新进度
                if (this.onProgress) {
                    this.onProgress(i, total, `正在爬取 r/${subreddit}...`);
                }

                const result = await this.api.crawlSubreddit(subreddit, options);
                results.push({
                    subreddit,
                    success: true,
                    data: result
                });

                // 添加延迟避免过于频繁的请求
                if (i < subreddits.length - 1) {
                    await this.delay(1000);
                }

            } catch (error) {
                console.error(`爬取失败 r/${subreddit}:`, error);
                results.push({
                    subreddit,
                    success: false,
                    error: error.message
                });
            }
        }

        // 完成进度
        if (this.onProgress) {
            this.onProgress(total, total, '批量爬取完成');
        }

        return results;
    }

    /**
     * 批量推送帖子
     */
    async pushBatchPosts(postIds, options = {}) {
        const results = [];
        const total = postIds.length;
        const batchSize = options.batchSize || 1; // 一次处理一个避免过载

        for (let i = 0; i < postIds.length; i += batchSize) {
            const batch = postIds.slice(i, i + batchSize);
            
            for (const postId of batch) {
                try {
                    // 更新进度
                    if (this.onProgress) {
                        this.onProgress(i + 1, total, `正在推送帖子 ${postId}...`);
                    }

                    const result = await this.api.pushSinglePost(postId);
                    results.push({
                        postId,
                        success: result.success,
                        message: result.message
                    });

                    // 推送间隔
                    if (options.delay && i < postIds.length - 1) {
                        await this.delay(options.delay);
                    }

                } catch (error) {
                    console.error(`推送失败 ${postId}:`, error);
                    results.push({
                        postId,
                        success: false,
                        error: error.message
                    });
                }
            }
        }

        // 完成进度
        if (this.onProgress) {
            this.onProgress(total, total, '批量推送完成');
        }

        return results;
    }

    /**
     * 监控系统状态
     */
    async startStatusMonitoring(interval = 30000) {
        const updateStatus = async () => {
            try {
                const [health, stats] = await Promise.all([
                    this.api.healthCheck(),
                    this.api.getStats()
                ]);

                if (this.onStatusUpdate) {
                    this.onStatusUpdate({
                        health,
                        stats,
                        timestamp: new Date().toISOString()
                    });
                }

            } catch (error) {
                console.error('状态监控失败:', error);
                if (this.onStatusUpdate) {
                    this.onStatusUpdate({
                        error: error.message,
                        timestamp: new Date().toISOString()
                    });
                }
            }
        };

        // 立即执行一次
        await updateStatus();
        
        // 设置定时器
        return setInterval(updateStatus, interval);
    }

    /**
     * 停止状态监控
     */
    stopStatusMonitoring(intervalId) {
        if (intervalId) {
            clearInterval(intervalId);
        }
    }

    /**
     * 延迟函数
     */
    delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }

    /**
     * 验证subreddit名称格式
     */
    validateSubredditName(name) {
        // 移除可能的r/前缀
        const cleanName = name.replace(/^r\//, '');
        
        // Reddit subreddit命名规则：3-21字符，字母数字下划线
        const isValid = /^[a-zA-Z0-9_]{3,21}$/.test(cleanName);
        
        return {
            isValid,
            cleanName,
            error: isValid ? null : 'Subreddit名称格式无效 (3-21字符，仅允许字母数字下划线)'
        };
    }

    /**
     * 格式化API错误信息
     */
    formatApiError(error) {
        if (error.message) {
            if (error.message.includes('Network')) {
                return '网络连接失败，请检查网络或服务器状态';
            } else if (error.message.includes('404')) {
                return '请求的资源不存在';
            } else if (error.message.includes('500')) {
                return '服务器内部错误';
            } else if (error.message.includes('timeout')) {
                return '请求超时，请稍后重试';
            }
        }
        
        return error.message || '未知错误';
    }
}

// 创建全局API实例
window.redditAPI = new RedditAPI();
window.redditCrawlerAPI = new RedditCrawlerAPI();