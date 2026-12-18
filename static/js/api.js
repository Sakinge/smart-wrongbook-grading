const API = {
    async request(url, options = {}) {
        const config = { headers: {}, ...options };
        if (!(options.body instanceof FormData)) {
            config.headers['Content-Type'] = 'application/json';
        }
        const resp = await fetch(url, config);
        const data = await resp.json();
        if (!resp.ok && !data.success) throw new Error(data.message || `HTTP ${resp.status}`);
        return data;
    },
    get(url) { return this.request(url); },
    post(url, body) { return this.request(url, { method: 'POST', body: JSON.stringify(body) }); },
    postForm(url, formData) { return this.request(url, { method: 'POST', body: formData }); },
    put(url, body) { return this.request(url, { method: 'PUT', body: JSON.stringify(body) }); },
    del(url) { return this.request(url, { method: 'DELETE' }); },

    // Auth
    register(u,p) { return this.post('/api/auth/register',{username:u,password:p}); },
    login(u,p) { return this.post('/api/auth/login',{username:u,password:p}); },
    logout() { return this.post('/api/auth/logout'); },
    me() { return this.get('/api/auth/me'); },

    // Upload
    uploadFiles(formData) { return this.postForm('/api/upload/files', formData); },
    extractQuestions(sessionId) { return this.post('/api/upload/extract', {session_id:sessionId}); },
    updateQuestion(qId, data) { return this.put(`/api/upload/question/${qId}`, data); },
    deleteQuestion(qId) { return this.del(`/api/upload/question/${qId}`); },
    addQuestion(sessionId, data) { return this.post('/api/upload/question', {session_id:sessionId, ...data}); },

    // Grading
    startGrading(sessionId) { return this.post('/api/grading/grade', {session_id:sessionId}); },
    getGradingResult(sessionId) { return this.get(`/api/grading/result/${sessionId}`); },

    // WrongBook
    listWrong(params) { const qs=new URLSearchParams(params).toString(); return this.get(`/api/wrongbook/list?${qs}`); },
    getWrong(id) { return this.get(`/api/wrongbook/${id}`); },
    markMastered(id) { return this.put(`/api/wrongbook/${id}/master`); },
    searchWrong(q) { return this.get(`/api/wrongbook/search?q=${encodeURIComponent(q)}`); },

    // Analysis
    getOverview() { return this.get('/api/analysis/overview'); },
    getKnowledge() { return this.get('/api/analysis/knowledge'); },
    getSubjectAccuracy() { return this.get('/api/analysis/subjects'); },
    getSuggestion() { return this.get('/api/analysis/suggestion'); },

    // Settings
    getSettings() { return this.get('/api/settings'); },
    saveApiKey(key) { return this.put('/api/settings/api-key', {api_key:key}); },
    updateProfile(data) { return this.put('/api/settings/profile', data); },
    exportData() { return this.get('/api/settings/export'); },
    clearData() { return this.del('/api/settings/clear'); },
};

// Global utilities
function showToast(msg, type='success') {
    const container = document.getElementById('toastContainer');
    if (!container) return;
    const t = document.createElement('div');
    t.className = `toast toast-${type}`;
    t.textContent = msg;
    container.appendChild(t);
    setTimeout(() => { t.style.opacity='0'; t.style.transform='translateX(100%)'; setTimeout(()=>t.remove(),300); }, 3000);
}

async function showConfirm(msg) {
    return new Promise(resolve => {
        const container = document.getElementById('confirmContainer');
        if (!container) { resolve(false); return; }
        const overlay = document.createElement('div');
        overlay.className = 'confirm-overlay';
        overlay.innerHTML = `<div class="confirm-dialog">
            <p>${msg}</p>
            <div class="confirm-actions">
                <button class="btn btn-outline" id="confirmNo">Cancel</button>
                <button class="btn btn-danger" id="confirmYes">Confirm</button>
            </div></div>`;
        container.appendChild(overlay);
        overlay.querySelector('#confirmYes').onclick = () => { overlay.remove(); resolve(true); };
        overlay.querySelector('#confirmNo').onclick = () => { overlay.remove(); resolve(false); };
        overlay.addEventListener('click', (e) => { if(e.target===overlay){overlay.remove();resolve(false);} });
    });
}

async function handleLogout() {
    const confirmed = await showConfirm('Are you sure you want to log out?');
    if (confirmed) {
        await API.logout();
        window.location.href = '/login';
    }
}

function toggleUserMenu() {
    document.getElementById('userDropdown')?.classList.toggle('open');
}

document.addEventListener('click', (e) => {
    const menu = document.getElementById('userDropdown');
    const trigger = document.querySelector('.user-menu');
    if (menu && trigger && !trigger.contains(e.target) && !menu.contains(e.target)) {
        menu.classList.remove('open');
    }
});

function formatDate(iso) {
    if (!iso) return '';
    const d = new Date(iso);
    return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
}

// Mobile sidebar toggle
function toggleSidebar() {
    const sidebar = document.querySelector('.sidebar');
    const backdrop = document.querySelector('.sidebar-backdrop');
    if (!sidebar) return;
    sidebar.classList.toggle('open');
    if (backdrop) backdrop.classList.toggle('show');
}

// Create mobile menu button and backdrop if on mobile
document.addEventListener('DOMContentLoaded', () => {
    // Add mobile menu button
    if (!document.querySelector('.mobile-menu-btn') && document.querySelector('.sidebar')) {
        const btn = document.createElement('button');
        btn.className = 'mobile-menu-btn';
        btn.innerHTML = '&#9776;';
        btn.setAttribute('aria-label', 'Toggle menu');
        btn.onclick = toggleSidebar;
        document.body.appendChild(btn);

        const backdrop = document.createElement('div');
        backdrop.className = 'sidebar-backdrop';
        backdrop.onclick = toggleSidebar;
        document.body.appendChild(backdrop);
    }
});
