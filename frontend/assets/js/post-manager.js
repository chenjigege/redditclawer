/**
 * 帖子管理模块
 * 管理帖子数据的显示、筛选、选择等
 */

class PostManager {
    constructor() {
        this.posts = [];
        this.selectedPosts = new Set();
        this.currentFilter = {
            pushStatus: 'all',
            subreddit: 'all',
            search: '',
            sortBy: 'first_crawled_at DESC'
        };
        this.viewMode = 'card'; // 'card' or 'list'
        
        // 分页相关
        this.currentPage = 1;
        this.perPage = 50;
        this.totalPages = 1;
        this.totalPosts = 0;
        
        // 事件监听器
        this.eventListeners = {
            postsUpdated: [],
            selectionChanged: [],
            filterChanged: []
        };
    }

    // ==================== 事件系统 ====================

    addEventListener(event, callback) {
        if (this.eventListeners[event]) {
            this.eventListeners[event].push(callback);
        }
    }

    removeEventListener(event, callback) {
        if (this.eventListeners[event]) {
            const index = this.eventListeners[event].indexOf(callback);
            if (index > -1) {
                this.eventListeners[event].splice(index, 1);
            }
        }
    }

    emit(event, data) {
        if (this.eventListeners[event]) {
            this.eventListeners[event].forEach(callback => callback(data));
        }
    }

    // ==================== 帖子数据管理 ====================

    async loadPosts(page = 1) {
        try {
            // 强制使用分页API
            const response = await redditAPI.getPosts({
                page: page || 1,
                per_page: this.perPage || 50,
                subreddit: this.currentFilter.subreddit !== 'all' ? this.currentFilter.subreddit : null,
                pushStatus: this.currentFilter.pushStatus !== 'all' ? this.currentFilter.pushStatus : null,
                orderBy: this.currentFilter.sortBy
            });

            if (response.success) {
                this.posts = response.posts || [];
                this.selectedPosts.clear();
                
                // 更新分页信息（兼容新旧API）
                if (response.pagination) {
                    // 新的分页API
                    this.currentPage = response.pagination.page;
                    this.totalPages = response.pagination.total_pages;
                    this.totalPosts = response.pagination.total;
                    this.updatePaginationUI(response.pagination);
                } else {
                    // 旧的API格式，模拟分页
                    const total = response.count || this.posts.length;
                    this.totalPosts = total;
                    this.totalPages = Math.ceil(total / this.perPage);
                    this.currentPage = 1;
                    
                    // 创建模拟的分页信息
                    const mockPagination = {
                        page: this.currentPage,
                        total_pages: this.totalPages,
                        total: this.totalPosts,
                        has_prev: false,
                        has_next: this.totalPages > 1
                    };
                    this.updatePaginationUI(mockPagination);
                }
                
                // 应用客户端筛选
                const filteredPosts = this.getFilteredPosts();
                
                this.emit('postsUpdated', {
                    posts: filteredPosts,
                    total: this.totalPosts,
                    page: this.currentPage,
                    totalPages: this.totalPages
                });
                
                console.log(`✅ 加载第 ${this.currentPage} 页，共 ${this.posts.length} 个帖子（总计 ${this.totalPosts} 条）`);
                return true;
            } else {
                console.error('加载帖子失败:', response.error);
                return false;
            }
        } catch (error) {
            console.error('加载帖子异常:', error);
            return false;
        }
    }

    // ==================== 选择管理 ====================

    selectPost(postId) {
        this.selectedPosts.add(postId);
        this.emit('selectionChanged', Array.from(this.selectedPosts));
    }

    deselectPost(postId) {
        this.selectedPosts.delete(postId);
        this.emit('selectionChanged', Array.from(this.selectedPosts));
    }

    togglePostSelection(postId) {
        if (this.selectedPosts.has(postId)) {
            this.deselectPost(postId);
        } else {
            this.selectPost(postId);
        }
    }

    selectAll() {
        const filteredPosts = this.getFilteredPosts();
        filteredPosts.forEach(post => this.selectedPosts.add(post.id));
        this.emit('selectionChanged', Array.from(this.selectedPosts));
    }

