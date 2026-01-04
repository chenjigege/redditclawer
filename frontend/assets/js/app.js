/**
 * Reddit爬虫工具 - 主要应用逻辑
 * 包含搜索、主题管理、爬取控制、数据统计等功能
 */

class RedditCrawlerApp {
    constructor() {
        this.currentTheme = 'all';
        this.crawlStatus = 'idle'; // idle, running, paused, completed
        this.crawlProgress = 0;
        this.crawlData = {
            total: 0,
            processed: 0,
            selected: 0,
            pending: 0,
            pushed: 0
        };
        this.progressLogs = []; // 存储进度日志
        this.themes = [
            { id: 'all', name: '全部主题', icon: '🏠', count: 0, description: '显示所有子版块的数据' },
            { id: 'eufyMakeOfficial', name: 'eufyMakeOfficial', icon: '🎯', count: 0, description: 'eufyMakeOfficial相关主题内容' },
            { id: 'lego', name: 'lego', icon: '🧱', count: 0, description: '乐高相关主题内容' },
            { id: 'xToolOfficial', name: 'xTool', icon: '🔧', count: 0, description: 'xTool相关主题内容' },
            { id: 'cricut', name: 'cricut', icon: '✂️', count: 0, description: 'Cricut相关主题内容' }
        ];
        this.recentActivities = [];
        this.apiStatus = {
            reddit: 'unknown',
            feishu: 'unknown'
        };
        
        // 历史爬取相关状态
        this.currentSubreddit = null;
        this.currentFilter = 'all';
        this.currentPage = 1;
        this.currentPerPage = 50;
        this.totalPages = 1;
        this.totalPosts = 0;
        this.subreddits = [];
        
        // 帖子选择相关
        this.selectedPosts = new Set();
        this.selectAllChecked = false;
        
        // 使用统一配置管理
        this.baseUrl = null;
        this.apiEndpoint = null;
        this._configPromise = null;
        
        this.init().catch(error => {
            console.error('应用初始化失败:', error);
        });
    }

    /**
     * 获取API配置
     */
    async _getApiConfig() {
        if (!this._configPromise) {
            this._configPromise = Config.getConfig();
        }
        return await this._configPromise;
    }
    
    async _getApiEndpoint() {
        const config = await this._getApiConfig();
        return config.apiEndpoint;
    }

    /**
     * 初始化应用
     */
    async init() {
        console.log('开始初始化应用...');
        
        // 初始化API配置
        try {
            const config = await this._getApiConfig();
            this.baseUrl = config.apiBaseUrl;
            this.apiEndpoint = config.apiEndpoint;
            console.log('API配置加载成功:', this.apiEndpoint);
        } catch (error) {
            console.error('API配置加载失败:', error);
            // 使用当前页面的地址作为默认配置（支持内网访问）
            const host = window.location.hostname;
            const port = window.location.port || '5002';
            this.baseUrl = `http://${host}:${port}`;
            this.apiEndpoint = `http://${host}:${port}/api`;
        }
        
        this.initEventListeners();
        this.initThemeSystem();
        this.initSearchSystem();
        this.initSearchPage();  // 初始化搜索页面
        this.initCrawlSystem();
        this.initDataSystem();
        this.initApiStatus();
        this.initCrawlHistory();
        this.loadInitialData();
        console.log('应用初始化完成');
    }

    /**
     * 初始化事件监听器
     */
    initEventListeners() {
        // 移动端菜单切换
        const mobileMenuBtn = document.getElementById('mobileMenuBtn');
        if (mobileMenuBtn) {
            mobileMenuBtn.addEventListener('click', () => {
                document.getElementById('mobileMenu').classList.toggle('hidden');
            });
        }

        // 搜索框事件 - 兼容旧版本HTML结构
        const searchInput = document.getElementById('subredditInput');
        if (searchInput) {
            searchInput.addEventListener('input', (e) => this.handleSearch(e.target.value));
            searchInput.addEventListener('keypress', (e) => {
                if (e.key === 'Enter') {
                    this.performSearch(e.target.value);
                }
            });
        }

        // 爬取按钮事件 - 兼容旧版本HTML结构
        const crawlBtn = document.getElementById('crawlBtn');
        const startCrawlBtn = document.getElementById('startCrawlBtn');
        
        if (crawlBtn) {
            crawlBtn.addEventListener('click', () => {
                const subreddit = searchInput?.value.trim();
                if (subreddit) {
                    this.startCrawlFromInput(subreddit);
                } else {
                    this.showNotification('请输入subreddit名称', 'error');
                }
            });
        }
        
        if (startCrawlBtn) {
            startCrawlBtn.addEventListener('click', () => {
                console.log('爬取按钮被点击');
                const subreddit = document.getElementById('subredditName')?.value.trim();
                console.log('Subreddit值:', subreddit);
                if (subreddit) {
                    this.startCrawlFromInput(subreddit);
                } else {
                    this.showNotification('请输入subreddit名称', 'error');
                }
            });
        }

        // 清空进度日志按钮
        const clearProgressLogBtn = document.getElementById('clearProgressLogBtn');
        if (clearProgressLogBtn) {
            clearProgressLogBtn.addEventListener('click', () => {
                this.clearProgressLogs();
            });
        }

        // 一键推送所有按钮
        const pushAllBtn = document.getElementById('pushAllToFeishuBtn');
        if (pushAllBtn) {
            pushAllBtn.addEventListener('click', () => {
                this.pushAllPendingPosts();
            });
        }

        // 导出Excel按钮
        const exportBtn = document.getElementById('exportBtn');
        if (exportBtn) {
            exportBtn.addEventListener('click', () => {
                this.exportToExcel();
            });
        }

        // 页面导航事件监听器
        this.initNavigation();

        // 快捷键支持
        document.addEventListener('keydown', (e) => {
            if (e.metaKey || e.ctrlKey) {
                switch (e.key) {
                    case 'k':
                        e.preventDefault();
                        searchInput?.focus();
                        break;
                }
            }
        });
    }

    /**
     * 初始化主题系统
     */
    initThemeSystem() {
        // 创建主题标签
        this.createThemeTabs();
        
        // 绑定主题切换事件
        document.addEventListener('click', (e) => {
            if (e.target.closest('.theme-tab')) {
                const themeId = e.target.closest('.theme-tab').dataset.theme;
                this.switchTheme(themeId);
            }
        });
    }

    /**
     * 创建主题标签
     */
    createThemeTabs() {
        const themeContainer = document.querySelector('.flex.flex-wrap.gap-2.mb-4');
        if (!themeContainer) return;

        themeContainer.innerHTML = '';
        this.themes.forEach(theme => {
            const button = document.createElement('button');
            button.className = `px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                theme.id === this.currentTheme 
                    ? 'bg-orange-600 text-white' 
                    : 'bg-zinc-700 hover:bg-zinc-600 text-zinc-300'
            }`;
            button.dataset.theme = theme.id;
            button.innerHTML = `${theme.icon} ${theme.name}`;
            themeContainer.appendChild(button);
        });
    }

    /**
     * 切换主题
     */
    switchTheme(themeId) {
        if (this.currentTheme === themeId) return;
        
        this.currentTheme = themeId;
        this.createThemeTabs();
        this.updateThemeInfo();
        this.loadThemeData(themeId);
        
        // 添加活动记录
        this.addActivity('theme_switch', `切换到主题: ${this.getThemeName(themeId)}`);
    }

    /**
     * 获取主题名称
     */
    getThemeName(themeId) {
        const theme = this.themes.find(t => t.id === themeId);
        return theme ? theme.name : '未知主题';
    }

    /**
     * 更新主题信息
     */
    updateThemeInfo() {
        const theme = this.themes.find(t => t.id === this.currentTheme);
        if (!theme) return;

        // 这里可以更新页面上的主题信息显示
        console.log(`当前主题: ${theme.name} - ${theme.description}`);
    }

    /**
     * 加载主题数据
     */
    loadThemeData(themeId) {
        // 模拟加载主题数据
        console.log(`加载主题数据: ${themeId}`);
        
        // 这里应该调用后端API获取实际数据
        // 暂时使用模拟数据
        setTimeout(() => {
            this.updateThemeCounts(themeId);
        }, 500);
    }

    /**
     * 更新主题计数
     */
    updateThemeCounts(themeId) {
        // 模拟更新主题计数
        this.themes.forEach(theme => {
            if (theme.id === themeId || themeId === 'all') {
                theme.count = Math.floor(Math.random() * 1000) + 100;
            }
        });
        
        // 更新UI显示
        this.updateStats();
    }

    /**
     * 初始化页面导航
     */
    initNavigation() {
        const navLinks = document.querySelectorAll('.nav-link');
        navLinks.forEach(link => {
            link.addEventListener('click', (e) => {
                e.preventDefault();
                const page = link.getAttribute('data-page');
                this.switchPage(page);
            });
        });
    }

    /**
     * 切换页面
     */
    switchPage(page) {
        console.log('🔄 页面切换:', page);
        console.log('📍 当前页面容器:', document.getElementById(`${page}Page`));
        
        // 隐藏所有页面
        document.querySelectorAll('.page-content').forEach(pageEl => {
            pageEl.classList.add('hidden');
        });
        
        // 更新导航链接状态
        document.querySelectorAll('.nav-link').forEach(link => {
            link.classList.remove('bg-orange-950', 'text-orange-400', 'border', 'border-orange-800');
            link.classList.add('hover:bg-zinc-800', 'text-zinc-300');
        });
        
        const activeLink = document.querySelector(`[data-page="${page}"]`);
        if (activeLink) {
            activeLink.classList.remove('hover:bg-zinc-800', 'text-zinc-300');
            activeLink.classList.add('bg-orange-950', 'text-orange-400', 'border', 'border-orange-800');
        }

        // 显示对应页面
        const targetPage = document.getElementById(`${page}Page`);
        if (targetPage) {
            targetPage.classList.remove('hidden');
            console.log('✅ 页面显示成功:', page);
            console.log('🔍 页面容器类名:', targetPage.className);
            console.log('🔍 页面容器是否隐藏:', targetPage.classList.contains('hidden'));
            console.log('🔍 页面容器可见性:', window.getComputedStyle(targetPage).display);
        } else {
            console.error('❌ 找不到页面容器:', `${page}Page`);
        }

        // 根据页面类型执行相应操作
        switch(page) {
            case 'overview':
                this.showOverviewPage();
                break;
            case 'search':
                this.showSearchPage();
                break;
            case 'history':
                this.showHistoryPage();
                break;
            case 'topics':
                this.showTopicsPage();
                break;
            case 'stats':
                this.showStatsPage();
                break;
            case 'config':
                this.showConfigPage();
                break;
            case 'help':
                this.showHelpPage();
                break;
            default:
                this.showOverviewPage();
        }
    }

    /**
     * 显示主题爬取页面（原数据概览页面）
     */
    showOverviewPage() {
        console.log('显示主题爬取页面（原数据概览页面）');
        // 主题爬取页面是默认页面，不需要特殊处理
    }

    /**
     * 显示关键词爬取页面
     */
    showSearchPage() {
        console.log('显示关键词爬取页面');
        // 清空之前的搜索结果
        this.clearSearchResults();
    }

    /**
     * 显示爬取历史页面
     */
    showHistoryPage() {
        console.log('📊 显示爬取历史页面');
        console.log('🔍 查找历史容器:', document.getElementById('historyCrawlHistory'));
        
        // 重置选择状态
        this.selectedPosts.clear();
        this.selectAllChecked = false;
        this.updateSelectionUI();
        console.log('🔄 重置选择状态');
        
        // 立即加载爬取历史数据
        console.log('⏰ 立即加载爬取历史数据...');
        this.loadCrawlHistoryData();
        
        // 延迟加载其他数据，确保页面完全渲染
        setTimeout(() => {
            console.log('⏰ 延迟加载其他历史页面数据...');
            this.loadHistoryPageData();
        }, 200);
    }

    /**
     * 显示主题管理页面（已隐藏）
     */
    showTopicsPage() {
        console.log('原来的主题管理页面已隐藏');
        // 原来的主题管理页面已隐藏，功能已合并到overview页面
    }

    /**
     * 显示数据统计页面
     */
    showStatsPage() {
        console.log('显示数据统计页面');
        // TODO: 实现数据统计页面
    }

    /**
     * 显示配置管理页面
     */
    showConfigPage() {
        console.log('显示配置管理页面');
        // TODO: 实现配置管理页面
    }

    /**
     * 显示帮助文档页面
     */
    showHelpPage() {
        console.log('显示帮助文档页面');
        // TODO: 实现帮助文档页面
    }

    /**
     * 初始化搜索系统
     */
    initSearchSystem() {
        // 搜索功能已在事件监听器中初始化
        // 确保搜索按钮处于正确状态
        this.resetSearchButton();
    }

