/* HR岗位管理前端逻辑 */

const HR_JOB_API = '/api/hr/jobs';

// ========== 列表页 ==========

function loadJobList(status = '', keyword = '') {
    let url = HR_JOB_API;
    const params = [];
    if (status) params.push(`status=${encodeURIComponent(status)}`);
    if (keyword) params.push(`keyword=${encodeURIComponent(keyword)}`);
    if (params.length > 0) url += '?' + params.join('&');

    fetch(url)
        .then(response => {
            if (response.status === 401) {
                window.location.href = '/login';
                return null;
            }
            return response.json();
        })
        .then(data => {
            if (data && data.success) {
                renderJobList(data.jobs || []);
            }
        })
        .catch(error => {
            console.error('加载岗位列表失败:', error);
            showJobListError('加载失败，请刷新重试');
        });
}

function loadJobStats() {
    fetch(`${HR_JOB_API}/stats`)
        .then(response => {
            if (response.status === 401) return null;
            return response.json();
        })
        .then(data => {
            if (data && data.success && data.stats) {
                renderJobStats(data.stats);
            }
        })
        .catch(error => {
            console.error('加载统计数据失败:', error);
        });
}

function renderJobStats(stats) {
    const container = document.getElementById('jobStats');
    if (!container) return;

    container.innerHTML = `
        <div class="hr-stat-card">
            <div class="hr-stat-number">${stats.total || 0}</div>
            <div class="hr-stat-label">全部岗位</div>
        </div>
        <div class="hr-stat-card draft">
            <div class="hr-stat-number">${stats.draft || 0}</div>
            <div class="hr-stat-label">草稿</div>
        </div>
        <div class="hr-stat-card published">
            <div class="hr-stat-number">${stats.published || 0}</div>
            <div class="hr-stat-label">已发布</div>
        </div>
        <div class="hr-stat-card closed">
            <div class="hr-stat-number">${stats.closed || 0}</div>
            <div class="hr-stat-label">已关闭</div>
        </div>
    `;
}

function renderJobList(jobs) {
    const container = document.getElementById('jobList');
    if (!container) return;

    if (jobs.length === 0) {
        container.innerHTML = `
            <div class="hr-empty-state">
                <div class="hr-empty-state-icon">📋</div>
                <div class="hr-empty-state-text">暂无岗位</div>
                <div class="hr-empty-state-desc">点击右上角"创建岗位"开始招聘</div>
            </div>
        `;
        return;
    }

    container.innerHTML = jobs.map(job => `
        <div class="hr-job-card">
            <div class="hr-job-card-header">
                <div>
                    <h3 class="hr-job-card-title">${escapeHtml(job.title)}</h3>
                </div>
                <span class="hr-job-status ${job.status}">${job.status_label || job.status}</span>
            </div>
            <div class="hr-job-card-meta">
                ${job.department ? `<span>🏢 ${escapeHtml(job.department)}</span>` : ''}
                ${job.experience ? `<span>💼 ${escapeHtml(job.experience)}</span>` : ''}
                ${job.education ? `<span>🎓 ${escapeHtml(job.education)}</span>` : ''}
            </div>
            <div class="hr-job-card-footer">
                <span class="hr-job-date">更新于 ${formatDate(job.updated_at)}</span>
                <div class="hr-job-actions">
                    <button class="hr-btn hr-btn-secondary" onclick="viewJob(${job.id})">查看</button>
                    <button class="hr-btn hr-btn-secondary" onclick="editJob(${job.id})">编辑</button>
                    ${job.status === 'published' ?
                        `<button class="hr-btn hr-btn-primary" onclick="goMatching(${job.id}, '${escapeHtml(job.title)}')">🎯 岗位匹配</button>` : ''}
                    ${job.status === 'draft' || job.status === 'closed' ?
                        `<button class="hr-btn hr-btn-success" onclick="publishJob(${job.id})">发布</button>` : ''}
                    ${job.status === 'published' ?
                        `<button class="hr-btn hr-btn-warning" onclick="closeJob(${job.id})">关闭</button>` : ''}
                    <button class="hr-btn hr-btn-danger" onclick="deleteJob(${job.id})">删除</button>
                </div>
            </div>
        </div>
    `).join('');
}

function showJobListError(message) {
    const container = document.getElementById('jobList');
    if (!container) return;
    container.innerHTML = `
        <div class="hr-empty-state">
            <div class="hr-empty-state-icon">⚠️</div>
            <div class="hr-empty-state-text" style="color:#e53e3e;">${escapeHtml(message)}</div>
        </div>
    `;
}

// ========== 操作 ==========

function viewJob(id) {
    window.location.href = `/hr/jobs/${id}`;
}

function editJob(id) {
    window.location.href = `/hr/jobs/${id}/edit`;
}