    clearSelection() {
        this.selectedPosts.clear();
        this.emit('selectionChanged', []);
    }

    getSelectedPosts() {
        return this.posts.filter(post => this.selectedPosts.has(post.id));
    }

    isPostSelected(postId) {
        return this.selectedPosts.has(postId);
    }

    // ==================== 分页控制 ====================
    
    updatePaginationUI(pagination) {
        const paginationContainer = document.getElementById('paginationContainer');
        const currentPageEl = document.getElementById('currentPage');
        const totalPagesEl = document.getElementById('totalPages');
        const totalPostsEl = document.getElementById('totalPosts');
        const prevBtn = document.getElementById('prevPageBtn');
        const nextBtn = document.getElementById('nextPageBtn');
        
        if (paginationContainer) {
            // 显示分页控件 - 直接使用传入的pagination.total
            paginationContainer.style.display = pagination.total > 0 ? 'block' : 'none';
            
            // 更新页码信息
            if (currentPageEl) currentPageEl.textContent = pagination.page;
            if (totalPagesEl) totalPagesEl.textContent = pagination.total_pages;
            if (totalPostsEl) totalPostsEl.textContent = pagination.total;
            
            // 更新按钮状态
            if (prevBtn) prevBtn.disabled = (pagination.page <= 1);
            if (nextBtn) nextBtn.disabled = (pagination.page >= pagination.total_pages);
        }
    }
    
    async goToPage(page) {
        if (page < 1 || page > this.totalPages) return;
        
        console.log(`📄 跳转到第 ${page} 页`);
        await this.loadPosts(page);
        
        // 滚动到顶部
        window.scrollTo({ top: 0, behavior: 'smooth' });
    }
    
    async nextPage() {
        if (this.currentPage < this.totalPages) {
            await this.goToPage(this.currentPage + 1);
        }
    }
    
    async prevPage() {
        if (this.currentPage > 1) {
            await this.goToPage(this.currentPage - 1);
        }
    }
    
    // ==================== 筛选和排序 ====================

    async setFilter(filterOptions) {
        this.currentFilter = { ...this.currentFilter, ...filterOptions };
        
        // 如果改变了数据库层面的筛选，需要重新加载（从第一页开始）
        if (filterOptions.pushStatus !== undefined || 
            filterOptions.sortBy !== undefined || 
            filterOptions.subreddit !== undefined) {
            this.currentPage = 1;  // 重置到第一页
            await this.loadPosts(1);
            
            // 加载完成后，获取筛选条件下的完整统计
            const filteredStats = await this.getFilteredStats();
            this.emit('statsUpdated', {
                ...this.getStats(),
                filteredStats: filteredStats
            });
        } else {
            // 只是客户端筛选，直接应用
            const filteredPosts = this.getFilteredPosts();
            this.emit('postsUpdated', {
                posts: filteredPosts,
                total: this.posts.length
            });
            
            // 更新统计
            this.emit('statsUpdated', this.getStats());
        }
        
        this.emit('filterChanged', this.currentFilter);
        console.log('🔍 应用筛选条件:', this.currentFilter);
    }

    getFilteredPosts() {
        let filteredPosts = [...this.posts];

        // 搜索筛选 (客户端)
        if (this.currentFilter.search) {
            const searchTerm = this.currentFilter.search.toLowerCase();
            filteredPosts = filteredPosts.filter(post =>
                post.title.toLowerCase().includes(searchTerm) ||
                post.author.toLowerCase().includes(searchTerm) ||
                post.subreddit.toLowerCase().includes(searchTerm)
            );
        }

        return filteredPosts;
    }

    // ==================== 视图模式 ====================

    setViewMode(mode) {
        if (mode === 'card' || mode === 'list') {
            this.viewMode = mode;
            console.log(`📱 切换视图模式: ${mode}`);
            
            // 保存到本地存储
            localStorage.setItem('reddit_crawler_view_mode', mode);
        }
    }