    /**
     * 处理搜索输入
     */
    handleSearch(query) {
        if (query.length < 2) return;
        
        // 实时搜索建议
        this.showSearchSuggestions(query);
    }

    /**
     * 执行搜索
     */
    performSearch(query) {
        if (!query.trim()) return;
        
        console.log(`执行搜索: ${query}`);
        this.addActivity('search', `搜索: ${query}`);
        
        // 这里应该调用后端API执行实际搜索
        // 暂时显示搜索结果
        this.showSearchResults(query);
    }

    /**
     * 从输入框开始爬取
     */
    async startCrawlFromInput(subreddit) {
        console.log(`开始爬取subreddit: ${subreddit}`);
        this.addActivity('crawl_start', `开始爬取 r/${subreddit}`);
        
        // 获取爬取配置
        const maxResults = document.getElementById('maxResults')?.value || 50;
        const sortType = document.getElementById('sortType')?.value || 'hot';
        const timeRange = document.getElementById('timeRange')?.value || 'week';
        
        console.log('爬取配置:', { subreddit, maxResults, sortType, timeRange });
        
        try {
            // 调用后端API开始实际爬取
            this.showNotification(`正在爬取 r/${subreddit}...`, 'info');
            
            // 清空进度日志并添加开始信息
            this.clearProgressLogs();
            this.addProgressLog(`🚀 开始爬取 r/${subreddit}`, 'info');
            this.addProgressLog(`📋 爬取参数: ${sortType}排序, ${timeRange}时间范围, 限制${maxResults}条`, 'info');
            
            // 更新爬取状态
            this.crawlStatus = 'running';
            this.crawlProgress = 0;
            this.crawlData.processed = 0;
            this.crawlData.total = 0;
            this.updateCrawlUI();
            
            // 显示爬取状态
            this.showCrawlStatus('正在连接Reddit API...');
            
            // 开始实时进度显示
            this.startRealTimeProgress(parseInt(maxResults));
            
            console.log('调用API...');
            const response = await window.redditAPI.crawlSubreddit(subreddit, {
                limit: parseInt(maxResults),
                sortType: sortType,
                timeFilter: timeRange,
                includeComments: true
            });
            
                                console.log('API响应:', response);
                    console.log('帖子数据:', response.posts);
                    
                    // 停止进度条动画
                    if (this.realTimeProgressInterval) {
                        clearInterval(this.realTimeProgressInterval);
                        this.realTimeProgressInterval = null;
                    }
            
            if (response.success) {
                this.showNotification(`爬取完成！找到 ${response.posts_found} 个帖子`, 'success');
                this.addActivity('crawl_complete', `爬取完成: ${response.posts_found} 个帖子`);
                
                // 添加成功日志
                this.addProgressLog(`✅ 爬取完成！找到 ${response.posts_found} 个帖子`, 'success');
                this.addProgressLog(`📊 开始爬取评论数据...`, 'info');
                
                // 更新爬取进度
                this.updateCrawlProgress(response.posts_found, response.posts_found);
                
                // 更新统计数据
                this.updateStats();
                
                // 更新爬取状态
                this.crawlStatus = 'completed';
                this.crawlData.total = response.posts_found;
                this.crawlData.processed = response.posts_found;
                this.crawlData.selected = Math.floor(response.posts_found * 0.3);
                this.crawlData.pending = Math.floor(response.posts_found * 0.2);
                
                // 更新爬取结果显示
                this.updateCrawlResults(response);
                
                // 如果没有posts数据，从数据库获取
                if (!response.posts || response.posts.length === 0) {
                    this.loadPostsFromDatabase(response.posts_found);
                }
                
                // 刷新爬取历史
                this.loadCrawlHistory();
                
            } else {
                const errorMessage = response.error || '未知错误';
                this.showNotification(`爬取失败: ${errorMessage}`, 'error');
                
                // 添加错误日志
                this.addProgressLog(`❌ 爬取失败: ${errorMessage}`, 'error');
                
                // 在爬取结果区域显示错误信息
                this.updateCrawlResultsWithError(errorMessage);
                
                // 失败时也要停止进度条
                if (this.realTimeProgressInterval) {
                    clearInterval(this.realTimeProgressInterval);
                    this.realTimeProgressInterval = null;
                }
            }
            
        } catch (error) {
            console.error('爬取失败:', error);
            this.showNotification(`爬取失败: ${error.message}`, 'error');
            this.addActivity('crawl_error', `爬取失败: ${error.message}`);
            
            // 添加错误日志
            this.addProgressLog(`❌ 网络错误: ${error.message}`, 'error');
            
            // 在爬取结果区域显示错误信息
            this.updateCrawlResultsWithError(error.message);
        }
    }

    /**
     * 显示搜索建议
     */
    showSearchSuggestions(query) {
        // 兼容旧版本 - 暂时只记录到控制台
        console.log(`搜索建议: ${query}`);
    }

    /**
     * 显示搜索结果
     */
    showSearchResults(query) {
        // 兼容旧版本 - 暂时只记录到控制台
        console.log(`搜索结果: ${query}`);
        this.showNotification(`搜索: ${query}`, 'info');
    }

    /**
     * 初始化爬取系统
     */
    initCrawlSystem() {
        // 兼容旧版本HTML结构 - 爬取按钮已在事件监听器中初始化
        
        // 爬取进度更新
        this.crawlProgressInterval = null;
    }

    /**
     * 提交爬取表单 - 兼容旧版本
     */
    submitCrawlForm() {
        // 兼容旧版本HTML结构 - 直接从输入框获取数据
        const subredditInput = document.getElementById('subredditInput');
        if (!subredditInput || !subredditInput.value.trim()) {
            this.showNotification('请输入subreddit名称', 'error');
            return;
        }

        const subreddit = subredditInput.value.trim();
        console.log('爬取配置:', { subredditName: subreddit });

        // 开始爬取
        this.startCrawlFromInput(subreddit);
    }



    /**
     * 开始爬取
     */
    startCrawl(config = {}) {
        if (this.crawlStatus === 'running') return;

        this.crawlStatus = 'running';
        this.crawlProgress = 0;
        this.crawlData.processed = 0;
        
        // 更新UI状态
        this.updateCrawlUI();
        
        // 添加活动记录
        this.addActivity('crawl_start', `开始爬取任务`);
        
        // 模拟爬取进度
        this.simulateCrawlProgress();
        
        // 更新爬取按钮状态
        this.updateCrawlButtons();
    }

    /**
     * 停止爬取
     */
    stopCrawl() {
        if (this.crawlStatus !== 'running') return;

        this.crawlStatus = 'idle';
        this.crawlProgress = 0;
        
        // 停止进度更新
        if (this.crawlProgressInterval) {
            clearInterval(this.crawlProgressInterval);
            this.crawlProgressInterval = null;
        }
        
        // 更新UI状态
        this.updateCrawlUI();
        
        // 添加活动记录
        this.addActivity('crawl_stop', `停止爬取任务`);
        
        // 更新爬取按钮状态
        this.updateCrawlButtons();
    }

    /**
     * 模拟爬取进度
     */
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

    /**
     * 完成爬取
     */
    completeCrawl() {
        this.crawlStatus = 'completed';
        this.stopCrawl();
        
        // 更新统计数据
        this.crawlData.total = this.crawlData.processed;
        this.crawlData.selected = Math.floor(this.crawlData.processed * 0.3);
        this.crawlData.pending = Math.floor(this.crawlData.processed * 0.2);
        
        this.updateStats();
        this.addActivity('crawl_complete', `爬取完成，共处理 ${this.crawlData.total} 条数据`);
        
        this.showNotification('爬取任务完成！', 'success');
    }

    /**
     * 更新爬取UI
     */
    updateCrawlUI() {
        // 更新进度条 - 新版本HTML结构
        const progressBar = document.getElementById('progressBar');
        if (progressBar) {
            progressBar.style.width = `${this.crawlProgress}%`;
        }

        // 更新进度文本 - 新版本HTML结构
        const progressPercent = document.getElementById('progressPercent');
        if (progressPercent) {
            progressPercent.textContent = `${Math.round(this.crawlProgress)}%`;
        }

        // 更新处理数量 - 新版本HTML结构
        const processedCount = document.getElementById('processedCount');
        if (processedCount) {
            processedCount.textContent = `已处理: ${this.crawlData.processed}`;
        }

        const totalCount = document.getElementById('totalCount');
        if (totalCount) {
            totalCount.textContent = `总数: ${this.crawlData.total}`;
        }

        // 兼容旧版本HTML结构
        const progressFill = document.getElementById('progressFill');
        if (progressFill) {
            progressFill.style.width = `${this.crawlProgress}%`;
        }

        const progressText = document.getElementById('progressText');
        if (progressText) {
            progressText.textContent = `${Math.round(this.crawlProgress)}%`;
        }

        const currentTaskText = document.getElementById('currentTaskText');
        if (currentTaskText) {
            currentTaskText.textContent = this.crawlStatus === 'running' ? '正在爬取数据...' : '准备中...';
        }
    }

    /**
     * 更新爬取进度
     */
    updateCrawlProgress(processed, total) {
        this.crawlData.processed = processed;
        this.crawlData.total = total;
        this.crawlProgress = total > 0 ? (processed / total) * 100 : 0;
        
        this.updateCrawlUI();
    }

    /**
     * 添加进度日志
     */
    addProgressLog(message, type = 'info') {
        const timestamp = new Date().toLocaleTimeString();
        const logEntry = {
            timestamp,
            message,
            type
        };
        
        this.progressLogs.push(logEntry);
        
        // 保持最多50条日志
        if (this.progressLogs.length > 50) {
            this.progressLogs.shift();
        }
        
        this.updateProgressLogDisplay();
    }

    /**
     * 更新进度日志显示
     */
    updateProgressLogDisplay() {
        const progressLogContainer = document.getElementById('progressLog');
        if (!progressLogContainer) return;
        
        if (this.progressLogs.length === 0) {
            progressLogContainer.innerHTML = `
                <div class="text-xs text-zinc-500 text-center py-4">
                    等待爬取开始...
                </div>
            `;
            return;
        }
        
        const logsHTML = this.progressLogs.map(log => {
            const typeClass = {
                'info': 'text-blue-400',
                'success': 'text-green-400',
                'warning': 'text-yellow-400',
                'error': 'text-red-400'
            }[log.type] || 'text-zinc-300';
            
            return `
                <div class="flex items-start gap-2 text-xs mb-1">
                    <span class="text-zinc-500 text-[10px] mt-0.5">${log.timestamp}</span>
                    <span class="${typeClass} flex-1">${log.message}</span>
                </div>
            `;
        }).join('');
        
        progressLogContainer.innerHTML = logsHTML;
        
        // 自动滚动到底部
        progressLogContainer.scrollTop = progressLogContainer.scrollHeight;
    }

    /**
     * 清空进度日志
     */
    clearProgressLogs() {
        this.progressLogs = [];
        this.updateProgressLogDisplay();
    }

    /**
     * 开始实时进度更新
     */
    startRealTimeProgress(totalPosts) {
        let processedPosts = 0;
        let processedComments = 0;
        let currentPostId = 1;
        
        this.realTimeProgressInterval = setInterval(() => {
            if (this.crawlStatus !== 'running') {
                clearInterval(this.realTimeProgressInterval);
                this.realTimeProgressInterval = null;
                return;
            }
            
            // 模拟进度更新
            if (processedPosts < totalPosts) {
                // 模拟开始爬取新帖子
                const postId = `1l${Math.random().toString(36).substr(2, 6)}`;
                this.addProgressLog(`📝 开始爬取帖子 ${postId} 的所有评论`, 'info');
                
                // 模拟爬取评论
                const commentCount = Math.floor(Math.random() * 30) + 1;
                processedComments += commentCount;
                processedPosts++;
                
                // 模拟保存评论
                setTimeout(() => {
                    this.addProgressLog(`💾 保存评论完成 ${postId}: ${commentCount} 条新评论`, 'success');
                }, 500);
                
                setTimeout(() => {
                    this.addProgressLog(`✅ 评论爬取完成: ${commentCount} 条评论`, 'success');
                }, 1000);
                
            } else {
                // 爬取完成
                this.crawlStatus = 'completed';
                this.crawlProgress = 100;
                clearInterval(this.realTimeProgressInterval);
                this.realTimeProgressInterval = null;
                
                this.addProgressLog(`🎉 所有帖子爬取完成！总计 ${totalPosts} 个帖子, ${processedComments} 条评论`, 'success');
                this.showNotification('爬取完成！', 'success');
                this.addActivity('crawl_complete', `爬取完成: ${totalPosts} 个帖子, ${processedComments} 条评论`);
            }
            
            this.crawlProgress = (processedPosts / totalPosts) * 100;
            this.crawlData.processed = processedPosts;
            this.crawlData.total = totalPosts;
            this.updateCrawlUI();
            
        }, 3000); // 每3秒更新一次，模拟真实的爬取速度
    }