function goMatching(jobId, jobTitle) {
    sessionStorage.setItem('matchingJobId', jobId);
    sessionStorage.setItem('matchingJobTitle', jobTitle);
    window.location.href = '/hr/matching';
}

function publishJob(id) {
    if (!confirm('确定要发布该岗位吗？')) return;

    fetch(`${HR_JOB_API}/${id}/publish`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            alert('发布成功');
            refreshJobList();
        } else {
            alert(data.message || data.error || '发布失败');
        }
    })
    .catch(error => {
        console.error('发布失败:', error);
        alert('发布失败，请重试');
    });
}

function closeJob(id) {
    if (!confirm('确定要关闭该岗位吗？关闭后将不再招聘。')) return;

    fetch(`${HR_JOB_API}/${id}/close`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            alert('已关闭');
            refreshJobList();
        } else {
            alert(data.message || data.error || '关闭失败');
        }
    })
    .catch(error => {
        console.error('关闭失败:', error);
        alert('关闭失败，请重试');
    });
}

function deleteJob(id) {
    if (!confirm('确定要删除该岗位吗？此操作不可恢复。')) return;

    fetch(`${HR_JOB_API}/${id}`, {
        method: 'DELETE'
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            alert('删除成功');
            refreshJobList();
        } else {
            alert(data.message || data.error || '删除失败');
        }
    })
    .catch(error => {
        console.error('删除失败:', error);
        alert('删除失败，请重试');
    });
}

function refreshJobList() {
    const statusFilter = document.querySelector('.hr-filter-btn.active');
    const status = statusFilter ? statusFilter.dataset.status : '';
    const keywordInput = document.getElementById('searchInput');
    const keyword = keywordInput ? keywordInput.value : '';

    loadJobList(status, keyword);
    loadJobStats();
}

// ========== 创建/编辑表单 ==========

let currentSkills = [];

function initJobForm(jobId = null) {
    if (jobId) {
        loadJobDetail(jobId);
    }
    bindSkillInput();
}

function loadJobDetail(id) {
    fetch(`${HR_JOB_API}/${id}`)
        .then(response => {
            if (response.status === 401) {
                window.location.href = '/login';
                return null;
            }
            return response.json();
        })
        .then(data => {
            if (data && data.success && data.job) {
                fillJobForm(data.job);
            } else if (data) {
                alert(data.message || data.error || '加载失败');
            }
        })
        .catch(error => {
            console.error('加载岗位详情失败:', error);
            alert('加载失败，请刷新重试');
        });
}

function fillJobForm(job) {
    if (document.getElementById('jobTitle')) document.getElementById('jobTitle').value = job.title || '';
    if (document.getElementById('jobDepartment')) document.getElementById('jobDepartment').value = job.department || '';
    if (document.getElementById('jobDescription')) document.getElementById('jobDescription').value = job.description || '';
    if (document.getElementById('jobExperience')) document.getElementById('jobExperience').value = job.experience || '';
    if (document.getElementById('jobEducation')) document.getElementById('jobEducation').value = job.education || '';

    if (Array.isArray(job.required_skills)) {
        currentSkills = [...job.required_skills];
    }
    renderSkillTags();
}

function bindSkillInput() {
    const addBtn = document.getElementById('addSkillBtn');
    const skillInput = document.getElementById('skillInput');

    if (addBtn && skillInput) {
        addBtn.addEventListener('click', addSkillFromInput);
        skillInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                e.preventDefault();
                addSkillFromInput();
            }
        });
    }
}

function addSkillFromInput() {
    const input = document.getElementById('skillInput');
    if (!input) return;

    const value = input.value.trim();
    if (value && !currentSkills.includes(value)) {
        currentSkills.push(value);
        renderSkillTags();
    }
    input.value = '';
    input.focus();
}

function renderSkillTags() {
    const container = document.getElementById('skillTags');
    if (!container) return;

    container.innerHTML = currentSkills.map((skill, index) => `
        <span class="hr-skill-tag-item">
            ${escapeHtml(skill)}
            <span class="hr-skill-tag-remove" onclick="removeSkill(${index})">&times;</span>
        </span>
    `).join('');
}

function removeSkill(index) {
    currentSkills.splice(index, 1);
    renderSkillTags();
}

function submitJobForm(isEdit = false, jobId = null) {
    const title = document.getElementById('jobTitle')?.value.trim();
    const department = document.getElementById('jobDepartment')?.value.trim();
    const description = document.getElementById('jobDescription')?.value.trim();
    const experience = document.getElementById('jobExperience')?.value.trim();
    const education = document.getElementById('jobEducation')?.value.trim();

    if (!title) {
        alert('请输入岗位名称');
        return;
    }

    const data = {
        title,
        department,
        description,
        required_skills: currentSkills,
        experience,
        education
    };

    let url, method;
    if (isEdit && jobId) {
        url = `${HR_JOB_API}/${jobId}`;
        method = 'PUT';
    } else {
        url = HR_JOB_API;
        method = 'POST';
    }

    fetch(url, {
        method: method,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            alert(isEdit ? '更新成功' : '创建成功');
            window.location.href = '/hr/jobs';
        } else {
            alert(data.message || data.error || '操作失败');
        }
    })
    .catch(error => {
        console.error('提交失败:', error);
        alert('操作失败，请重试');
    });
}

