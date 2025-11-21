/**
 * 用户认证管理
 */

class AuthManager {
    constructor() {
        this.currentUser = null;
        this.apiEndpoint = null;
    }
    
    async _getApiEndpoint() {
        if (this.apiEndpoint) {
            return this.apiEndpoint;
        }
        
        // 使用当前页面的host和port，支持内网访问
        const host = window.location.hostname;
        const port = window.location.port || '5002';
        
        try {
            const response = await fetch('/assets/js/port-config.js');
            if (response.ok) {
                const text = await response.text();
                const match = text.match(/API_PORT\s*=\s*(\d+)/);
                if (match) {
                    this.apiEndpoint = `http://${host}:${match[1]}/api`;
                    return this.apiEndpoint;
                }
            }
        } catch (e) {
            console.warn('无法读取端口配置，使用当前地址');
        }
        
        this.apiEndpoint = `http://${host}:${port}/api`;
        return this.apiEndpoint;
    }
    
    async _makeRequest(url, options = {}) {
        const apiEndpoint = await this._getApiEndpoint();
        const fullUrl = url.startsWith('http') ? url : `${apiEndpoint}${url}`;
        
        const defaultOptions = {
            headers: {
                'Content-Type': 'application/json'
            },
            credentials: 'include'  // 包含cookies
        };
        
        return fetch(fullUrl, { ...defaultOptions, ...options });
    }
    
    async login(email, password) {
        try {
            const response = await this._makeRequest('/auth/login', {
                method: 'POST',
                body: JSON.stringify({ email, password })
            });
            
            const data = await response.json();
            
            if (data.success) {
                this.currentUser = {
                    user_id: data.user_id,
                    email: data.email
                };
                // 保存到本地存储
                localStorage.setItem('user_email', data.email);
                return { success: true, user: this.currentUser };
            } else {
                return { success: false, error: data.error };
            }
        } catch (error) {
            console.error('登录失败:', error);
            return { success: false, error: '登录失败，请检查网络连接' };
        }
    }
    
    async register(email, password) {
        try {
            const response = await this._makeRequest('/auth/register', {
                method: 'POST',
                body: JSON.stringify({ email, password })
            });
            
            const data = await response.json();
            return data;
        } catch (error) {
            console.error('注册失败:', error);
            return { success: false, error: '注册失败，请检查网络连接' };
        }
    }
    
    async logout() {
        try {
            const response = await this._makeRequest('/auth/logout', {
                method: 'POST'
            });
            
            const data = await response.json();
            
            if (data.success) {
                this.currentUser = null;
                localStorage.removeItem('user_email');
                return { success: true };
            } else {
                return { success: false, error: data.error };
            }
        } catch (error) {
            console.error('登出失败:', error);
            return { success: false, error: '登出失败' };
        }
    }
    
    async getCurrentUser() {
        try {
            const response = await this._makeRequest('/auth/me');
            const data = await response.json();
            
            if (data.success) {
                this.currentUser = data.user;
                return { success: true, user: data.user };
            } else {
                this.currentUser = null;
                return { success: false };
            }
        } catch (error) {
            console.error('获取用户信息失败:', error);
            this.currentUser = null;
            return { success: false };
        }
    }
    
    async verifySession() {
        return await this.getCurrentUser();
    }
    
    isLoggedIn() {
        return this.currentUser !== null;
    }
    
    getUser() {
        return this.currentUser;
    }
}

// 创建全局实例
window.authManager = new AuthManager();

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', function() {
    initAuth();
});