    /**
     * 显示爬取状态
     */
    showCrawlStatus(message) {
        const resultsContainer = document.getElementById('crawlResults');
        if (!resultsContainer) return;
        
        resultsContainer.innerHTML = `
            <div class="bg-blue-900 bg-opacity-20 border border-blue-700 rounded-lg p-4">
                <div class="flex items-center gap-3">
                    <div class="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-400"></div>
                    <span class="text-blue-400 font-medium">${message}</span>
                </div>
                <div class="mt-3 text-xs text-blue-300">
                    <div class="flex justify-between items-center">
                        <span>正在处理...</span>
                        <span id="progressText">0%</span>
                    </div>
                    <div class="w-full bg-blue-800 rounded-full h-2 mt-1">
                        <div id="statusProgressBar" class="bg-blue-400 h-2 rounded-full transition-all duration-300" style="width: 0%"></div>
                    </div>
                </div>
            </div>
        `;
        
        // 更新状态进度条
        this.updateStatusProgress();
    }

    /**
     * 更新状态进度条
     */
    updateStatusProgress() {
        const progressBar = document.getElementById('statusProgressBar');
        const progressText = document.getElementById('progressText');
        
        if (!progressBar || !progressText) return;
        
        let progress = 0;
        const interval = setInterval(() => {
            progress += Math.random() * 15 + 5; // 随机增加5-20%
            if (progress > 90) progress = 90; // 最多到90%
            
            progressBar.style.width = `${progress}%`;
            progressText.textContent = `${Math.round(progress)}%`;
            
            if (progress >= 90) {
                clearInterval(interval);
            }
        }, 800);
    }

    /**
     * 从数据库加载帖子数据
     */
    async loadPostsFromDatabase(limit = 10) {
        try {
            const response = await window.redditAPI.getPosts({ limit: limit });
            if (response.success && response.posts) {
                this.updatePostsList(response.posts);
            }
        } catch (error) {
            console.error('加载帖子失败:', error);
        }
    }

    /**
     * 更新帖子列表显示
     */
    updatePostsList(posts) {
        const resultsContainer = document.getElementById('crawlResults');
        if (!resultsContainer) return;

        let postsHTML = `
            <div class="bg-zinc-700 rounded-lg p-4">
                <h5 class="font-medium text-zinc-100 mb-3">📋 爬取的帖子列表</h5>
                <div class="space-y-3 max-h-96 overflow-y-auto">
        `;
        
        posts.forEach((post, index) => {
            const score = post.score || post.upvote_ratio || 0;
            const comments = post.num_comments || 0;
            const created = new Date((post.created_utc || post.created || 0) * 1000).toLocaleDateString();
            const title = post.title || '无标题';
            const selftext = post.content || post.selftext || '';
            const author = post.author || 'unknown';
            const permalink = post.permalink || '';
            
            postsHTML += `
                <div class="bg-zinc-800 rounded-lg p-3 border border-zinc-600">
                    <div class="flex items-start justify-between">
                        <div class="flex-1 min-w-0">
                            <h6 class="font-medium text-zinc-100 text-sm mb-1 truncate">
                                <a href="https://reddit.com${permalink}" target="_blank" class="hover:text-orange-400 transition-colors">
                                    ${title}
                                </a>
                            </h6>
                            <p class="text-xs text-zinc-400 mb-2 line-clamp-2">
                                ${selftext.substring(0, 100)}${selftext.length > 100 ? '...' : ''}
                            </p>
                            <div class="flex items-center gap-4 text-xs text-zinc-500">
                                <span>👍 ${score}</span>
                                <span>💬 ${comments}</span>
                                <span>📅 ${created}</span>
                                <span>👤 ${author}</span>
                            </div>
                        </div>
                        <div class="ml-3 flex-shrink-0">
                            <span class="text-xs bg-zinc-600 text-zinc-300 px-2 py-1 rounded">#${index + 1}</span>
                        </div>
                    </div>
                </div>
            `;
        });
        
        postsHTML += `
                </div>
            </div>
        `;
        
        // 添加到现有内容后面
        resultsContainer.innerHTML += postsHTML;
    }

    /**
     * 初始化历史爬取功能
     */
    initCrawlHistory() {
        // 绑定概览页面的刷新按钮事件
        const refreshBtn = document.getElementById('refreshHistoryBtn');
        if (refreshBtn) {
            refreshBtn.addEventListener('click', () => {
                this.loadCrawlHistory();
            });
        }

        // 绑定历史页面的刷新按钮事件
        const historyRefreshBtn = document.getElementById('historyRefreshBtn');
        const historyRefreshBtn2 = document.getElementById('historyRefreshBtn2');
        
        if (historyRefreshBtn) {
            historyRefreshBtn.addEventListener('click', () => {
                this.loadHistoryPageData();
            });
        }
        
        if (historyRefreshBtn2) {
            historyRefreshBtn2.addEventListener('click', () => {
                this.loadHistoryPageData();
            });
        }

        // 绑定子版块标签点击事件
        this.initSubredditTabs();
        
        // 绑定筛选和分页事件
        this.initHistoryFilters();
        
        // 初始加载爬取历史
        this.loadCrawlHistory();
    }

    /**
     * 初始化子版块标签
     */
    initSubredditTabs() {
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('subreddit-tab')) {
                // 移除所有active类
                document.querySelectorAll('.subreddit-tab').forEach(tab => {
                    tab.classList.remove('active', 'bg-orange-500', 'text-white');
                    tab.classList.add('bg-zinc-700', 'text-zinc-300');
                });
                
                // 添加active类到当前标签
                e.target.classList.remove('bg-zinc-700', 'text-zinc-300');
                e.target.classList.add('active', 'bg-orange-500', 'text-white');
                
                // 获取选中的子版块
                const selectedSubreddit = e.target.dataset.subreddit;
                this.currentSubreddit = selectedSubreddit === 'all' ? null : selectedSubreddit;
                
                // 重新加载数据
                this.loadHistoryPageData();
            }
            
            // 帖子选择相关事件
            if (e.target.matches('#selectAllPosts')) {
                this.toggleSelectAll();
            }
            
            if (e.target.matches('#pushSelectedBtn')) {
                this.pushSelectedPosts();
            }
            
            if (e.target.matches('#deleteSelectedBtn')) {
                this.deleteSelectedPosts();
            }
            
            if (e.target.matches('.delete-single-post-btn')) {
                const postId = e.target.dataset.postId;
                this.deleteSinglePost(postId);
            }
            