// ========== 详情页 ==========

function loadJobDetailPage(id) {
    fetch(`${HR_JOB_API}/${id}`)
        .then(response => {
            if (response.status === 401) {
                window.location.href = '/login';
                return null;
            }
            return response.json();
        })
        .then(data => {
            if (data && data.success && data.job) {
                renderJobDetail(data.job);
            } else if (data) {
                showJobDetailError(data.message || data.error || '加载失败');
            }
        })
        .catch(error => {
            console.error('加载岗位详情失败:', error);
            showJobDetailError('加载失败，请刷新重试');
        });
}

function renderJobDetail(job) {
    const container = document.getElementById('jobDetail');
    if (!container) return;

    const skillsHtml = job.required_skills && job.required_skills.length > 0
        ? job.required_skills.map(s => `<span class="hr-skill-tag">${escapeHtml(s)}</span>`).join('')
        : '<span style="color:#a0aec0;">暂无</span>';

    container.innerHTML = `
        <div class="hr-job-detail-header">
            <div>
                <h1 class="hr-job-detail-title">${escapeHtml(job.title)}</h1>
                <div class="hr-job-detail-meta">
                    ${job.department ? `<span>🏢 ${escapeHtml(job.department)}</span>` : ''}
                    ${job.experience ? `<span>💼 ${escapeHtml(job.experience)}</span>` : ''}
                    ${job.education ? `<span>🎓 ${escapeHtml(job.education)}</span>` : ''}
                </div>
            </div>
            <span class="hr-job-status ${job.status}">${job.status_label || job.status}</span>
        </div>

        <div class="hr-job-section">
            <h3 class="hr-job-section-title">技能要求</h3>
            <div class="hr-job-skills">
                ${skillsHtml}
            </div>
        </div>

        <div class="hr-job-section">
            <h3 class="hr-job-section-title">岗位描述</h3>
            <div class="hr-job-section-content" style="white-space: pre-wrap;">
                ${escapeHtml(job.description || '暂无描述')}
            </div>
        </div>

        <div class="hr-job-detail-footer">
            <span class="hr-job-detail-date">
                创建于 ${formatDate(job.created_at)} · 更新于 ${formatDate(job.updated_at)}
            </span>
            <div class="hr-job-detail-actions">
                <button class="hr-btn hr-btn-secondary" onclick="window.location.href='/hr/jobs'">返回列表</button>
                <button class="hr-btn hr-btn-secondary" onclick="editJob(${job.id})">编辑</button>
                ${job.status === 'draft' || job.status === 'closed' ?
                    `<button class="hr-btn hr-btn-success" onclick="publishJob(${job.id})">发布</button>` : ''}
                ${job.status === 'published' ?
                    `<button class="hr-btn hr-btn-warning" onclick="closeJob(${job.id})">关闭</button>` : ''}
                <button class="hr-btn hr-btn-danger" onclick="deleteJob(${job.id})">删除</button>
            </div>
        </div>
    `;
}

function showJobDetailError(message) {
    const container = document.getElementById('jobDetail');
    if (!container) return;
    container.innerHTML = `
        <div class="hr-empty-state">
            <div class="hr-empty-state-icon">⚠️</div>
            <div class="hr-empty-state-text" style="color:#e53e3e;">${escapeHtml(message)}</div>
        </div>
    `;
}

// ========== 工具函数 ==========

function escapeHtml(text) {
    const div = document.createElement('div');
    div.appendChild(document.createTextNode(text || ''));
    return div.innerHTML;
}

function formatDate(dateStr) {
    if (!dateStr) return '-';
    try {
        const date = new Date(dateStr);
        const y = date.getFullYear();
        const m = String(date.getMonth() + 1).padStart(2, '0');
        const d = String(date.getDate()).padStart(2, '0');
        return `${y}-${m}-${d}`;
    } catch (e) {
        return dateStr;
    }
}

function bindLogout() {
    const logoutBtn = document.getElementById('logoutBtn');
    if (logoutBtn) {
        logoutBtn.addEventListener('click', async function() {
            if (!confirm('确定要退出登录吗？')) return;
            try {
                await fetch('/api/auth/logout', { method: 'POST' });
            } catch (e) {}
            window.location.href = '/login';
        });
    }
}