    getViewMode() {
        return this.viewMode;
    }

    loadViewMode() {
        const saved = localStorage.getItem('reddit_crawler_view_mode');
        if (saved) {
            this.viewMode = saved;
        }
        return this.viewMode;
    }

    // ==================== 统计信息 ====================

    getStats() {
        const all = this.posts;
        const filtered = this.getFilteredPosts();
        const selected = this.getSelectedPosts();

        // 按推送状态统计（基于当前加载的数据）
        const statusCounts = all.reduce((counts, post) => {
            const status = post.push_status || 'pending';
            counts[status] = (counts[status] || 0) + 1;
            return counts;
        }, {});

        return {
            // 使用分页的总数，而不是当前页的数量
            totalPosts: this.totalPosts || all.length,
            currentPagePosts: all.length, // 当前页的数量
            filteredPosts: filtered.length,
            selectedPosts: selected.length,
            statusCounts: statusCounts,
            pendingCount: statusCounts.pending || 0,
            pushedCount: statusCounts.pushed || 0,
            failedCount: statusCounts.failed || 0,
            // 添加当前筛选条件信息
            currentFilter: this.currentFilter
        };
    }

    // 简化版本：暂时禁用复杂的筛选统计
    async getFilteredStats() {
        // 暂时返回基于当前加载数据的统计，避免过多API调用
        const stats = this.getStats();
        return {
            total: stats.totalPosts,
            pending: stats.pendingCount,
            pushed: stats.pushedCount,
            failed: stats.failedCount
        };
    }

    // ==================== 数据导出 ====================

    async exportPosts(format = 'json', posts = null) {
        const exportPosts = posts || this.getFilteredPosts();
        
        if (exportPosts.length === 0) {
            throw new Error('没有要导出的数据');
        }

        const timestamp = new Date().toISOString().slice(0, 19).replace(/:/g, '-');
        
        try {
            switch (format.toLowerCase()) {
                case 'json':
                    return this.exportAsJSON(exportPosts, timestamp);
                case 'csv':
                    return this.exportAsCSV(exportPosts, timestamp);
                case 'txt':
                    return this.exportAsTXT(exportPosts, timestamp);
                case 'excel':
                    return await this.exportAsExcel(exportPosts, timestamp);
                default:
                    throw new Error('不支持的导出格式');
            }
        } catch (error) {
            console.error('❌ 导出数据失败:', error);
            throw error;
        }
    }

    exportAsJSON(posts, timestamp) {
        const exportData = {
            exportDate: new Date().toISOString(),
            exportFormat: 'json',
            totalPosts: posts.length,
            posts: posts
        };

        const content = JSON.stringify(exportData, null, 2);
        const filename = `reddit-posts-${timestamp}.json`;
        
        this.downloadFile(content, filename, 'application/json');
        console.log(`✅ 导出JSON: ${posts.length} 个帖子`);
        
        return { filename, content, count: posts.length };
    }

    exportAsCSV(posts, timestamp) {
        const headers = [
            '帖子ID', '标题', '作者', '子版块', '发布时间', '热度', '支持率', 
            '评论数', '推送状态', '爬取时间', 'Reddit链接'
        ];

        const rows = posts.map(post => [
            post.id,
            `"${post.title.replace(/"/g, '""')}"`,
            post.author,
            `r/${post.subreddit}`,
            this.formatTimestamp(post.created_utc),
            post.score,
            `${(post.upvote_ratio * 100).toFixed(1)}%`,
            post.num_comments,
            this.getStatusText(post.push_status),
            post.first_crawled_at,
            `https://reddit.com${post.permalink}`
        ]);

        const content = [headers, ...rows]
            .map(row => row.join(','))
            .join('\n');

        const filename = `reddit-posts-${timestamp}.csv`;
        this.downloadFile(content, filename, 'text/csv');
        console.log(`✅ 导出CSV: ${posts.length} 个帖子`);
        
        return { filename, content, count: posts.length };
    }