async function initAuth() {
    console.log('🔐 初始化认证系统...');
    
    const loginPage = document.getElementById('loginPage');
    const mainApp = document.getElementById('mainApp');
    const loginForm = document.getElementById('loginForm');
    const registerFormSubmit = document.getElementById('registerFormSubmit');
    const logoutBtn = document.getElementById('logoutBtn');
    
    // 检查会话
    const result = await window.authManager.verifySession();
    
    if (result.success) {
        // 已登录，显示主应用
        console.log('✅ 用户已登录:', result.user.email);
        showMainApp();
        updateUserInfo(result.user);
    } else {
        // 未登录，显示登录页面
        console.log('❌ 用户未登录，显示登录页面');
        showLoginPage();
    }
    
    // 登录表单提交
    loginForm.addEventListener('submit', async function(e) {
        e.preventDefault();
        
        const email = document.getElementById('loginEmail').value.trim();
        const password = document.getElementById('loginPassword').value;
        const errorDiv = document.getElementById('loginError');
        
        // 隐藏错误提示
        errorDiv.classList.add('hidden');
        
        // 显示加载状态
        const submitBtn = loginForm.querySelector('button[type="submit"]');
        const originalText = submitBtn.innerHTML;
        submitBtn.innerHTML = '<span class="inline-block animate-spin mr-2">⏳</span> 登录中...';
        submitBtn.disabled = true;
        
        // 调用登录API
        const result = await window.authManager.login(email, password);
        
        if (result.success) {
            console.log('✅ 登录成功');
            showMainApp();
            updateUserInfo(result.user);
        } else {
            console.error('❌ 登录失败:', result.error);
            errorDiv.textContent = result.error || '登录失败，请重试';
            errorDiv.classList.remove('hidden');
            submitBtn.innerHTML = originalText;
            submitBtn.disabled = false;
        }
    });
    
    // 注册表单提交
    registerFormSubmit.addEventListener('submit', async function(e) {
        e.preventDefault();
        
        const email = document.getElementById('registerEmail').value.trim();
        const password = document.getElementById('registerPassword').value;
        const errorDiv = document.getElementById('registerError');
        const successDiv = document.getElementById('registerSuccess');
        
        // 隐藏提示
        errorDiv.classList.add('hidden');
        successDiv.classList.add('hidden');
        
        // 显示加载状态
        const submitBtn = registerFormSubmit.querySelector('button[type="submit"]');
        const originalText = submitBtn.innerHTML;
        submitBtn.innerHTML = '<span class="inline-block animate-spin mr-2">⏳</span> 注册中...';
        submitBtn.disabled = true;
        
        // 调用注册API
        const result = await window.authManager.register(email, password);
        
        if (result.success) {
            console.log('✅ 注册成功');
            successDiv.textContent = '注册成功！正在自动登录...';
            successDiv.classList.remove('hidden');
            
            // 自动登录
            setTimeout(async () => {
                const loginResult = await window.authManager.login(email, password);
                if (loginResult.success) {
                    showMainApp();
                    updateUserInfo(loginResult.user);
                } else {
                    // 登录失败，返回登录页面
                    showLoginForm();
                }
            }, 1000);
        } else {
            console.error('❌ 注册失败:', result.error);
            errorDiv.textContent = result.error || '注册失败，请重试';
            errorDiv.classList.remove('hidden');
            submitBtn.innerHTML = originalText;
            submitBtn.disabled = false;
        }
    });
    
    // 登出按钮
    if (logoutBtn) {
        logoutBtn.addEventListener('click', async function() {
            console.log('🚪 用户登出...');
            const result = await window.authManager.logout();
            if (result.success) {
                console.log('✅ 登出成功');
                showLoginPage();
            } else {
                console.error('❌ 登出失败:', result.error);
                alert('登出失败，请重试');
            }
        });
    }
    
    // 切换登录/注册表单
    document.getElementById('showRegisterLink').addEventListener('click', function(e) {
        e.preventDefault();
        showRegisterForm();
    });
    
    document.getElementById('showLoginLink').addEventListener('click', function(e) {
        e.preventDefault();
        showLoginForm();
    });
}

function showLoginPage() {
    document.getElementById('loginPage').style.display = 'flex';
    document.getElementById('mainApp').style.display = 'none';
    showLoginForm();
}

function showMainApp() {
    document.getElementById('loginPage').style.display = 'none';
    document.getElementById('mainApp').style.display = 'flex';
}

function showLoginForm() {
    const loginFormDiv = document.getElementById('loginForm').parentElement;
    const registerFormDiv = document.getElementById('registerForm');
    loginFormDiv.style.display = 'block';
    registerFormDiv.style.display = 'none';
}

function showRegisterForm() {
    const loginFormDiv = document.getElementById('loginForm').parentElement;
    const registerFormDiv = document.getElementById('registerForm');
    loginFormDiv.style.display = 'none';
    registerFormDiv.style.display = 'block';
}

function updateUserInfo(user) {
    const userEmail = document.getElementById('userEmail');
    const userAvatar = document.getElementById('userAvatar');
    
    if (userEmail && user) {
        userEmail.textContent = user.email;
        // 设置头像为邮箱首字母
        const firstLetter = user.email.charAt(0).toUpperCase();
        if (userAvatar) {
            userAvatar.textContent = firstLetter;
        }
    }
}