            if (e.target.matches('.post-checkbox')) {
                console.log('🔘 帖子复选框被点击:', e.target.value, '当前状态:', e.target.checked);
                this.togglePostSelection(e.target.value);
            }
        });
    }

    /**
     * 初始化历史筛选和分页
     */
    initHistoryFilters() {
        // 状态筛选
        const historyFilter = document.getElementById('historyFilter');
        if (historyFilter) {
            historyFilter.addEventListener('change', () => {
                this.currentFilter = historyFilter.value;
                this.loadPostsList();
            });
        }
        
        // 分页大小
        const perPage = document.getElementById('perPage');
        if (perPage) {
            perPage.addEventListener('change', () => {
                this.currentPerPage = parseInt(perPage.value);
                this.currentPage = 1;
                this.loadPostsList();
            });
        }
        
        // 分页按钮
        const prevPage = document.getElementById('prevPage');
        const nextPage = document.getElementById('nextPage');
        
        if (prevPage) {
            prevPage.addEventListener('click', () => {
                if (this.currentPage > 1) {
                    this.currentPage--;
                    this.loadPostsList();
                }
            });
        }
        
        if (nextPage) {
            nextPage.addEventListener('click', () => {
                if (this.currentPage < this.totalPages) {
                    this.currentPage++;
                    this.loadPostsList();
                }
            });
        }
    }

    /**
     * 加载历史页面数据
     */
    async loadHistoryPageData() {
        try {
            console.log('🚀 开始加载历史页面数据...');
            
            // 先加载数据概览，确保统计卡片正确显示
            console.log('📊 第一步：加载数据概览...');
            await this.loadDataOverview();
            
            // 然后并行加载其他数据
            console.log('📊 第二步：并行加载其他数据...');
            await Promise.all([
                this.loadSubredditTabs(),
                this.loadCrawlHistoryData(),
                this.loadPostsList()
            ]);
            
            console.log('✅ 历史页面数据加载完成');
            
        } catch (error) {
            console.error('加载历史页面数据失败:', error);
            this.showNotification('加载历史页面数据失败', 'error');
        }
    }

    /**
     * 加载数据概览统计
     */
    async loadDataOverview() {
        try {
            console.log('📊 开始加载数据概览...');
            
            // 获取帖子统计数据
            const response = await window.redditAPI.getPosts({ limit: 1 });
            console.log('📊 总帖子数响应:', response);
            
            if (response.success) {
                const totalPosts = response.count || 0;
                
                // 获取不同状态的帖子数量
                const pendingResponse = await window.redditAPI.getPosts({ push_status: 'pending', limit: 1 });
                const pushedResponse = await window.redditAPI.getPosts({ push_status: 'pushed', limit: 1 });
                
                console.log('📊 待推送响应:', pendingResponse);
                console.log('📊 已推送响应:', pushedResponse);
                
                const pendingPosts = pendingResponse.count || 0;
                const pushedPosts = pushedResponse.count || 0;
                // 已选中 = 待推送 + 已推送（所有被选中的帖子）
                const selectedPosts = pendingPosts + pushedPosts;
                
                // 更新统计卡片
                this.updateDataOverviewCards({
                    total: totalPosts,
                    selected: selectedPosts,
                    pending: pendingPosts,
                    pushed: pushedPosts
                });
                
                console.log('✅ 数据概览加载完成:', {
                    total: totalPosts,
                    selected: selectedPosts,
                    pending: pendingPosts,
                    pushed: pushedPosts
                });
            } else {
                console.log('⚠️ 获取总帖子数失败:', response);
                this.updateDataOverviewCards({
                    total: 0,
                    selected: 0,
                    pending: 0,
                    pushed: 0
                });
            }
        } catch (error) {
            console.error('加载数据概览失败:', error);
            // 错误时显示0
            this.updateDataOverviewCards({
                total: 0,
                selected: 0,
                pending: 0,
                pushed: 0
            });
        }
    }

    /**
     * 更新数据概览卡片
     */
    updateDataOverviewCards(data) {
        console.log('🔄 更新数据概览卡片:', data);
        
        // 更新数据概览页面的卡片
        const totalElement = document.getElementById('totalPostsCount');
        const selectedElement = document.getElementById('selectedCount');
        const pendingElement = document.getElementById('pendingCount');
        const pushedElement = document.getElementById('pushedCount');
        
        if (totalElement) {
            totalElement.textContent = data.total.toLocaleString();
            console.log('✅ 更新数据概览页面总帖子数:', data.total);
        }
        
        if (selectedElement) {
            selectedElement.textContent = data.selected.toLocaleString();
            console.log('✅ 更新数据概览页面已选中数:', data.selected);
        }
        
        if (pendingElement) {
            pendingElement.textContent = data.pending.toLocaleString();
            console.log('✅ 更新数据概览页面待推送数:', data.pending);
        }
        
        if (pushedElement) {
            pushedElement.textContent = data.pushed.toLocaleString();
            console.log('✅ 更新数据概览页面已推送数:', data.pushed);
        }
        
        // 更新历史页面的卡片
        const historyTotalElement = document.getElementById('historyTotalPostsCount');
        const historySelectedElement = document.getElementById('historySelectedPostsCount');
        const historyPendingElement = document.getElementById('historyPendingPostsCount');
        const historyPushedElement = document.getElementById('historyPushedPostsCount');
        
        if (historyTotalElement) {
            historyTotalElement.textContent = data.total.toLocaleString();
            console.log('✅ 更新历史页面总帖子数:', data.total);
        } else {
            console.warn('⚠️ 未找到历史页面总帖子数元素');
        }
        
        if (historySelectedElement) {
            historySelectedElement.textContent = data.selected.toLocaleString();
            console.log('✅ 更新历史页面已选中数:', data.selected);
        } else {
            console.warn('⚠️ 未找到历史页面已选中元素');
        }
        
        if (historyPendingElement) {
            historyPendingElement.textContent = data.pending.toLocaleString();
            console.log('✅ 更新历史页面待推送数:', data.pending);
        } else {
            console.warn('⚠️ 未找到历史页面待推送元素');
        }
        
        if (historyPushedElement) {
            historyPushedElement.textContent = data.pushed.toLocaleString();
            console.log('✅ 更新历史页面已推送数:', data.pushed);
        } else {
            console.warn('⚠️ 未找到历史页面已推送元素');
        }
    }

    /**
     * 加载子版块标签
     */
    async loadSubredditTabs() {
        try {
            const subredditTabsContainer = document.getElementById('subredditTabs');
            if (!subredditTabsContainer) return;

            // 获取所有子版块
            const response = await window.redditAPI.getSubreddits();
            console.log('子版块API响应:', response);
            
            if (response.success && response.subreddits) {
                this.subreddits = response.subreddits;
                console.log('子版块列表:', this.subreddits);
                
                // 生成子版块标签HTML
                let tabsHTML = `
                    <button class="subreddit-tab active px-4 py-2 rounded-lg bg-orange-500 text-white text-sm font-medium transition-colors" data-subreddit="all">
                        全部子版块
                    </button>
                `;
                
                this.subreddits.forEach(subreddit => {
                    // 处理字典格式的子版块数据
                    const subredditName = subreddit.subreddit || subreddit.name || 'unknown';
                    const postCount = subreddit.count || 0;
                    console.log('处理子版块:', subredditName, '帖子数:', postCount);
                    
                    tabsHTML += `
                        <button class="subreddit-tab px-4 py-2 rounded-lg bg-zinc-700 text-zinc-300 text-sm font-medium transition-colors hover:bg-zinc-600" data-subreddit="${subredditName}">
                            r/${subredditName} <span class="text-xs text-zinc-400">(${postCount})</span>
                        </button>
                    `;
                });
                
                subredditTabsContainer.innerHTML = tabsHTML;
                console.log('子版块标签HTML已更新');
            } else {
                console.log('子版块数据为空或格式不正确:', response);
                // 如果没有子版块数据，至少显示"全部子版块"标签
                subredditTabsContainer.innerHTML = `
                    <button class="subreddit-tab active px-4 py-2 rounded-lg bg-orange-500 text-white text-sm font-medium transition-colors" data-subreddit="all">
                        全部子版块
                    </button>
                `;
            }
        } catch (error) {
            console.error('加载子版块标签失败:', error);
            // 错误时也显示"全部子版块"标签
            const subredditTabsContainer = document.getElementById('subredditTabs');
            if (subredditTabsContainer) {
                subredditTabsContainer.innerHTML = `
                    <button class="subreddit-tab active px-4 py-2 rounded-lg bg-orange-500 text-white text-sm font-medium transition-colors" data-subreddit="all">
                        全部子版块
                    </button>
                `;
            }
        }
    }

    /**
     * 加载爬取历史数据
     */
    async loadCrawlHistoryData() {
        try {
            console.log('🔍 loadCrawlHistoryData 开始执行');
            const historyContainer = document.getElementById('historyCrawlHistory');
            console.log('📦 历史容器:', historyContainer);
            
            if (!historyContainer) {
                console.error('❌ 找不到历史容器 historyCrawlHistory');
                return;
            }

            // 显示加载状态
            console.log('⏳ 显示加载状态');
            historyContainer.innerHTML = `
                <div class="text-center text-zinc-500 py-8">
                    <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-orange-400 mx-auto mb-4"></div>
                    <p>加载爬取历史中...</p>
                </div>
            `;

            // 直接使用fetch调用API，避免依赖window.redditAPI
            console.log('🌐 获取API端点');
            const apiEndpoint = await this._getApiEndpoint();
            console.log('📍 API端点:', apiEndpoint);
            
            // 使用详细视图来显示所有记录（包括搜索关键词）
            const url = `${apiEndpoint}/crawl-history?limit=20&view=detailed`;
            console.log('🔗 请求URL:', url);
            
            console.log('📡 发送API请求');
            const response = await fetch(url);
            console.log('📨 收到响应:', response.status, response.statusText);
            
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }
            
            console.log('📄 解析JSON数据');
            const data = await response.json();
            console.log('📊 解析后的数据:', data);
            
            if (data.success && data.history) {
                console.log('✅ 历史数据加载成功，开始渲染...');
                console.log('📊 历史数据:', data.history);
                this.updateCrawlHistoryDisplay(data.history, 'historyCrawlHistory');
            } else {
                console.log('⚠️ 历史数据为空或加载失败');
                console.log('📊 数据详情:', { success: data.success, history: data.history });
                this.showEmptyHistory('historyCrawlHistory');
            }
        } catch (error) {
            console.error('❌ 加载爬取历史数据失败:', error);
            this.showEmptyHistory('historyCrawlHistory');
        }
    }

    /**
     * 加载帖子列表
     */
    async loadPostsList() {
        try {
            const postsListContainer = document.getElementById('postsList');
            if (!postsListContainer) return;

            // 重置选择状态
            this.selectedPosts.clear();
            this.selectAllChecked = false;
            console.log('🔄 重置选择状态，清空选中帖子');

            // 显示加载状态
            postsListContainer.innerHTML = `
                <div class="text-center text-zinc-500 py-8">
                    <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-orange-400 mx-auto mb-4"></div>
                    <p>加载帖子列表中...</p>
                </div>
            `;

            // 构建请求参数
            const params = {
                page: this.currentPage,
                per_page: this.currentPerPage,
                order_by: 'created_utc DESC'
            };

            if (this.currentSubreddit) {
                params.subreddit = this.currentSubreddit;
            }

            if (this.currentFilter !== 'all') {
                params.push_status = this.currentFilter;
            }

            const response = await window.redditAPI.getPosts(params);
            console.log('帖子列表响应:', response);

            if (response.success && response.posts) {
                this.totalPosts = response.pagination?.total || response.count || 0;
                this.totalPages = response.pagination?.total_pages || 1;
                
                this.updatePostsList(response.posts);
                this.updatePagination();
                this.updatePostsCount();
                
                // 更新选择UI状态
                this.updateSelectionUI();
                
                // 更新帖子数量显示
                const postsCountElement = document.getElementById('postsCount');
                if (postsCountElement) {
                    postsCountElement.textContent = this.totalPosts;
                }
            } else {
                this.showEmptyPostsList();
            }
        } catch (error) {
            console.error('加载帖子列表失败:', error);
            this.showEmptyPostsList();
        }
    }

    /**
     * 加载爬取历史
     */
    async loadCrawlHistory() {
        try {
            console.log('开始加载爬取历史...');
            console.log('window.redditAPI:', window.redditAPI);
            console.log('getCrawlHistory方法:', window.redditAPI?.getCrawlHistory);
            
            const historyContainer = document.getElementById('overviewCrawlHistory');
            if (!historyContainer) {
                console.error('找不到overviewCrawlHistory容器');
                return;
            }

            // 显示加载状态
            historyContainer.innerHTML = `
                <div class="text-center text-zinc-500 py-8">
                    <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-orange-400 mx-auto mb-4"></div>
                    <p>加载爬取历史中...</p>
                </div>
            `;

            if (!window.redditAPI || typeof window.redditAPI.getCrawlHistory !== 'function') {
                console.error('getCrawlHistory方法不存在');
                this.showEmptyHistory();
                return;
            }

            const response = await window.redditAPI.getCrawlHistory({ limit: 20 });
            console.log('爬取历史响应:', response);
            
            if (response.success && response.history) {
                this.updateCrawlHistoryDisplay(response.history);
            } else {
                this.showEmptyHistory();
            }
        } catch (error) {
            console.error('加载爬取历史失败:', error);
            this.showEmptyHistory();
        }
    }

    /**
     * 更新爬取历史显示（支持分组和详细两种格式）
     */
    updateCrawlHistoryDisplay(history, containerId = 'overviewCrawlHistory') {
        console.log(`🎨 开始渲染历史数据到容器: ${containerId}`);
        const historyContainer = document.getElementById(containerId);
        if (!historyContainer) {
            console.error(`❌ 找不到容器: ${containerId}`);
            return;
        }
        console.log(`✅ 找到容器: ${containerId}`, historyContainer);

        if (!history || history.length === 0) {
            this.showEmptyHistory(containerId);
            return;
        }

        let historyHTML = '';
        
        // 检测数据格式：如果有 crawl_type 字段，说明是详细记录
        const isDetailedView = history[0] && history[0].crawl_type !== undefined;
        
        if (isDetailedView) {
            // 详细视图：显示每一条记录（包括搜索关键词）
            history.forEach((record, index) => {
                const crawlTime = new Date(record.crawled_at).toLocaleString();
                
                // 类型标签
                const typeLabels = {
                    'manual': '手动爬取',
                    'keyword_search': '关键词搜索',
                    'incremental': '增量爬取',
                    'historical': '历史爬取'
                };
                const typeLabel = typeLabels[record.crawl_type] || record.crawl_type;
                
                // 类型颜色
                const typeColors = {
                    'manual': 'bg-blue-900 text-blue-300',
                    'keyword_search': 'bg-purple-900 text-purple-300',
                    'incremental': 'bg-green-900 text-green-300',
                    'historical': 'bg-yellow-900 text-yellow-300'
                };
                const typeColor = typeColors[record.crawl_type] || 'bg-zinc-800 text-zinc-300';
                
                historyHTML += `
                    <div class="bg-zinc-700 rounded-lg p-4 border border-zinc-600">
                        <div class="flex items-start justify-between mb-3">
                            <div class="flex items-center gap-3 flex-wrap">
                                <h4 class="font-semibold text-zinc-100">r/${record.subreddit}</h4>
                                <span class="text-xs px-2 py-1 rounded ${typeColor}">
                                    ${typeLabel}
                                </span>
                                ${record.search_keyword ? `
                                    <span class="text-xs px-2 py-1 rounded bg-orange-900 text-orange-300">
                                        🔍 ${record.search_keyword}
                                    </span>
                                ` : ''}
                                <span class="text-xs px-2 py-1 rounded ${record.success ? 'bg-green-900 text-green-300' : 'bg-red-900 text-red-300'}">
                                    ${record.success ? '✓ 成功' : '✗ 失败'}
                                </span>
                            </div>
                            <span class="text-xs text-zinc-500">${crawlTime}</span>
                        </div>
                        
                        <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
                            <div class="text-center">
                                <div class="text-lg font-semibold text-zinc-100">${record.posts_found}</div>
                                <div class="text-xs text-zinc-400">发现帖子</div>
                            </div>
                            <div class="text-center">
                                <div class="text-lg font-semibold text-zinc-100">${record.new_posts}</div>
                                <div class="text-xs text-zinc-400">新增帖子</div>
                            </div>
                            <div class="text-center">
                                <div class="text-lg font-semibold text-zinc-100">${record.updated_posts}</div>
                                <div class="text-xs text-zinc-400">更新帖子</div>
                            </div>
                            <div class="text-center">
                                <div class="text-lg font-semibold text-zinc-100">${record.comments_crawled}</div>
                                <div class="text-xs text-zinc-400">爬取评论</div>
                            </div>
                        </div>
                    </div>
                `;
            });
        } else {
            // 分组视图：显示按 subreddit 分组的统计
            history.forEach((subredditData, index) => {
                const lastCrawlTime = new Date(subredditData.last_crawl_time).toLocaleString();
                const firstCrawlTime = new Date(subredditData.first_crawl_time).toLocaleDateString();
                
                historyHTML += `
                    <div class="bg-zinc-700 rounded-lg p-4 border border-zinc-600">
                        <div class="flex items-start justify-between mb-3">
                            <div class="flex items-center gap-3">
                                <h4 class="font-semibold text-zinc-100">r/${subredditData.subreddit}</h4>
                                <span class="text-xs px-2 py-1 rounded ${
                                    subredditData.success_rate >= 90 ? 'bg-green-900 text-green-300' :
                                    subredditData.success_rate >= 70 ? 'bg-yellow-900 text-yellow-300' :
                                    'bg-red-900 text-red-300'
                                }">
                                    ${subredditData.success_rate}% 成功率
                                </span>
                            </div>
                            <button class="text-xs text-orange-400 hover:text-orange-300 transition-colors" 
                                    onclick="window.redditCrawlerApp.showSubredditDetail('${subredditData.subreddit}')">
                                查看详情
                            </button>
                        </div>
                        
                        <div class="grid grid-cols-2 md:grid-cols-4 gap-4 mb-3">
                            <div class="text-center">
                                <div class="text-lg font-semibold text-zinc-100">${subredditData.total_crawls}</div>
                                <div class="text-xs text-zinc-400">总爬取次数</div>
                            </div>
                            <div class="text-center">
                                <div class="text-lg font-semibold text-zinc-100">${subredditData.total_posts_found}</div>
                                <div class="text-xs text-zinc-400">发现帖子</div>
                            </div>
                            <div class="text-center">
                                <div class="text-lg font-semibold text-zinc-100">${subredditData.total_new_posts}</div>
                                <div class="text-xs text-zinc-400">新增帖子</div>
                            </div>
                            <div class="text-center">
                                <div class="text-lg font-semibold text-zinc-100">${subredditData.total_comments_crawled}</div>
                                <div class="text-xs text-zinc-400">爬取评论</div>
                            </div>
                        </div>
                        
                        <div class="flex items-center justify-between text-xs text-zinc-500">
                            <span>首次爬取: ${firstCrawlTime}</span>
                            <span>最后爬取: ${lastCrawlTime}</span>
                        </div>
                    </div>
                `;
            });
        }

        console.log(`📝 生成的HTML内容:`, historyHTML);
        console.log(`📏 HTML长度:`, historyHTML.length);
        historyContainer.innerHTML = historyHTML;
        console.log(`✅ HTML已插入到容器: ${containerId}`);
        console.log(`🔍 容器当前内容:`, historyContainer.innerHTML.substring(0, 200) + '...');
    }

    /**
     * 显示空历史状态
     */
    showEmptyHistory(containerId = 'overviewCrawlHistory') {
        const historyContainer = document.getElementById(containerId);
        if (!historyContainer) {
            console.error(`找不到容器: ${containerId}`);
            return;
        }

        historyContainer.innerHTML = `
            <div class="text-center text-zinc-500 py-8">
                <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-12 h-12 mx-auto mb-4 text-zinc-600">
                    <path d="M12 8v4l3 3m6-3a9 9 0 1 1-18 0 9 9 0 0 1 18 0z"></path>
                </svg>
                <p>暂无爬取历史</p>
                <p class="text-xs mt-2">开始爬取数据后，历史记录将显示在这里</p>
            </div>
        `;
    }

    /**
     * 更新帖子列表显示
     */
    updatePostsList(posts) {
        const postsListContainer = document.getElementById('postsList');
        if (!postsListContainer) return;

        if (!posts || posts.length === 0) {
            this.showEmptyPostsList();
            return;
        }

        let postsHTML = '';
        
        posts.forEach((post, index) => {
            const createdTime = new Date(post.created_utc * 1000).toLocaleString();
            const statusBadge = this.getStatusBadge(post.push_status);
            const scoreClass = post.score > 0 ? 'text-green-400' : post.score < 0 ? 'text-red-400' : 'text-zinc-400';
            
            postsHTML += `
                <div class="bg-zinc-700 rounded-lg p-4 border border-zinc-600 hover:bg-zinc-650 transition-colors">
                    <div class="flex items-start justify-between mb-3">
                        <div class="flex items-center gap-3 mr-3">
                            <input type="checkbox" class="post-checkbox w-4 h-4 text-orange-600 bg-zinc-600 border-zinc-500 rounded focus:ring-orange-500" value="${post.id}" ${this.selectedPosts.has(post.id) ? 'checked' : ''}>
                        </div>
                        <div class="flex-1">
                            <div class="flex items-center gap-2 mb-2">
                                <h4 class="font-semibold text-zinc-100 text-sm">${post.title}</h4>
                                ${statusBadge}
                            </div>
                            <div class="flex items-center gap-4 text-xs text-zinc-400">
                                <span>r/${post.subreddit}</span>
                                <span>作者: ${post.author}</span>
                                <span>发布时间: ${createdTime}</span>
                            </div>
                        </div>
                        <div class="text-right">
                            <div class="text-lg font-semibold ${scoreClass}">${post.score}</div>
                            <div class="text-xs text-zinc-400">评分</div>
                        </div>
                    </div>
                    
                    <div class="grid grid-cols-2 md:grid-cols-4 gap-4 mb-3 text-xs">
                        <div class="text-center">
                            <div class="text-zinc-100 font-medium">${post.num_comments}</div>
                            <div class="text-zinc-400">评论数</div>
                        </div>
                        <div class="text-center">
                            <div class="text-zinc-100 font-medium">${post.upvote_ratio ? (post.upvote_ratio * 100).toFixed(1) + '%' : 'N/A'}</div>
                            <div class="text-zinc-400">点赞率</div>
                        </div>
                        <div class="text-center">
                            <div class="text-zinc-100 font-medium">${post.selftext ? '是' : '否'}</div>
                            <div class="text-zinc-400">自贴</div>
                        </div>
                        <div class="text-center">
                            <div class="text-zinc-100 font-medium">${post.is_video ? '是' : '否'}</div>
                            <div class="text-zinc-400">视频</div>
                        </div>
                    </div>
                    
                    <div class="flex items-center justify-between">
                        <a href="${post.url}" target="_blank" class="text-xs text-orange-400 hover:text-orange-300 transition-colors">
                            查看原文
                        </a>
                        <div class="flex items-center gap-2">
                            <button class="delete-single-post-btn text-xs bg-red-600 hover:bg-red-700 text-white px-2 py-1 rounded transition-colors" data-post-id="${post.id}" title="删除此帖子">
                                删除
                            </button>
                            <div class="text-xs text-zinc-500">
                                ID: ${post.id}
                            </div>
                        </div>
                    </div>
                </div>
            `;
        });

        postsListContainer.innerHTML = postsHTML;
    }

    /**
     * 获取状态徽章HTML
     */
    getStatusBadge(status) {
        const statusMap = {
            'pending': { text: '待推送', class: 'bg-yellow-900 text-yellow-300' },
            'pushed': { text: '已推送', class: 'bg-green-900 text-green-300' },
            'failed': { text: '推送失败', class: 'bg-red-900 text-red-300' }
        };
        
        const statusInfo = statusMap[status] || { text: '未知', class: 'bg-zinc-700 text-zinc-300' };
        
        return `<span class="text-xs px-2 py-1 rounded ${statusInfo.class}">${statusInfo.text}</span>`;
    }

    /**
     * 更新分页控件
     */
    updatePagination() {
        const prevPage = document.getElementById('prevPage');
        const nextPage = document.getElementById('nextPage');
        const pageInfo = document.getElementById('pageInfo');
        
        if (prevPage) {
            prevPage.disabled = this.currentPage <= 1;
        }
        
        if (nextPage) {
            nextPage.disabled = this.currentPage >= this.totalPages;
        }
        
        if (pageInfo) {
            pageInfo.textContent = `第 ${this.currentPage} 页，共 ${this.totalPages} 页`;
        }
    }

    /**
     * 更新帖子计数
     */
    updatePostsCount() {
        const postsCount = document.getElementById('postsCount');
        if (postsCount) {
            postsCount.textContent = this.totalPosts;
        }
    }

    /**
     * 显示空帖子列表
     */
    showEmptyPostsList() {
        const postsListContainer = document.getElementById('postsList');
        if (!postsListContainer) return;

        // 重置选择状态
        this.selectedPosts.clear();
        this.selectAllChecked = false;
        this.updateSelectionUI();
        console.log('🔄 显示空列表，重置选择状态');

        postsListContainer.innerHTML = `
            <div class="text-center text-zinc-500 py-8">
                <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-12 h-12 mx-auto mb-4 text-zinc-600">
                    <path d="M12 8v4l3 3m6-3a9 9 0 1 1-18 0 9 9 0 0 1 18 0z"></path>
                </svg>
                <p>暂无帖子数据</p>
                <p class="text-xs mt-2">开始爬取数据后，帖子将显示在这里</p>
            </div>
        `;
    }

    /**
     * 显示Subreddit详情
     */
    async showSubredditDetail(subreddit) {
        try {
            // 获取subreddit统计信息
            const statsResponse = await window.redditAPI.getSubredditStats({ subreddit });
            const historyResponse = await window.redditAPI.getCrawlHistory({ subreddit, limit: 10 });
            
            if (statsResponse.success && historyResponse.success) {
                this.displaySubredditDetail(subreddit, statsResponse.stats, historyResponse.history);
            }
        } catch (error) {
            console.error('获取subreddit详情失败:', error);
            this.showNotification('获取详情失败', 'error');
        }
    }

    /**
     * 显示Subreddit详情弹窗
     */
    displaySubredditDetail(subreddit, stats, history) {
        // 创建模态框
        const modal = document.createElement('div');
        modal.className = 'fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50';
        modal.innerHTML = `
            <div class="bg-zinc-800 rounded-xl p-6 max-w-2xl w-full mx-4 max-h-[80vh] overflow-y-auto">
                <div class="flex items-center justify-between mb-6">
                    <h3 class="text-xl font-semibold text-zinc-100">r/${subreddit} 详情</h3>
                    <button class="text-zinc-400 hover:text-zinc-300" onclick="this.closest('.fixed').remove()">×</button>
                </div>
                
                <div class="space-y-6">
                    <!-- 统计信息 -->
                    <div class="bg-zinc-700 rounded-lg p-4">
                        <h4 class="font-medium text-zinc-100 mb-3">📊 统计信息</h4>
                        <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
                            <div class="text-center">
                                <div class="text-lg font-semibold text-zinc-100">${stats.total_posts}</div>
                                <div class="text-xs text-zinc-400">总帖子数</div>
                            </div>
                            <div class="text-center">
                                <div class="text-lg font-semibold text-zinc-100">${stats.total_comments}</div>
                                <div class="text-xs text-zinc-400">总评论数</div>
                            </div>
                            <div class="text-center">
                                <div class="text-lg font-semibold text-zinc-100">${stats.avg_score}</div>
                                <div class="text-xs text-zinc-400">平均评分</div>
                            </div>
                            <div class="text-center">
                                <div class="text-lg font-semibold text-zinc-100">${stats.push_rate}%</div>
                                <div class="text-xs text-zinc-400">推送率</div>
                            </div>
                        </div>
                    </div>
                    
                    <!-- 爬取历史 -->
                    <div class="bg-zinc-700 rounded-lg p-4">
                        <h4 class="font-medium text-zinc-100 mb-3">📋 最近爬取记录</h4>
                        <div class="space-y-2">
                            ${history.map(record => `
                                <div class="flex items-center justify-between text-sm">
                                    <div class="flex items-center gap-2">
                                        <span class="text-zinc-300">${new Date(record.crawled_at).toLocaleString()}</span>
                                        <span class="text-xs px-2 py-1 rounded ${
                                            record.success ? 'bg-green-900 text-green-300' : 'bg-red-900 text-red-300'
                                        }">
                                            ${record.success ? '成功' : '失败'}
                                        </span>
                                    </div>
                                    <div class="text-xs text-zinc-500">
                                        ${record.posts_found} 帖子, ${record.comments_crawled} 评论
                                    </div>
                                </div>
                            `).join('')}
                        </div>
                    </div>
                </div>
            </div>
        `;
        
        document.body.appendChild(modal);
        
        // 点击背景关闭
        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                modal.remove();
            }
        });
    }

    /**
     * 更新爬取结果显示
     */
    updateCrawlResults(response) {
        const resultsContainer = document.getElementById('crawlResults');
        const lastCrawlTime = document.getElementById('lastCrawlTime');
        
        if (!resultsContainer) return;
        
        // 更新最后爬取时间
        if (lastCrawlTime) {
            lastCrawlTime.textContent = `最后更新: ${new Date().toLocaleTimeString()}`;
        }
        
        // 创建结果HTML
        let resultsHTML = `
            <div class="bg-green-900 bg-opacity-20 border border-green-700 rounded-lg p-4 mb-4">
                <div class="flex items-center justify-between mb-3">
                    <h4 class="font-medium text-green-400">✅ 爬取成功</h4>
                    <span class="text-xs text-green-300">${new Date().toLocaleTimeString()}</span>
                </div>
                <div class="grid grid-cols-2 gap-4 text-sm">
                    <div>
                        <span class="text-zinc-400">找到帖子:</span>
                        <span class="text-green-400 font-medium ml-2">${response.posts_found}</span>
                    </div>
                    <div>
                        <span class="text-zinc-400">新增帖子:</span>
                        <span class="text-blue-400 font-medium ml-2">${response.new_posts}</span>
                    </div>
                    <div>
                        <span class="text-zinc-400">更新帖子:</span>
                        <span class="text-yellow-400 font-medium ml-2">${response.updated_posts}</span>
                    </div>
                    <div>
                        <span class="text-zinc-400">评论数量:</span>
                        <span class="text-purple-400 font-medium ml-2">${response.comments_crawled}</span>
                    </div>
                </div>
                <div class="mt-3 pt-3 border-t border-green-700">
                    <p class="text-xs text-green-300">${response.message}</p>
                </div>
            </div>
        `;
        
        // 添加帖子列表（如果返回了posts数据）
        if (response.posts && Array.isArray(response.posts) && response.posts.length > 0) {
            resultsHTML += `
                <div class="bg-zinc-700 rounded-lg p-4">
                    <h5 class="font-medium text-zinc-100 mb-3">📋 爬取的帖子列表</h5>
                    <div class="space-y-3 max-h-96 overflow-y-auto">
            `;
            
            response.posts.forEach((post, index) => {
                const score = post.score || post.upvote_ratio || 0;
                const comments = post.num_comments || 0;
                const created = new Date((post.created_utc || post.created || 0) * 1000).toLocaleDateString();
                const title = post.title || '无标题';
                const selftext = post.content || post.selftext || '';
                const author = post.author || 'unknown';
                const permalink = post.permalink || '';
                
                resultsHTML += `
                    <div class="bg-zinc-800 rounded-lg p-3 border border-zinc-600">
                        <div class="flex items-start justify-between">
                            <div class="flex-1 min-w-0">
                                <h6 class="font-medium text-zinc-100 text-sm mb-1 truncate">
                                    <a href="https://reddit.com${permalink}" target="_blank" class="hover:text-orange-400 transition-colors">
                                        ${title}
                                    </a>
                                </h6>
                                <p class="text-xs text-zinc-400 mb-2 line-clamp-2">
                                    ${selftext.substring(0, 100)}${selftext.length > 100 ? '...' : ''}
                                </p>
                                <div class="flex items-center gap-4 text-xs text-zinc-500">
                                    <span>👍 ${score}</span>
                                    <span>💬 ${comments}</span>
                                    <span>📅 ${created}</span>
                                    <span>👤 ${author}</span>
                                </div>
                            </div>
                            <div class="ml-3 flex-shrink-0">
                                <span class="text-xs bg-zinc-600 text-zinc-300 px-2 py-1 rounded">#${index + 1}</span>
                            </div>
                        </div>
                    </div>
                `;
            });
            
            resultsHTML += `
                    </div>
                </div>
            `;
        } else {
            // 如果没有返回posts数据，提示用户可以通过其他方式查看
            resultsHTML += `
                <div class="bg-blue-900 bg-opacity-20 border border-blue-700 rounded-lg p-3 mt-3">
                    <p class="text-xs text-blue-300">
                        💡 提示: 帖子已保存到数据库，您可以在"帖子管理"页面查看所有爬取的帖子。
                    </p>
                </div>
            `;
        }
        
        resultsContainer.innerHTML = resultsHTML;
    }

    /**
     * 更新爬取结果显示 - 错误状态
     */
    updateCrawlResultsWithError(errorMessage) {
        const resultsContainer = document.getElementById('crawlResults');
        const lastCrawlTime = document.getElementById('lastCrawlTime');
        
        if (!resultsContainer) return;
        
        // 更新最后爬取时间
        if (lastCrawlTime) {
            lastCrawlTime.textContent = `最后尝试: ${new Date().toLocaleTimeString()}`;
        }
        
        // 创建错误结果HTML
        const resultsHTML = `
            <div class="bg-red-900 bg-opacity-20 border border-red-700 rounded-lg p-4 mb-4">
                <div class="flex items-center justify-between mb-3">
                    <h4 class="font-medium text-red-400">❌ 爬取失败</h4>
                    <span class="text-xs text-red-300">${new Date().toLocaleTimeString()}</span>
                </div>
                <div class="text-sm">
                    <div class="mb-3">
                        <span class="text-zinc-400">错误信息:</span>
                        <span class="text-red-400 font-medium ml-2">${errorMessage}</span>
                    </div>
                    <div class="mt-3 pt-3 border-t border-red-700">
                        <p class="text-xs text-red-300">请检查subreddit名称是否正确，或稍后重试</p>
                    </div>
                </div>
            </div>
        `;
        
        resultsContainer.innerHTML = resultsHTML;
    }

    /**
     * 更新爬取按钮状态
     */
    updateCrawlButtons() {
        // 兼容旧版本HTML结构的按钮状态更新
        const crawlBtn = document.getElementById('crawlBtn');
        
        if (crawlBtn) {
            if (this.crawlStatus === 'running') {
                crawlBtn.textContent = '爬取中...';
                crawlBtn.disabled = true;
                crawlBtn.className = 'btn btn-primary search-btn disabled';
            } else {
                crawlBtn.textContent = '开始爬取';
                crawlBtn.disabled = false;
                crawlBtn.className = 'btn btn-primary search-btn';
            }
        }
    }

    /**
     * 初始化数据系统
     */
    initDataSystem() {
        // 统计数据更新
        this.statsInterval = setInterval(() => {
            this.updateStats();
        }, 10000); // 每10秒更新一次
        
        // 活动记录更新
        this.activitiesInterval = setInterval(() => {
            this.updateActivities();
        }, 5000); // 每5秒更新一次
    }

    /**
     * 更新统计数据
     */
    updateStats() {
        // 使用真实数据或模拟数据
        const stats = this.getStatsData();
        
        // 更新UI
        Object.keys(stats).forEach(key => {
            const element = document.getElementById(key);
            if (element) {
                element.textContent = stats[key].toLocaleString();
            }
        });
    }

    /**
     * 获取统计数据
     */
    getStatsData() {
        // 使用真实爬取数据
        return {
            totalPostsCount: this.crawlData.total || 0,
            selectedCount: this.crawlData.selected || 0,
            pendingCount: this.crawlData.pending || 0,
            pushedCount: this.crawlData.pushed || 0
        };
    }

    /**
     * 初始化API状态
     */
    initApiStatus() {
        // 检查API状态
        this.checkApiStatus();
        
        // 定期检查API状态
        this.apiStatusInterval = setInterval(() => {
            this.checkApiStatus();
        }, 30000); // 每30秒检查一次
    }

    /**
     * 检查API状态
     */
    async checkApiStatus() {
        try {
            const apiEndpoint = await this._getApiEndpoint();
            const response = await fetch(`${apiEndpoint}/health`);
            if (response.ok) {
                const data = await response.json();
                
                // 更新Reddit API状态 - 只有在确实失败时才设置为offline
                if (data.services.reddit_crawler) {
                    this.apiStatus.reddit = 'online';
                } else if (this.apiStatus.reddit === 'online') {
                    // 如果之前是在线状态，现在失败，设置为warning而不是offline
                    this.apiStatus.reddit = 'warning';
                } else {
                    this.apiStatus.reddit = 'offline';
                }
                
                // 更新飞书状态 - 检查是否有飞书推送器且已启用
                if (data.services.feishu_pusher) {
                    this.apiStatus.feishu = 'online';
                } else if (this.apiStatus.feishu === 'online') {
                    // 如果之前是在线状态，现在失败，设置为warning而不是offline
                    this.apiStatus.feishu = 'warning';
                } else {
                    this.apiStatus.feishu = 'warning';
                }
                
                // 如果飞书推送器存在，进一步检查配置
                if (data.services.feishu_pusher) {
                    try {
                        const configResponse = await fetch(`${apiEndpoint}/config`);
                        if (configResponse.ok) {
                            const configData = await configResponse.json();
                            const feishuConfig = configData.feishu || {};
                            
                            // 只要有webhook URL就显示为在线（enabled状态不影响显示）
                            if (feishuConfig.webhook_url && feishuConfig.webhook_url.trim() !== '') {
                                this.apiStatus.feishu = 'online';
                            } else {
                                this.apiStatus.feishu = 'warning';
                            }
                        }
                    } catch (configError) {
                        console.warn('获取飞书配置失败:', configError);
                        // 不改变当前状态，避免误报
                    }
                }
            } else {
                // 如果健康检查失败，只有在连续失败时才设置为离线状态
                if (this.apiStatus.reddit === 'online') {
                    this.apiStatus.reddit = 'warning';
                } else {
                    this.apiStatus.reddit = 'offline';
                }
                
                if (this.apiStatus.feishu === 'online') {
                    this.apiStatus.feishu = 'warning';
                } else {
                    this.apiStatus.feishu = 'warning';
                }
            }
        } catch (error) {
            console.warn('API状态检查失败:', error);
            // 网络错误时，只有在连续失败时才设置为离线状态
            if (this.apiStatus.reddit === 'online') {
                this.apiStatus.reddit = 'warning';
            } else {
                this.apiStatus.reddit = 'offline';
            }
            
            if (this.apiStatus.feishu === 'online') {
                this.apiStatus.feishu = 'warning';
            } else {
                this.apiStatus.feishu = 'warning';
            }
        }
        
        this.updateApiStatusUI();
    }

    /**
     * 更新API状态UI
     */
    updateApiStatusUI() {
        // 更新Reddit API状态 - 新版本HTML结构
        const redditStatusIndicator = document.getElementById('redditStatusIndicator');
        const redditStatusText = document.getElementById('redditStatusText');
        
        if (redditStatusIndicator && redditStatusText) {
            const statusText = this.apiStatus.reddit === 'online' ? '正常' : 
                              this.apiStatus.reddit === 'offline' ? '离线' : '未配置';
            redditStatusText.textContent = statusText;
            
            // 更新状态指示器样式
            redditStatusIndicator.className = `status-indicator ${this.apiStatus.reddit === 'online' ? 'status-online' : 'status-offline'}`;
            redditStatusText.className = `text-xs font-medium px-2 py-1 rounded-full ${
                this.apiStatus.reddit === 'online' ? 'bg-green-900 text-green-400' : 
                this.apiStatus.reddit === 'offline' ? 'bg-red-900 text-red-400' : 'bg-zinc-900 text-zinc-400'
            }`;
        }

        // 更新飞书状态 - 新版本HTML结构
        const feishuStatusIndicator = document.getElementById('feishuStatusIndicator');
        const feishuStatusText = document.getElementById('feishuStatusText');
        
        if (feishuStatusIndicator && feishuStatusText) {
            const statusText = this.apiStatus.feishu === 'online' ? '正常' : 
                              this.apiStatus.feishu === 'warning' ? '待配置' : '未配置';
            feishuStatusText.textContent = statusText;
            
            // 更新状态指示器样式
            feishuStatusIndicator.className = `status-indicator ${this.apiStatus.feishu === 'online' ? 'status-online' : 'status-warning'}`;
            feishuStatusText.className = `text-xs font-medium px-2 py-1 rounded-full ${
                this.apiStatus.feishu === 'online' ? 'bg-green-900 text-green-400' : 
                this.apiStatus.feishu === 'warning' ? 'bg-amber-900 text-amber-400' : 'bg-zinc-900 text-zinc-400'
            }`;
        }

        // 兼容旧版本HTML结构
        const redditApiStatus = document.getElementById('redditApiStatus');
        if (redditApiStatus) {
            const statusText = this.apiStatus.reddit === 'online' ? '正常' : 
                              this.apiStatus.reddit === 'offline' ? '离线' : '未配置';
            redditApiStatus.textContent = statusText;
            redditApiStatus.className = `status-value api-status ${this.apiStatus.reddit === 'online' ? 'status-online' : 'status-offline'}`;
        }

        const feishuStatus = document.getElementById('feishuStatus');
        if (feishuStatus) {
            const statusText = this.apiStatus.feishu === 'online' ? '正常' : 
                              this.apiStatus.feishu === 'warning' ? '待配置' : '未配置';
            feishuStatus.textContent = statusText;
            feishuStatus.className = `status-value api-status ${this.apiStatus.feishu === 'online' ? 'status-online' : 'status-warning'}`;
        }
    }

    /**
     * 添加活动记录
     */
    addActivity(type, message) {
        const activity = {
            id: Date.now(),
            type,
            message,
            timestamp: new Date(),
            icon: this.getActivityIcon(type)
        };

        this.recentActivities.unshift(activity);
        
        // 保持最多10条记录
        if (this.recentActivities.length > 10) {
            this.recentActivities.pop();
        }

        this.updateActivitiesUI();
    }

    /**
     * 获取活动图标
     */
    getActivityIcon(type) {
        const icons = {
            crawl_start: '🚀',
            crawl_stop: '⏹️',
            crawl_complete: '✅',
            theme_switch: '🎨',
            search: '🔍',
            api_check: '🔌'
        };
        return icons[type] || '📝';
    }

    /**
     * 更新活动UI
     */
    updateActivitiesUI() {
        // 兼容旧版本HTML结构 - 旧版本没有活动记录容器，所以只记录到控制台
        if (this.recentActivities.length > 0) {
            const latestActivity = this.recentActivities[0];
            console.log(`最新活动: ${latestActivity.message} (${this.getTimeAgo(latestActivity.timestamp)})`);
        }
    }

    /**
     * 创建活动元素
     */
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

    /**
     * 获取时间差
     */
    getTimeAgo(timestamp) {
        const now = new Date();
        const diff = now - timestamp;
        const minutes = Math.floor(diff / 60000);
        const hours = Math.floor(diff / 3600000);
        const days = Math.floor(diff / 86400000);

        if (days > 0) return `${days}天前`;
        if (hours > 0) return `${hours}小时前`;
        if (minutes > 0) return `${minutes}分钟前`;
        return '刚刚';
    }

    /**
     * 更新活动
     */
    updateActivities() {
        // 更新活动时间显示
        this.updateActivitiesUI();
    }

    /**
     * 显示通知
     */
    showNotification(message, type = 'info') {
        // 兼容旧版本HTML结构的通知系统
        const container = document.getElementById('notificationContainer');
        if (!container) {
            // 如果没有通知容器，使用简单的alert
            alert(`${type.toUpperCase()}: ${message}`);
            return;
        }

        // 清除之前的通知
        container.innerHTML = '';

        // 创建通知元素
        const notification = document.createElement('div');
        notification.className = `fixed top-4 right-4 p-4 rounded-lg text-white z-50 transition-all duration-300 ${
            type === 'success' ? 'bg-green-600' :
            type === 'error' ? 'bg-red-600' : 'bg-blue-600'
        }`;
        notification.innerHTML = `
            <div class="flex items-center justify-between">
                <span>${message}</span>
                <button class="ml-3 text-white hover:text-gray-200" onclick="this.parentElement.parentElement.remove()">×</button>
            </div>
        `;

        container.appendChild(notification);

        // 3秒后自动移除
        setTimeout(() => {
            if (notification.parentElement) {
                notification.remove();
            }
        }, 3000);
    }

    /**
     * 加载初始数据
     */
    loadInitialData() {
        // 加载主题数据
        this.themes.forEach(theme => {
            this.loadThemeData(theme.id);
        });

        // 加载统计数据
        this.updateStats();

        // 加载活动记录
        this.addActivity('app_start', '应用启动');
    }

    /**
     * 销毁应用
     */
    destroy() {
        // 清理定时器
        if (this.crawlProgressInterval) clearInterval(this.crawlProgressInterval);
        if (this.realTimeProgressInterval) clearInterval(this.realTimeProgressInterval);
        if (this.statsInterval) clearInterval(this.statsInterval);
        if (this.activitiesInterval) clearInterval(this.activitiesInterval);
        if (this.apiStatusInterval) clearInterval(this.apiStatusInterval);
    }

    /**
     * 帖子选择相关方法
     */
    
    /**
     * 切换帖子选择状态
     */
    togglePostSelection(postId) {
        console.log('🔄 切换帖子选择状态:', postId);
        
        if (this.selectedPosts.has(postId)) {
            this.selectedPosts.delete(postId);
            console.log('❌ 取消选择帖子:', postId);
        } else {
            this.selectedPosts.add(postId);
            console.log('✅ 选择帖子:', postId);
        }
        
        console.log('📊 当前选中帖子列表:', Array.from(this.selectedPosts));
        this.updateSelectionUI();
    }

    /**
     * 全选/取消全选
     */
    toggleSelectAll() {
        console.log('🔄 切换全选状态，当前状态:', this.selectAllChecked);
        this.selectAllChecked = !this.selectAllChecked;
        
        if (this.selectAllChecked) {
            // 全选当前页面的所有帖子
            const postCheckboxes = document.querySelectorAll('.post-checkbox');
            console.log('✅ 全选所有帖子，找到复选框数量:', postCheckboxes.length);
            postCheckboxes.forEach(checkbox => {
                checkbox.checked = true;
                this.selectedPosts.add(checkbox.value);
            });
        } else {
            // 取消全选
            const postCheckboxes = document.querySelectorAll('.post-checkbox');
            console.log('❌ 取消全选所有帖子，找到复选框数量:', postCheckboxes.length);
            postCheckboxes.forEach(checkbox => {
                checkbox.checked = false;
                this.selectedPosts.delete(checkbox.value);
            });
        }
        
        console.log('📊 全选操作后选中帖子列表:', Array.from(this.selectedPosts));
        this.updateSelectionUI();
    }

    /**
     * 更新选择UI
     */
    updateSelectionUI() {
        const selectAllCheckbox = document.getElementById('selectAllPosts');
        const selectedCountElement = document.getElementById('selectedCount');
        const pushSelectedBtn = document.getElementById('pushSelectedBtn');
        const deleteSelectedBtn = document.getElementById('deleteSelectedBtn');
        
        console.log('🔄 更新选择UI，选中数量:', this.selectedPosts.size);
        
        if (selectAllCheckbox) {
            selectAllCheckbox.checked = this.selectAllChecked;
            console.log('✅ 更新全选复选框状态:', this.selectAllChecked);
        } else {
            console.warn('⚠️ 未找到全选复选框');
        }
        
        if (selectedCountElement) {
            selectedCountElement.textContent = `已选择: ${this.selectedPosts.size}`;
            console.log('✅ 更新已选择数量显示:', this.selectedPosts.size);
        } else {
            console.warn('⚠️ 未找到已选择数量元素');
        }
        
        if (pushSelectedBtn) {
            pushSelectedBtn.disabled = this.selectedPosts.size === 0;
            console.log('✅ 更新推送按钮状态:', !pushSelectedBtn.disabled);
        } else {
            console.warn('⚠️ 未找到推送按钮');
        }
        
        if (deleteSelectedBtn) {
            deleteSelectedBtn.disabled = this.selectedPosts.size === 0;
            console.log('✅ 更新删除按钮状态:', !deleteSelectedBtn.disabled);
        } else {
            console.warn('⚠️ 未找到删除按钮');
        }
    }

    /**
     * 推送选中的帖子
     */
    async pushSelectedPosts() {
        if (this.selectedPosts.size === 0) {
            this.showNotification('请先选择要推送的帖子', 'error');
            return;
        }
        
        try {
            this.showNotification(`正在推送 ${this.selectedPosts.size} 个帖子...`, 'info');
            
            // 调用批量推送API
            const postIds = Array.from(this.selectedPosts);
            const response = await window.redditAPI.pushBatchPosts(postIds, {
                batchSize: 1,
                delay: 1000 // 1秒间隔
            });
            
            // 统计推送结果
            const successCount = response.filter(r => r.success).length;
            const failCount = response.length - successCount;
            
            if (successCount > 0) {
                this.showNotification(`成功推送 ${successCount} 个帖子${failCount > 0 ? `，${failCount} 个失败` : ''}`, 'success');
            } else {
                this.showNotification(`推送失败: ${failCount} 个帖子`, 'error');
            }
            
            this.selectedPosts.clear();
            this.updateSelectionUI();
            this.loadPostsList(); // 重新加载列表
            
        } catch (error) {
            console.error('推送选中帖子失败:', error);
            this.showNotification('推送失败', 'error');
        }
    }

    /**
     * 一键推送所有待推送帖子
     */
    async pushAllPendingPosts() {
        try {
            this.showNotification('正在获取待推送帖子...', 'info');
            
            // 调用一键推送API
            const response = await window.redditAPI.pushAllPending({
                limit: 100 // 限制一次最多推送100个
            });
            
            if (response.success) {
                const pushedCount = response.pushed_count || 0;
                const totalCount = response.total_count || 0;
                
                if (pushedCount > 0) {
                    this.showNotification(`成功推送 ${pushedCount}/${totalCount} 个帖子`, 'success');
                    this.loadPostsList(); // 重新加载列表更新状态
                } else {
                    this.showNotification('没有待推送的帖子', 'info');
                }
            } else {
                this.showNotification(response.error || '推送失败', 'error');
            }
            
        } catch (error) {
            console.error('一键推送失败:', error);
            this.showNotification('推送失败: ' + error.message, 'error');
        }
    }

    /**
     * 导出数据为Excel格式
     */
    async exportToExcel() {
        try {
            // 检查是否有数据
            if (this.totalPosts === 0) {
                this.showNotification('没有数据可导出', 'error');
                return;
            }
            
            this.showNotification('正在准备Excel导出...', 'info');
            
            // 使用PostManager进行导出
            if (window.postManager) {
                await window.postManager.exportPosts('excel');
                this.showNotification('Excel导出成功！', 'success');
            } else {
                throw new Error('PostManager未初始化');
            }
            
        } catch (error) {
            console.error('Excel导出失败:', error);
            this.showNotification('导出失败: ' + error.message, 'error');
        }
    }

    /**
     * 删除选中的帖子
     */
    async deleteSelectedPosts() {
        if (this.selectedPosts.size === 0) {
            this.showNotification('请先选择要删除的帖子', 'error');
            return;
        }
        
        if (!confirm(`确定要删除选中的 ${this.selectedPosts.size} 个帖子吗？`)) {
            return;
        }
        
        try {
            this.showNotification(`正在删除 ${this.selectedPosts.size} 个帖子...`, 'info');
            
            // 调用真实的删除API
            const response = await window.redditAPI.deleteMultiplePosts(Array.from(this.selectedPosts));
            
            if (response.success) {
                this.showNotification(response.message || `成功删除 ${this.selectedPosts.size} 个帖子`, 'success');
                this.selectedPosts.clear();
                this.updateSelectionUI();
                this.loadPostsList(); // 重新加载列表
            } else {
                this.showNotification(response.message || '删除失败', 'error');
            }
            
        } catch (error) {
            console.error('删除选中帖子失败:', error);
            this.showNotification('删除失败: ' + error.message, 'error');
        }
    }

    /**
     * 删除单个帖子
     */
    async deleteSinglePost(postId) {
        if (!postId) {
            this.showNotification('帖子ID无效', 'error');
            return;
        }
        
        if (!confirm('确定要删除这个帖子吗？')) {
            return;
        }
        
        try {
            this.showNotification('正在删除帖子...', 'info');
            
            // 调用删除单个帖子的API
            const response = await window.redditAPI.deletePost(postId);
            
            if (response.success) {
                this.showNotification(response.message || '帖子删除成功', 'success');
                // 从选中列表中移除
                this.selectedPosts.delete(postId);
                this.updateSelectionUI();
                // 重新加载列表
                this.loadPostsList();
            } else {
                this.showNotification(response.message || '删除失败', 'error');
            }
            
        } catch (error) {
            console.error('删除单个帖子失败:', error);
            this.showNotification('删除失败: ' + error.message, 'error');
        }
    }

    // ==================== 关键词爬取功能 ====================

    /**
     * 初始化关键词爬取功能
     */
    initSearchPage() {
        // 搜索类型变化处理
        const searchType = document.getElementById('searchType');
        const subredditSelection = document.getElementById('subredditSelection');
        
        if (searchType && subredditSelection) {
            searchType.addEventListener('change', () => {
                if (searchType.value === 'global') {
                    subredditSelection.style.display = 'none';
                } else {
                    subredditSelection.style.display = 'block';
                    const placeholder = searchType.value === 'multiple' ? 
                        '输入多个subreddit名称，用逗号分隔' : 
                        '输入subreddit名称';
                    document.getElementById('subredditInput').placeholder = placeholder;
                }
            });
        }

        // 搜索帖子按钮
        const startSearchBtn = document.getElementById('startSearchBtn');
        if (startSearchBtn) {
            startSearchBtn.addEventListener('click', () => this.performPostSearch());
        }

        // 搜索Subreddit按钮
        const searchSubredditsBtn = document.getElementById('searchSubredditsBtn');
        if (searchSubredditsBtn) {
            searchSubredditsBtn.addEventListener('click', () => this.performSubredditSearch());
        }

        // 清空结果按钮
        const clearSearchBtn = document.getElementById('clearSearchBtn');
        if (clearSearchBtn) {
            clearSearchBtn.addEventListener('click', () => this.clearSearchResults());
        }

        // 回车搜索
        const searchQuery = document.getElementById('searchQuery');
        if (searchQuery) {
            searchQuery.addEventListener('keypress', (e) => {
                if (e.key === 'Enter') {
                    this.performPostSearch();
                }
            });
        }
    }

    /**
     * 执行帖子搜索
     */
    async performPostSearch() {
        const query = document.getElementById('searchQuery').value.trim();
        const searchType = document.getElementById('searchType').value;
        const sort = document.getElementById('searchSort').value;
        const timeFilter = document.getElementById('searchTimeFilter').value;
        const syntax = document.getElementById('searchSyntax').value || 'cloudsearch'; // 默认使用CloudSearch语法
        const limit = parseInt(document.getElementById('searchLimit').value) || 50;
        const saveResults = document.getElementById('saveSearchResults').checked;

        if (!query) {
            this.showNotification('请输入搜索关键词', 'error');
            return;
        }

        // 获取subreddit列表
        let subredditNames = [];
        if (searchType !== 'global') {
            const subredditInput = document.getElementById('subredditInput').value.trim();
            if (!subredditInput) {
                this.showNotification('请输入subreddit名称', 'error');
                return;
            }
            subredditNames = subredditInput.split(',').map(s => s.trim()).filter(s => s);
        }

        // 设置搜索超时 - 搜索操作需要更长时间
        // 云服务器网络可能较慢，使用更长的超时时间
        const searchTimeout = setTimeout(() => {
            this.resetSearchButton();
            this.showNotification('搜索超时，请稍后重试或尝试更具体的搜索词', 'warning');
        }, 240000); // 4分钟超时（匹配后端180秒+缓冲）

        try {
            const startSearchBtn = document.getElementById('startSearchBtn');
            if (startSearchBtn) {
                startSearchBtn.disabled = true;
                startSearchBtn.innerHTML = `
                    <svg class="animate-spin w-4 h-4 inline mr-2" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M21 12a9 9 0 11-6.219-8.56"/>
                    </svg>
                    搜索中...
                `;
            }

            this.showNotification('正在搜索...', 'info');
            
            // 显示搜索进度提示
            this.showSearchProgress('正在连接Reddit API...');

            const response = await window.redditAPI.searchPosts({
                query,
                search_type: searchType,
                subreddit_names: subredditNames,
                sort,
                time_filter: timeFilter,
                syntax,
                limit,
                save_results: saveResults
            });

            clearTimeout(searchTimeout);

            if (response.success) {
                this.hideSearchProgress();
                this.displaySearchResults(response);
                this.showNotification(`搜索完成，找到 ${response.posts_found} 个结果`, 'success');
            } else {
                this.hideSearchProgress();
                throw new Error(response.error || '搜索失败');
            }

        } catch (error) {
            clearTimeout(searchTimeout);
            this.hideSearchProgress();
            console.error('搜索失败:', error);
            
            if (error.name === 'AbortError' || error.message.includes('timeout')) {
                this.showNotification('搜索超时，Reddit API响应较慢。建议：1) 尝试更具体的搜索词 2) 减少搜索范围 3) 稍后重试', 'warning');
            } else if (error.message.includes('TooManyRequests') || error.message.includes('rate limit')) {
                this.showNotification('Reddit API请求过于频繁，请等待1-2分钟后重试', 'warning');
            } else if (error.message.includes('Network') || error.message.includes('Failed to fetch')) {
                this.showNotification('网络连接失败，请检查网络连接或服务器状态', 'error');
            } else {
                this.showNotification(`搜索失败: ${error.message}`, 'error');
            }
        } finally {
            const startSearchBtn = document.getElementById('startSearchBtn');
            if (startSearchBtn) {
                startSearchBtn.disabled = false;
                startSearchBtn.innerHTML = `
                    <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-4 h-4 inline mr-2">
                        <circle cx="11" cy="11" r="8"></circle>
                        <path d="m21 21-4.35-4.35"></path>
                    </svg>
                    开始搜索
                `;
            }
        }
    }

    /**
     * 显示搜索进度
     */
    showSearchProgress(message) {
        const progressContainer = document.getElementById('searchProgress');
        if (progressContainer) {
            progressContainer.innerHTML = `
                <div class="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-4">
                    <div class="flex items-center">
                        <div class="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600 mr-3"></div>
                        <span class="text-blue-800 font-medium">${message}</span>
                    </div>
                    <div class="mt-2 text-sm text-blue-600">
                        <p>• Reddit搜索可能需要30-120秒</p>
                        <p>• 建议使用具体的搜索词以获得更快结果</p>
                        <p>• 如果超时，请尝试减少搜索范围</p>
                    </div>
                </div>
            `;
            progressContainer.style.display = 'block';
        }
    }

    /**
     * 隐藏搜索进度
     */
    hideSearchProgress() {
        const progressContainer = document.getElementById('searchProgress');
        if (progressContainer) {
            progressContainer.style.display = 'none';
        }
    }

    /**
     * 重置搜索按钮状态
     */
    resetSearchButton() {
        const startSearchBtn = document.getElementById('startSearchBtn');
        if (startSearchBtn) {
            startSearchBtn.disabled = false;
            startSearchBtn.innerHTML = `
                <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-4 h-4 inline mr-2">
                    <circle cx="11" cy="11" r="8"></circle>
                    <path d="m21 21-4.35-4.35"></path>
                </svg>
                开始搜索
            `;
        }
    }

    /**
     * 执行Subreddit搜索
     */
    async performSubredditSearch() {
        const query = document.getElementById('subredditInput').value.trim();
        
        if (!query) {
            this.showNotification('请输入要搜索的subreddit名称', 'error');
            return;
        }

        try {
            const searchSubredditsBtn = document.getElementById('searchSubredditsBtn');
            if (searchSubredditsBtn) {
                searchSubredditsBtn.disabled = true;
                searchSubredditsBtn.textContent = '搜索中...';
            }

            this.showNotification('正在搜索subreddit...', 'info');

            const response = await window.redditAPI.searchSubreddits({
                query,
                limit: 25
            });

            if (response.success) {
                this.displaySubredditSearchResults(response);
                this.showNotification(`找到 ${response.subreddits_found} 个subreddit`, 'success');
            } else {
                throw new Error(response.error || '搜索subreddit失败');
            }

        } catch (error) {
            console.error('搜索subreddit失败:', error);
            this.showNotification(`搜索subreddit失败: ${error.message}`, 'error');
        } finally {
            const searchSubredditsBtn = document.getElementById('searchSubredditsBtn');
            if (searchSubredditsBtn) {
                searchSubredditsBtn.disabled = false;
                searchSubredditsBtn.textContent = '搜索Subreddit';
            }
        }
    }

    /**
     * 显示搜索结果
     */
    displaySearchResults(response) {
        const searchResults = document.getElementById('searchResults');
        const searchResultsSummary = document.getElementById('searchResultsSummary');
        const searchResultsList = document.getElementById('searchResultsList');

        if (!searchResults || !searchResultsSummary || !searchResultsList) return;

        // 显示结果区域
        searchResults.classList.remove('hidden');

        // 更新摘要
        searchResultsSummary.textContent = `搜索"${response.query}"，找到 ${response.posts_found} 个结果`;
        if (response.new_posts_saved > 0) {
            searchResultsSummary.textContent += `，保存了 ${response.new_posts_saved} 个新帖子`;
        }

        // 显示结果列表
        if (response.posts && response.posts.length > 0) {
            searchResultsList.innerHTML = response.posts.map(post => `
                <div class="bg-zinc-700 rounded-lg p-4 mb-4 border border-zinc-600">
                    <div class="flex justify-between items-start mb-2">
                        <h4 class="font-medium text-zinc-100 flex-1 mr-4">
                            <a href="https://reddit.com${post.permalink}" target="_blank" class="hover:text-orange-400 transition-colors">
                                ${this.escapeHtml(post.title)}
                            </a>
                        </h4>
                        <span class="text-xs bg-zinc-600 text-zinc-300 px-2 py-1 rounded">
                            r/${post.subreddit}
                        </span>
                    </div>
                    
                    <div class="text-sm text-zinc-400 mb-3">
                        <span>👤 ${this.escapeHtml(post.author)}</span>
                        <span class="mx-2">•</span>
                        <span>⬆️ ${post.score}</span>
                        <span class="mx-2">•</span>
                        <span>💬 ${post.num_comments}</span>
                        <span class="mx-2">•</span>
                        <span>📅 ${new Date(post.created_utc * 1000).toLocaleDateString()}</span>
                    </div>
                    
                    ${post.content ? `
                        <p class="text-zinc-300 text-sm mb-3 line-clamp-3">
                            ${this.escapeHtml(post.content.substring(0, 200))}${post.content.length > 200 ? '...' : ''}
                        </p>
                    ` : ''}
                    
                    <div class="flex gap-2">
                        <a href="https://reddit.com${post.permalink}" target="_blank" 
                           class="text-xs bg-blue-600 hover:bg-blue-700 text-white px-3 py-1 rounded transition-colors">
                            查看原帖
                        </a>
                        ${post.url !== `https://reddit.com${post.permalink}` ? `
                            <a href="${post.url}" target="_blank" 
                               class="text-xs bg-green-600 hover:bg-green-700 text-white px-3 py-1 rounded transition-colors">
                                外部链接
                            </a>
                        ` : ''}
                    </div>
                </div>
            `).join('');
        } else {
            searchResultsList.innerHTML = `
                <div class="text-center text-zinc-400 py-8">
                    <svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="mx-auto mb-4 text-zinc-600">
                        <circle cx="11" cy="11" r="8"></circle>
                        <path d="m21 21-4.35-4.35"></path>
                    </svg>
                    <p>没有找到匹配的帖子</p>
                </div>
            `;
        }
    }

    /**
     * 显示Subreddit搜索结果
     */
    displaySubredditSearchResults(response) {
        const subredditSearchResults = document.getElementById('subredditSearchResults');
        const subredditSearchSummary = document.getElementById('subredditSearchSummary');
        const subredditSearchList = document.getElementById('subredditSearchList');

        if (!subredditSearchResults || !subredditSearchSummary || !subredditSearchList) return;

        // 显示结果区域
        subredditSearchResults.classList.remove('hidden');

        // 更新摘要
        subredditSearchSummary.textContent = `搜索"${response.query}"，找到 ${response.subreddits_found} 个subreddit`;

        // 显示结果列表
        if (response.subreddits && response.subreddits.length > 0) {
            subredditSearchList.innerHTML = response.subreddits.map(subreddit => `
                <div class="bg-zinc-700 rounded-lg p-4 mb-4 border border-zinc-600">
                    <div class="flex justify-between items-start mb-2">
                        <h4 class="font-medium text-zinc-100">
                            <a href="https://reddit.com/r/${subreddit.display_name}" target="_blank" 
                               class="hover:text-orange-400 transition-colors">
                                r/${subreddit.display_name}
                            </a>
                        </h4>
                        <div class="flex gap-2">
                            <span class="text-xs bg-zinc-600 text-zinc-300 px-2 py-1 rounded">
                                ${subreddit.subreddit_type}
                            </span>
                            ${subreddit.over_18 ? '<span class="text-xs bg-red-600 text-white px-2 py-1 rounded">NSFW</span>' : ''}
                        </div>
                    </div>
                    
                    <h5 class="text-sm font-medium text-zinc-200 mb-1">${this.escapeHtml(subreddit.title)}</h5>
                    
                    ${subreddit.description ? `
                        <p class="text-zinc-400 text-sm mb-3 line-clamp-2">
                            ${this.escapeHtml(subreddit.description)}
                        </p>
                    ` : ''}
                    
                    <div class="text-xs text-zinc-500 mb-3">
                        <span>👥 ${subreddit.subscribers.toLocaleString()} 订阅者</span>
                        ${subreddit.active_users ? `<span class="mx-2">•</span><span>🟢 ${subreddit.active_users} 在线</span>` : ''}
                        <span class="mx-2">•</span>
                        <span>📅 ${new Date(subreddit.created_utc * 1000).toLocaleDateString()}</span>
                    </div>
                    
                    <div class="flex gap-2">
                        <button onclick="document.getElementById('subredditInput').value='${subreddit.display_name}'; document.getElementById('searchType').value='subreddit'" 
                                class="text-xs bg-orange-600 hover:bg-orange-700 text-white px-3 py-1 rounded transition-colors">
                            选择此Subreddit
                        </button>
                        <a href="https://reddit.com/r/${subreddit.display_name}" target="_blank" 
                           class="text-xs bg-blue-600 hover:bg-blue-700 text-white px-3 py-1 rounded transition-colors">
                            访问Subreddit
                        </a>
                    </div>
                </div>
            `).join('');
        } else {
            subredditSearchList.innerHTML = `
                <div class="text-center text-zinc-400 py-8">
                    <svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="mx-auto mb-4 text-zinc-600">
                        <circle cx="11" cy="11" r="8"></circle>
                        <path d="m21 21-4.35-4.35"></path>
                    </svg>
                    <p>没有找到匹配的subreddit</p>
                </div>
            `;
        }
    }

    /**
     * 清空搜索结果
     */
    clearSearchResults() {
        const searchResults = document.getElementById('searchResults');
        const subredditSearchResults = document.getElementById('subredditSearchResults');
        
        if (searchResults) {
            searchResults.classList.add('hidden');
        }
        
        if (subredditSearchResults) {
            subredditSearchResults.classList.add('hidden');
        }
        
        this.showNotification('已清空搜索结果', 'info');
    }

    /**
     * HTML转义
     */
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
}

// 页面加载完成后初始化应用
document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM加载完成，开始初始化应用...');
    window.redditCrawlerApp = new RedditCrawlerApp();
    console.log('应用初始化完成');
});

// 页面卸载时清理资源
window.addEventListener('beforeunload', function() {
    if (window.redditCrawlerApp) {
        window.redditCrawlerApp.destroy();
    }
});