    exportAsTXT(posts, timestamp) {
        const content = posts.map(post => 
            `https://reddit.com${post.permalink}`
        ).join('\n');
        
        const filename = `reddit-links-${timestamp}.txt`;
        this.downloadFile(content, filename, 'text/plain');
        console.log(`✅ 导出TXT: ${posts.length} 个链接`);
        
        return { filename, content, count: posts.length };
    }

    async exportAsExcel(posts, timestamp) {
        try {
            // 构建查询参数
            const params = new URLSearchParams();
            
            // 获取当前筛选条件
            const currentSubreddit = this.getCurrentSubreddit();
            const currentPushStatus = this.getCurrentPushStatus();
            
            if (currentSubreddit && currentSubreddit !== 'all') {
                params.append('subreddit', currentSubreddit);
            }
            
            if (currentPushStatus && currentPushStatus !== 'all') {
                params.append('push_status', currentPushStatus);
            }
            
            // 设置导出数量限制
            params.append('limit', Math.min(posts.length, 1000));
            
            // 调用后端API
            const response = await fetch(`${this.apiEndpoint}/posts/export/excel?${params.toString()}`);
            
            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(errorData.error || `导出失败: ${response.statusText}`);
            }
            
            // 获取文件blob
            const blob = await response.blob();
            
            // 生成文件名
            const filename = `reddit-posts-${timestamp}.xlsx`;
            
            // 下载文件
            const url = window.URL.createObjectURL(blob);
            const link = document.createElement('a');
            link.href = url;
            link.download = filename;
            link.style.display = 'none';
            
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
            window.URL.revokeObjectURL(url);
            
            console.log(`✅ 导出Excel: ${posts.length} 个帖子`);
            
            return { filename, count: posts.length };
            
        } catch (error) {
            console.error('❌ Excel导出失败:', error);
            throw error;
        }
    }

    getCurrentSubreddit() {
        // 从UI组件获取当前选中的subreddit
        const subredditSelect = document.getElementById('subredditFilter');
        return subredditSelect ? subredditSelect.value : 'all';
    }

    getCurrentPushStatus() {
        // 从UI组件获取当前选中的推送状态
        const statusSelect = document.getElementById('pushStatusFilter');
        return statusSelect ? statusSelect.value : 'all';
    }

    downloadFile(content, filename, mimeType) {
        const blob = new Blob([content], { type: mimeType + ';charset=utf-8;' });
        const url = URL.createObjectURL(blob);
        
        const link = document.createElement('a');
        link.href = url;
        link.download = filename;
        link.style.display = 'none';
        
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        
        // 释放内存
        setTimeout(() => URL.revokeObjectURL(url), 100);
    }

    // ==================== 工具方法 ====================

    formatTimestamp(timestamp) {
        try {
            const date = new Date(timestamp * 1000);
            return date.toLocaleString('zh-CN');
        } catch (error) {
            return '未知时间';
        }
    }

    getStatusText(status) {
        const statusMap = {
            pending: '待推送',
            pushed: '已推送',
            failed: '推送失败'
        };
        return statusMap[status] || '未知';
    }

    findPostById(postId) {
        return this.posts.find(post => post.id === postId);
    }

    searchPosts(query) {
        this.setFilter({ search: query });
        return this.getFilteredPosts();
    }

    resetFilter() {
        this.currentFilter = {
            pushStatus: 'all',
            search: '',
            sortBy: 'first_crawled_at DESC'
        };
        this.loadPosts();
    }

    // ==================== 推送状态更新 ====================

    updatePostPushStatus(postId, status) {
        const post = this.findPostById(postId);
        if (post) {
            post.push_status = status;
            if (status === 'pushed') {
                post.pushed_at = new Date().toISOString();
            }
            
            // 重新渲染
            const filteredPosts = this.getFilteredPosts();
            this.emit('postsUpdated', {
                posts: filteredPosts,
                total: this.posts.length
            });
        }
    }

    batchUpdatePushStatus(postIds, status) {
        postIds.forEach(postId => {
            this.updatePostPushStatus(postId, status);
        });
    }
}

// 创建全局帖子管理器实例
window.postManager = new PostManager();