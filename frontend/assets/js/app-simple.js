/**
 * Reddit爬虫工具 - 简化版应用逻辑
 */

class RedditCrawlerApp {
    constructor() {
        this.currentTheme = 'all';
        this.crawlStatus = 'idle';
        this.crawlProgress = 0;
        this.crawlData = { total: 0, processed: 0, selected: 0, pending: 0, pushed: 0 };
        this.themes = [
            { id: 'all', name: '全部主题', icon: '🏠', count: 0 },
            { id: 'eufyMakeOfficial', name: 'eufyMakeOfficial', icon: '🎯', count: 0 },
            { id: 'lego', name: 'lego', icon: '🧱', count: 0 },
            { id: 'xToolOfficial', name: 'xTool', icon: '🔧', count: 0 },
            { id: 'cricut', name: 'cricut', icon: '✂️', count: 0 }
        ];
        this.recentActivities = [];
        this.apiStatus = { reddit: 'online', feishu: 'warning' };
        
        this.init();
    }

    init() {
        this.initEventListeners();
        this.initThemeSystem();
        this.initCrawlSystem();
        this.loadInitialData();
        console.log('Reddit爬虫应用已初始化');
    }

    initEventListeners() {
        // 移动端菜单切换
        const mobileMenuBtn = document.getElementById('mobileMenuBtn');
        if (mobileMenuBtn) {
            mobileMenuBtn.addEventListener('click', () => {
                document.getElementById('mobileMenu').classList.toggle('hidden');
            });
        }

        // 搜索框事件
        const searchInput = document.getElementById('searchInput');
        if (searchInput) {
            searchInput.addEventListener('input', (e) => this.handleSearch(e.target.value));
            searchInput.addEventListener('keypress', (e) => {
                if (e.key === 'Enter') {
                    this.performSearch(e.target.value);
                }
            });
        }

        // 快捷键支持
        document.addEventListener('keydown', (e) => {
            if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
                e.preventDefault();
                searchInput?.focus();
            }
        });
    }

    initThemeSystem() {
        this.createThemeTabs();
        
        // 绑定主题切换事件
        document.addEventListener('click', (e) => {
            if (e.target.closest('.theme-tab')) {
                const themeId = e.target.closest('.theme-tab').dataset.theme;
                this.switchTheme(themeId);
            }
        });
    }

    createThemeTabs() {
        const container = document.getElementById('themeTabsContainer');
        if (!container) return;

        container.innerHTML = '';
        this.themes.forEach(theme => {
            const button = document.createElement('button');
            button.className = `px-3 py-1.5 rounded-lg text-sm font-medium transition-colors theme-tab ${
                theme.id === this.currentTheme 
                    ? 'bg-orange-600 text-white' 
                    : 'bg-zinc-700 hover:bg-zinc-600 text-zinc-300'
            }`;
            button.dataset.theme = theme.id;
            button.innerHTML = `${theme.icon} ${theme.name}`;
            container.appendChild(button);
        });
    }

    switchTheme(themeId) {
        if (this.currentTheme === themeId) return;
        
        this.currentTheme = themeId;
        this.createThemeTabs();
        this.addActivity('theme_switch', `切换到主题: ${this.getThemeName(themeId)}`);
        console.log(`切换到主题: ${themeId}`);
    }

    getThemeName(themeId) {
        const theme = this.themes.find(t => t.id === themeId);
        return theme ? theme.name : '未知主题';
    }

    handleSearch(query) {
        if (query.length < 2) return;
        console.log(`搜索输入: ${query}`);
    }

    performSearch(query) {
        if (!query.trim()) return;
        console.log(`执行搜索: ${query}`);
        this.addActivity('search', `搜索: ${query}`);
    }

    initCrawlSystem() {
        const startBtn = document.getElementById('startCrawlBtn');
        const stopBtn = document.getElementById('stopCrawlBtn');
        
        if (startBtn) {
            startBtn.addEventListener('click', () => this.startCrawl());
        }
        
        if (stopBtn) {
            stopBtn.addEventListener('click', () => this.stopCrawl());
        }

        // 爬取配置表单
        this.initCrawlForm();
    }

    initCrawlForm() {
        const submitBtn = document.querySelector('button[class*="bg-gradient-to-r"]');
        if (submitBtn) {
            submitBtn.addEventListener('click', () => this.submitCrawlForm());
        }
    }

    submitCrawlForm() {
        const formData = this.collectFormData();
        console.log('爬取配置:', formData);
        
        if (this.validateFormData(formData)) {
            this.startCrawl(formData);
        } else {
            this.showNotification('请检查表单输入', 'error');
        }
    }

    collectFormData() {
        const data = {};
        const inputs = document.querySelectorAll('#subredditName, #maxResults, #sortType, #timeRange');
        
        inputs.forEach(input => {
            if (input.name || input.id) {
                const key = input.name || input.id;
                data[key] = input.value;
            }
        });

        return data;
    }

    validateFormData(data) {
        return data.subredditName && data.subredditName.trim().length > 0;
    }

    startCrawl(config = {}) {
        if (this.crawlStatus === 'running') return;

        this.crawlStatus = 'running';
        this.crawlProgress = 0;
        this.crawlData.processed = 0;
        
        this.updateCrawlUI();
        this.addActivity('crawl_start', '开始爬取任务');
        this.simulateCrawlProgress();
        this.updateCrawlButtons();
        
        console.log('开始爬取任务');
    }

    stopCrawl() {
        if (this.crawlStatus !== 'running') return;

        this.crawlStatus = 'idle';
        this.crawlProgress = 0;
        
        if (this.crawlProgressInterval) {
            clearInterval(this.crawlProgressInterval);
            this.crawlProgressInterval = null;
        }
        
        this.updateCrawlUI();
        this.addActivity('crawl_stop', '停止爬取任务');
        this.updateCrawlButtons();
        
        console.log('停止爬取任务');
    }

    simulateCrawlProgress() {
        this.crawlProgressInterval = setInterval(() => {
            if (this.crawlStatus === 'running') {
                this.crawlProgress += Math.random() * 5;
                this.crawlData.processed += Math.floor(Math.random() * 10) + 1;
                
                if (this.crawlProgress >= 100) {
                    this.crawlProgress = 100;
                    this.completeCrawl();
                }
                
                this.updateCrawlUI();
            }
        }, 1000);
    }

    completeCrawl() {
        this.crawlStatus = 'completed';
        this.stopCrawl();
        
        this.crawlData.total = this.crawlData.processed;
        this.crawlData.selected = Math.floor(this.crawlData.processed * 0.3);
        this.crawlData.pending = Math.floor(this.crawlData.processed * 0.2);
        
        this.updateStats();
        this.addActivity('crawl_complete', `爬取完成，共处理 ${this.crawlData.total} 条数据`);
        this.showNotification('爬取任务完成！', 'success');
    }

    updateCrawlUI() {
        // 更新进度条
        const progressBar = document.getElementById('progressBar');
        if (progressBar) {
            progressBar.style.width = `${this.crawlProgress}%`;
        }

        // 更新进度文本
        const progressText = document.getElementById('progressPercent');
        if (progressText) {
            progressText.textContent = `${Math.round(this.crawlProgress)}%`;
        }

        // 更新处理数量
        const processedText = document.getElementById('processedCount');
        if (processedText) {
            processedText.textContent = `已处理: ${this.crawlData.processed}`;
        }

        const totalText = document.getElementById('totalCount');
        if (totalText) {
            totalText.textContent = `总数: ${this.crawlData.total}`;
        }
    }

    updateCrawlButtons() {
        const startBtn = document.getElementById('startCrawlBtn');
        const stopBtn = document.getElementById('stopCrawlBtn');
        
        if (startBtn) {
            startBtn.disabled = this.crawlStatus === 'running';
            startBtn.style.opacity = this.crawlStatus === 'running' ? '0.5' : '1';
        }
        
        if (stopBtn) {
            stopBtn.disabled = this.crawlStatus !== 'running';
            stopBtn.style.opacity = this.crawlStatus !== 'running' ? '0.5' : '1';
        }
    }

    updateStats() {
        const stats = this.getStatsData();
        
        Object.keys(stats).forEach(key => {
            const element = document.getElementById(key);
            if (element) {
                element.textContent = stats[key].toLocaleString();
            }
        });
    }

    getStatsData() {
        return {
            totalPostsCount: this.crawlData.total || Math.floor(Math.random() * 1000) + 500,
            selectedCount: this.crawlData.selected || Math.floor(Math.random() * 100) + 20,
            pendingCount: this.crawlData.pending || Math.floor(Math.random() * 50) + 10,
            pushedCount: this.crawlData.pushed || Math.floor(Math.random() * 200) + 100
        };
    }

    addActivity(type, message) {
        const activity = {
            id: Date.now(),
            type,
            message,
            timestamp: new Date(),
            icon: this.getActivityIcon(type)
        };

        this.recentActivities.unshift(activity);
        
        if (this.recentActivities.length > 10) {
            this.recentActivities.pop();
        }

        this.updateActivitiesUI();
    }

    getActivityIcon(type) {
        const icons = {
            crawl_start: '🚀',
            crawl_stop: '⏹️',
            crawl_complete: '✅',
            theme_switch: '🎨',
            search: '🔍'
        };
        return icons[type] || '📝';
    }

    updateActivitiesUI() {
        const container = document.getElementById('activitiesContainer');
        if (!container) return;

        container.innerHTML = '';
        
        this.recentActivities.slice(0, 3).forEach(activity => {
            const activityElement = this.createActivityElement(activity);
            container.appendChild(activityElement);
        });
    }

    createActivityElement(activity) {
        const div = document.createElement('div');
        div.className = 'flex items-center gap-3';
        
        const timeAgo = this.getTimeAgo(activity.timestamp);
        
        div.innerHTML = `
            <div class="w-8 h-8 bg-gradient-to-br from-orange-400 to-red-500 rounded-full flex items-center justify-center text-white text-xs font-semibold">
                ${activity.icon}
            </div>
            <div class="flex-1 min-w-0">
                <p class="text-sm font-medium text-zinc-100">${activity.message}</p>
                <span class="text-xs text-zinc-400">${timeAgo}</span>
            </div>
        `;
        
        return div;
    }

    getTimeAgo(timestamp) {
        const now = new Date();
        const diff = now - timestamp;
        const minutes = Math.floor(diff / 60000);
        const hours = Math.floor(diff / 3600000);

        if (hours > 0) return `${hours}小时前`;
        if (minutes > 0) return `${minutes}分钟前`;
        return '刚刚';
    }

    showNotification(message, type = 'info') {
        const notification = document.createElement('div');
        notification.className = `fixed top-4 right-4 p-4 rounded-lg text-white z-50 transition-all duration-300 ${
            type === 'success' ? 'bg-green-600' :
            type === 'error' ? 'bg-red-600' : 'bg-blue-600'
        }`;
        notification.textContent = message;

        document.body.appendChild(notification);

        setTimeout(() => {
            notification.remove();
        }, 3000);
    }

    loadInitialData() {
        // 加载主题数据
        this.themes.forEach(theme => {
            theme.count = Math.floor(Math.random() * 1000) + 100;
        });

        // 加载统计数据
        this.updateStats();

        // 加载活动记录
        this.addActivity('app_start', '应用启动');
        
        // 定期更新统计数据
        setInterval(() => {
            this.updateStats();
        }, 10000);
    }

    destroy() {
        if (this.crawlProgressInterval) clearInterval(this.crawlProgressInterval);
    }
}

// 页面加载完成后初始化应用
document.addEventListener('DOMContentLoaded', function() {
    window.redditCrawlerApp = new RedditCrawlerApp();
});

// 页面卸载时清理资源
window.addEventListener('beforeunload', function() {
    if (window.redditCrawlerApp) {
        window.redditCrawlerApp.destroy();
    }
});
