/**
 * 角色检测与用户状态管理工具（Candidate页面专用）
 * 用于所有 Candidate 页面：
 *   1. 检测当前登录角色（仅Candidate）
 *   2. 更新头像区域：登录后显示用户名，游客显示登录/注册入口
 *   3. 更新下拉菜单：登录后显示个人中心/退出，游客显示登录/注册
 *
 * 使用方式:
 *   1. 在页面引入 auth.css 和此脚本
 *   2. 调用 AuthRole.init() 自动初始化
 *   3. 可通过 AuthRole.getUserInfo() 获取当前用户信息
 *
 * 注意:
 *   - 仅用于前端显示控制，真正的权限校验由后端中间件保障
 *   - HR角色访问Candidate页面会被后端重定向到HR工作台
 */

const AuthRole = (function() {
    let userInfo = null;
    let initialized = false;

    const STORAGE_KEY = 'ai_recruitment_current_role';

    function getCurrentRoleFromStorage() {
        try {
            return localStorage.getItem(STORAGE_KEY);
        } catch (e) {
            return null;
        }
    }

    function setCurrentRoleToStorage(role) {
        try {
            localStorage.setItem(STORAGE_KEY, role);
        } catch (e) {
            console.warn('设置角色上下文失败:', e);
        }
    }

    function clearCurrentRoleFromStorage() {
        try {
            localStorage.removeItem(STORAGE_KEY);
        } catch (e) {
            console.warn('清除角色上下文失败:', e);
        }
    }

    async function getUserInfo() {
        if (userInfo) return userInfo;
        try {
            const resp = await fetch('/api/auth/current_user');
            const data = await resp.json();
            if (data.success) {
                userInfo = data;
                return data;
            }
        } catch (e) {
            console.warn('获取用户信息失败:', e);
        }
        return { logged_in: false };
    }

    async function isHr() {
        const storedRole = getCurrentRoleFromStorage();
        if (storedRole === 'hr') {
            const info = await getUserInfo();
            return info.hr_logged_in === true;
        }
        if (storedRole === 'candidate') {
            return false;
        }
        const info = await getUserInfo();
        if (info.hr_logged_in !== undefined) {
            return info.hr_logged_in;
        }
        return info.logged_in && info.user && info.user.role === 'hr';
    }

    async function isCandidate() {
        const storedRole = getCurrentRoleFromStorage();
        if (storedRole === 'candidate') {
            const info = await getUserInfo();
            return info.candidate_logged_in === true;
        }
        if (storedRole === 'hr') {
            return false;
        }
        const info = await getUserInfo();
        if (info.candidate_logged_in !== undefined) {
            return info.candidate_logged_in;
        }
        return info.logged_in && info.user && info.user.role === 'candidate';
    }

    async function getUsername() {
        const info = await getUserInfo();
        return info.logged_in && info.user ? info.user.username : null;
    }

    function injectReturnHrButton() {
        const navLinks = document.querySelector('.navbar .nav-links');
        if (navLinks && !navLinks.querySelector('.nav-return-hr')) {
            const link = _createReturnLink();
            navLinks.appendChild(link);
            return;
        }
        const headerNav = document.querySelector('.header .nav');
        if (headerNav && !headerNav.querySelector('.nav-return-hr')) {
            const link = _createReturnLink();
            headerNav.appendChild(link);
            return;
        }
    }

    function _createReturnLink() {
        const a = document.createElement('a');
        a.href = '/hr/dashboard';
        a.className = 'nav-return-hr';
        a.innerHTML = '↩ 返回HR后台';
        return a;
    }

    async function updateProfileCard() {
        const card = document.getElementById('profileCard');
        if (!card) return;

        const info = await getUserInfo();
        const nameEl = document.getElementById('profileName');
        const emailEl = document.getElementById('profileEmail');

        if (info.logged_in && info.user) {
            if (nameEl) nameEl.textContent = info.user.username;
            if (emailEl) emailEl.textContent = info.user.role === 'hr' ? 'HR' : '候选人';
            _updateDropdownForLoggedIn(info.user);
        } else {
            if (nameEl) nameEl.textContent = '游客';
            if (emailEl) emailEl.textContent = '点击登录/注册';
            _updateDropdownForGuest();
        }
    }

    function _updateDropdownForLoggedIn(user) {
        const dropdown = document.getElementById('userDropdown');
        if (!dropdown) return;

        let items = [
            { icon: '👤', text: '个人中心', action: () => window.location.href = '/dashboard' },
            { divider: true },
        ];

        items.push({ icon: '🚪', text: '退出登录', action: _logout });

        _renderDropdown(items);
    }

    function _updateDropdownForGuest() {
        const dropdown = document.getElementById('userDropdown');
        if (!dropdown) return;

        const items = [
            { icon: '🔑', text: '登录', action: () => window.location.href = '/login' },
            { icon: '📝', text: '注册', action: () => window.location.href = '/register' },
            { divider: true },
            { icon: '🏢', text: 'HR登录入口', badge: '招聘管理', action: () => window.location.href = '/hr/login' },
        ];

        _renderDropdown(items);
    }

    function _renderDropdown(items) {
        const dropdown = document.getElementById('userDropdown');
        if (!dropdown) return;

        dropdown.innerHTML = '';

        items.forEach(item => {
            if (item.divider) {
                const divider = document.createElement('div');
                divider.className = 'user-dropdown-divider';
                dropdown.appendChild(divider);
            } else {
                const div = document.createElement('div');
                div.className = 'user-dropdown-item';
                div.innerHTML = `<span>${item.icon}</span> ${item.text}`;
                if (item.badge) {
                    div.innerHTML += `<span class="user-dropdown-badge">${item.badge}</span>`;
                }
                div.onclick = item.action;
                dropdown.appendChild(div);
            }
        });
    }

    async function _logout() {
        try {
            const storedRole = getCurrentRoleFromStorage();
            const info = await getUserInfo();
            let logoutUrl = '/api/auth/logout';
            if (storedRole === 'hr' || window.location.pathname.startsWith('/hr/')) {
                logoutUrl = '/api/auth/hr/logout';
            } else if (storedRole === 'candidate' || info.candidate_logged_in) {
                logoutUrl = '/api/auth/candidate/logout';
            }
            await fetch(logoutUrl, { method: 'POST' });
        } catch (e) {
            console.warn('退出登录失败:', e);
        }
        clearCurrentRoleFromStorage();
        window.location.href = '/dashboard';
    }

    async function init() {
        if (initialized) return isHr();
        initialized = true;

        await getUserInfo();

        updateProfileCard();

        return isHr();
    }

    return {
        init: init,
        getUserInfo: getUserInfo,
        isHr: isHr,
        isCandidate: isCandidate,
        getUsername: getUsername,
        injectReturnHrButton: injectReturnHrButton,
        updateProfileCard: updateProfileCard,
        setCurrentRole: setCurrentRoleToStorage,
        getCurrentRole: getCurrentRoleFromStorage,
        clearCurrentRole: clearCurrentRoleFromStorage
    };
})();

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function() { AuthRole.init(); });
} else {
    AuthRole.init();
}
