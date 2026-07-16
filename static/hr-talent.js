/* HR人才库前端逻辑 - Phase 4.3 */

const TALENT_API = '/api/hr/talent';

// 当前筛选状态
let currentFilters = {
    keyword: '',
    education: '',
    experience: '',
    status: '',
    interview_status: '',
    has_evaluation: ''
};

let selectedCandidateId = null;
let searchTimeout = null;

// ========== 初始化 ==========
document.addEventListener('DOMContentLoaded', function() {
    loadTalentList();
    loadTalentStats();
    bindLogout();
});

// ========== 搜索与筛选 ==========
function onSearchInput() {
    if (searchTimeout) clearTimeout(searchTimeout);
    searchTimeout = setTimeout(function() {
        currentFilters.keyword = document.getElementById('searchInput').value.trim();
        currentFilters.experience = document.getElementById('experienceInput').value.trim();
        currentFilters.education = document.getElementById('educationInput').value.trim();
        loadTalentList();
    }, 400);
}

function filterByStatus(btn, status) {
    document.querySelectorAll('.talent-filter-group .hr-filter-btn[data-status]').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    currentFilters.status = status;
    loadTalentList();
}

function filterByInterview(btn, interview) {
    document.querySelectorAll('.talent-filter-group .hr-filter-btn[data-interview]').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    currentFilters.interview_status = interview;
    loadTalentList();
}

function filterByEval(btn, evalVal) {
    document.querySelectorAll('.talent-filter-group .hr-filter-btn[data-eval]').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    currentFilters.has_evaluation = evalVal;
    loadTalentList();
}

// ========== 列表加载 ==========
function loadTalentList() {
    const params = [];
    if (currentFilters.keyword) params.push(`keyword=${encodeURIComponent(currentFilters.keyword)}`);
    if (currentFilters.education) params.push(`education=${encodeURIComponent(currentFilters.education)}`);
    if (currentFilters.experience) params.push(`experience=${encodeURIComponent(currentFilters.experience)}`);
    if (currentFilters.status) params.push(`status=${encodeURIComponent(currentFilters.status)}`);
    if (currentFilters.interview_status) params.push(`interview_status=${encodeURIComponent(currentFilters.interview_status)}`);
    if (currentFilters.has_evaluation) params.push(`has_evaluation=${encodeURIComponent(currentFilters.has_evaluation)}`);

    const url = TALENT_API + (params.length > 0 ? '?' + params.join('&') : '');

    fetch(url)
        .then(response => {
            if (response.status === 401) {
                window.location.href = '/login';
                return null;
            }
            if (response.status === 403) {
                showTalentListError('无权限访问人才库');
                return null;
            }
            return response.json();
        })
        .then(data => {
            if (data && data.success) {
                renderTalentList(data.talents || []);
                document.getElementById('listCount').textContent = data.total || 0;
            } else if (data) {
                showTalentListError(data.message || data.error || '加载失败');
            }
        })
        .catch(error => {
            console.error('加载人才库列表失败:', error);
            showTalentListError('加载失败，请刷新重试');
        });
}

function loadTalentStats() {
    fetch(`${TALENT_API}/stats`)
        .then(response => {
            if (response.status === 401) return null;
            return response.json();
        })
        .then(data => {
            if (data && data.success && data.stats) {
                renderTalentStats(data.stats);
            }
        })
        .catch(error => {
            console.error('加载统计数据失败:', error);
        });
}

function renderTalentStats(stats) {
    const container = document.getElementById('talentStats');
    if (!container) return;

    container.innerHTML = `
        <div class="hr-stat-card">
            <div class="hr-stat-number">${stats.total || 0}</div>
            <div class="hr-stat-label">人才总数</div>
        </div>
        <div class="hr-stat-card parsed">
            <div class="hr-stat-number">${stats.parsed || 0}</div>
            <div class="hr-stat-label">已完成解析</div>
        </div>
        <div class="hr-stat-card interviewing">
            <div class="hr-stat-number">${stats.interviewing || 0}</div>
            <div class="hr-stat-label">面试中</div>
        </div>
        <div class="hr-stat-card finished">
            <div class="hr-stat-number">${stats.interview_finished || 0}</div>
            <div class="hr-stat-label">面试完成</div>
        </div>
        <div class="hr-stat-card evaluated">
            <div class="hr-stat-number">${stats.evaluated || 0}</div>
            <div class="hr-stat-label">已评估</div>
        </div>
    `;
}

function renderTalentList(talents) {
    const container = document.getElementById('talentList');
    if (!container) return;

    if (talents.length === 0) {
        container.innerHTML = `
            <div class="hr-empty-state">
                <div class="hr-empty-state-icon">📭</div>
                <div class="hr-empty-state-text">暂无候选人</div>
                <div class="hr-empty-state-desc">候选人上传简历后将自动进入人才库</div>
            </div>
        `;
        return;
    }

    container.innerHTML = talents.map(t => {
        const statusClass = `talent-status-${t.status}`;
        const interviewBadge = t.has_interview
            ? `<span class="talent-card-interview-badge ${t.interview_status === 'completed' ? 'completed' : 'ongoing'}">${escapeHtml(t.interview_status_label)}</span>`
            : `<span class="talent-card-interview-badge none">待面试</span>`;

        const evalBadge = t.has_evaluation
            ? `<span class="talent-card-eval-badge">已评估</span>`
            : `<span class="talent-card-eval-badge none">未评估</span>`;

        const skillsHtml = (t.skills || []).slice(0, 3).map(s =>
            `<span class="talent-card-skill-tag">${escapeHtml(typeof s === 'string' ? s : (s.name || ''))}</span>`
        ).join('');

        const activeClass = t.id === selectedCandidateId ? ' active' : '';

        return `
            <div class="talent-card${activeClass}" onclick="selectTalent(${t.id})">
                <div class="talent-card-header">
                    <div class="talent-card-name">
                        <div class="talent-avatar">${escapeHtml((t.name || '?').charAt(0))}</div>
                        <div class="talent-name-text">${escapeHtml(t.name || '未识别')}</div>
                    </div>
                    <span class="talent-card-status ${statusClass}">${escapeHtml(t.status_label)}</span>
                </div>
                <div class="talent-card-meta">
                    ${t.education ? `<span>🎓 ${escapeHtml(t.education)}</span>` : ''}
                    ${t.work_years ? `<span>💼 ${t.work_years}年</span>` : ''}
                </div>
                ${skillsHtml ? `<div class="talent-card-skills">${skillsHtml}</div>` : ''}
                <div class="talent-card-footer">
                    <div>${interviewBadge} ${evalBadge}</div>
                    <span>${formatDate(t.updated_at)}</span>
                </div>
            </div>
        `;
    }).join('');
}

function showTalentListError(message) {
    const container = document.getElementById('talentList');
    if (!container) return;
    container.innerHTML = `
        <div class="hr-empty-state">
            <div class="hr-empty-state-icon">⚠️</div>
            <div class="hr-empty-state-text" style="color:#e53e3e;">${escapeHtml(message)}</div>
        </div>
    `;
}

// ========== 详情加载 ==========
function selectTalent(candidateId) {
    selectedCandidateId = candidateId;

    // 更新列表选中状态（仅切换高亮，不重新加载列表）
    document.querySelectorAll('.talent-card').forEach(card => {
        card.classList.toggle('active', parseInt(card.getAttribute('onclick').match(/\d+/)[0]) === candidateId);
    });

    loadTalentDetail(candidateId);
}

function loadTalentDetail(candidateId) {
    const container = document.getElementById('talentDetail');
    container.innerHTML = `
        <div class="hr-empty-state">
            <div class="hr-empty-state-icon">⏳</div>
            <div class="hr-empty-state-text">加载中...</div>
        </div>
    `;

    fetch(`${TALENT_API}/${candidateId}`)
        .then(response => {
            if (response.status === 401) {
                window.location.href = '/login';
                return null;
            }
            return response.json();
        })
        .then(data => {
            if (data && data.success && data.talent) {
                renderTalentDetail(data.talent);
            } else if (data) {
                showTalentDetailError(data.message || data.error || '加载失败');
            }
        })
        .catch(error => {
            console.error('加载候选人详情失败:', error);
            showTalentDetailError('加载失败，请刷新重试');
        });
}

function renderTalentDetail(talent) {
    const container = document.getElementById('talentDetail');
    if (!container) return;

    const basic = talent.basic_info || {};
    const statusClass = `talent-status-${talent.status}`;
    const firstName = (basic.name || '?').charAt(0);

    // 技能
    const skillsHtml = (talent.skills || []).length > 0
        ? talent.skills.map(s => `<span class="talent-skill-tag">${escapeHtml(typeof s === 'string' ? s : (s.name || JSON.stringify(s)))}</span>`).join('')
        : '<div class="talent-detail-empty"><div class="talent-detail-empty-icon">📋</div>暂无技能数据</div>';

    // 项目经历
    const projectsHtml = (talent.projects || []).length > 0
        ? talent.projects.map(p => renderProjectCard(p)).join('')
        : '<div class="talent-detail-empty"><div class="talent-detail-empty-icon">📁</div>暂无项目经历</div>';

    // 工作经历
    const workExpHtml = (talent.work_experience || []).length > 0
        ? talent.work_experience.map(w => renderWorkExpCard(w)).join('')
        : '<div class="talent-detail-empty"><div class="talent-detail-empty-icon">💼</div>暂无工作经历</div>';

    // 简历文件
    const resumeHtml = talent.resume
        ? renderResumeBox(talent)
        : '<div class="talent-detail-empty"><div class="talent-detail-empty-icon">📄</div>暂无简历</div>';

    // 简历分析报告
    const reportHtml = talent.resume_report
        ? renderReportBox(talent.resume_report)
        : '<div class="talent-detail-empty"><div class="talent-detail-empty-icon">📊</div>暂无简历分析报告</div>';

    // 面试记录
    const interviewHtml = talent.latest_interview
        ? renderInterviewBox(talent.latest_interview)
        : '<div class="talent-detail-empty"><div class="talent-detail-empty-icon">🎤</div>暂无面试记录</div>';

    // 评估报告
    const evalHtml = talent.latest_evaluation
        ? renderEvalBox(talent.latest_evaluation)
        : '<div class="talent-detail-empty"><div class="talent-detail-empty-icon">📝</div>暂无评估报告</div>';

    container.innerHTML = `
        <div class="talent-detail-content">
            <!-- 头部 -->
            <div class="talent-detail-header">
                <div class="talent-detail-title-area">
                    <div class="talent-detail-avatar">${escapeHtml(firstName)}</div>
                    <div>
                        <h2 class="talent-detail-name">${escapeHtml(basic.name || '未识别')}</h2>
                        <div class="talent-detail-subtitle">
                            ${basic.work_years ? `${basic.work_years}年经验` : ''}
                            ${talent.education ? ` · ${escapeHtml(talent.education)}` : ''}
                            ${basic.email ? ` · ${escapeHtml(basic.email)}` : ''}
                        </div>
                    </div>
                </div>
                <span class="talent-card-status ${statusClass}">${escapeHtml(talent.status_label)}</span>
            </div>

            <!-- 基础信息 -->
            <div class="talent-detail-section">
                <h3 class="talent-detail-section-title">📋 基础信息</h3>
                <div class="talent-info-grid">
                    <div class="talent-info-item">
                        <span class="talent-info-label">姓名</span>
                        <span class="talent-info-value">${escapeHtml(basic.name || '-')}</span>
                    </div>
                    <div class="talent-info-item">
                        <span class="talent-info-label">手机号</span>
                        <span class="talent-info-value">${escapeHtml(basic.phone || '-')}</span>
                    </div>
                    <div class="talent-info-item">
                        <span class="talent-info-label">邮箱</span>
                        <span class="talent-info-value">${escapeHtml(basic.email || '-')}</span>
                    </div>
                    <div class="talent-info-item">
                        <span class="talent-info-label">学历</span>
                        <span class="talent-info-value">${escapeHtml(talent.education || '-')}</span>
                    </div>
                    <div class="talent-info-item">
                        <span class="talent-info-label">工作年限</span>
                        <span class="talent-info-value">${basic.work_years || 0} 年</span>
                    </div>
                    <div class="talent-info-item">
                        <span class="talent-info-label">更新时间</span>
                        <span class="talent-info-value">${formatDateTime(talent.updated_at)}</span>
                    </div>
                </div>
            </div>

            <!-- 技能 -->
            <div class="talent-detail-section">
                <h3 class="talent-detail-section-title">💡 核心技能</h3>
                <div class="talent-skills-list">${skillsHtml}</div>
            </div>

            <!-- 项目经历 -->
            <div class="talent-detail-section">
                <h3 class="talent-detail-section-title">📁 项目经历</h3>
                ${projectsHtml}
            </div>

            <!-- 工作经历 -->
            <div class="talent-detail-section">
                <h3 class="talent-detail-section-title">💼 工作经历</h3>
                ${workExpHtml}
            </div>

            <!-- 简历文件 -->
            <div class="talent-detail-section">
                <h3 class="talent-detail-section-title">📄 简历文件</h3>
                ${resumeHtml}
            </div>

            <!-- 简历分析报告 -->
            <div class="talent-detail-section">
                <h3 class="talent-detail-section-title">📊 简历分析报告</h3>
                ${reportHtml}
            </div>

            <!-- 面试记录 -->
            <div class="talent-detail-section">
                <h3 class="talent-detail-section-title">🎤 最近面试记录</h3>
                ${interviewHtml}
            </div>

            <!-- 评估报告 -->
            <div class="talent-detail-section">
                <h3 class="talent-detail-section-title">📝 评估报告</h3>
                ${evalHtml}
            </div>
        </div>
    `;
}

function renderProjectCard(p) {
    if (typeof p === 'string') {
        return `<div class="talent-exp-card"><div class="talent-exp-desc">${escapeHtml(p)}</div></div>`;
    }
    const name = p.name || p.title || p.project_name || '未命名项目';
    const time = p.time || p.period || p.date || '';
    const role = p.role || p.position || '';
    const desc = p.description || p.desc || p.detail || '';

    return `
        <div class="talent-exp-card">
            <h4 class="talent-exp-title">${escapeHtml(name)}</h4>
            ${time || role ? `<div class="talent-exp-meta">${time ? escapeHtml(time) : ''}${time && role ? ' · ' : ''}${role ? escapeHtml(role) : ''}</div>` : ''}
            ${desc ? `<div class="talent-exp-desc">${escapeHtml(desc)}</div>` : ''}
        </div>
    `;
}

function renderWorkExpCard(w) {
    if (typeof w === 'string') {
        return `<div class="talent-exp-card"><div class="talent-exp-desc">${escapeHtml(w)}</div></div>`;
    }
    const company = w.company || w.company_name || '未知公司';
    const time = w.time || w.period || w.date || '';
    const position = w.position || w.title || w.role || '';
    const desc = w.description || w.desc || w.detail || '';

    return `
        <div class="talent-exp-card">
            <h4 class="talent-exp-title">${escapeHtml(company)}</h4>
            ${time || position ? `<div class="talent-exp-meta">${time ? escapeHtml(time) : ''}${time && position ? ' · ' : ''}${position ? escapeHtml(position) : ''}</div>` : ''}
            ${desc ? `<div class="talent-exp-desc">${escapeHtml(desc)}</div>` : ''}
        </div>
    `;
}

function renderResumeBox(talent) {
    const resume = talent.resume;
    const candidateId = talent.id;
    const resumeId = resume.id;
    const fileIcon = resume.file_type === 'pdf' ? '📕' : '📘';

    return `
        <div class="talent-resume-box">
            <div class="talent-resume-info">
                <div class="talent-resume-icon">${fileIcon}</div>
                <div>
                    <p class="talent-resume-name">${escapeHtml(resume.file_name || '未命名')}</p>
                    <div class="talent-resume-meta">
                        ${escapeHtml(resume.status_label)} · 上传于 ${formatDateTime(resume.created_at)}
                    </div>
                </div>
            </div>
            <div class="talent-resume-actions">
                <button class="hr-btn hr-btn-secondary" onclick="downloadResume(${candidateId}, ${resumeId})">⬇ 下载</button>
            </div>
        </div>
    `;
}

function renderReportBox(report) {
    let html = '<div class="talent-report-box">';

    if (report.comprehensive_score) {
        html += `<div class="talent-report-summary"><span class="talent-report-label">综合评分：</span>${report.comprehensive_score} / 100</div>`;
    }
    if (report.skills_summary) {
        html += `<div class="talent-report-summary"><div class="talent-report-label">技能总结</div><div class="talent-report-content">${escapeHtml(report.skills_summary)}</div></div>`;
    }
    if (report.technical_analysis) {
        html += `<div class="talent-report-summary"><div class="talent-report-label">技术能力分析</div><div class="talent-report-content">${escapeHtml(report.technical_analysis)}</div></div>`;
    }
    if (report.project_experience_summary) {
        html += `<div class="talent-report-summary"><div class="talent-report-label">项目经历总结</div><div class="talent-report-content">${escapeHtml(report.project_experience_summary)}</div></div>`;
    }
    if (report.work_experience_summary) {
        html += `<div class="talent-report-summary"><div class="talent-report-label">工作经历总结</div><div class="talent-report-content">${escapeHtml(report.work_experience_summary)}</div></div>`;
    }
    if (report.career_advice) {
        html += `<div class="talent-report-summary"><div class="talent-report-label">职业建议</div><div class="talent-report-content">${escapeHtml(report.career_advice)}</div></div>`;
    }
    if (report.growth_suggestion) {
        html += `<div class="talent-report-summary"><div class="talent-report-label">成长建议</div><div class="talent-report-content">${escapeHtml(report.growth_suggestion)}</div></div>`;
    }

    const advantages = report.advantages;
    if (Array.isArray(advantages) && advantages.length > 0) {
        html += `<div class="talent-report-summary"><div class="talent-report-label">核心优势</div><div class="talent-report-content">${advantages.map(a => '• ' + escapeHtml(typeof a === 'string' ? a : JSON.stringify(a))).join('\n')}</div></div>`;
    }

    html += `<div class="talent-resume-meta" style="margin-top:10px;">报告生成于 ${formatDateTime(report.created_at)}</div>`;
    html += '</div>';
    return html;
}

function renderInterviewBox(interview) {
    return `
        <div class="talent-interview-box">
            <div class="talent-interview-row">
                <span class="talent-interview-label">面试状态</span>
                <span class="talent-interview-value">${escapeHtml(interview.status_label)}</span>
            </div>
            <div class="talent-interview-row">
                <span class="talent-interview-label">题目进度</span>
                <span class="talent-interview-value">${interview.answered_count || 0} / ${interview.total_questions || 10}</span>
            </div>
            <div class="talent-interview-row">
                <span class="talent-interview-label">开始时间</span>
                <span class="talent-interview-value">${formatDateTime(interview.started_at) || '-'}</span>
            </div>
            <div class="talent-interview-row">
                <span class="talent-interview-label">结束时间</span>
                <span class="talent-interview-value">${formatDateTime(interview.finished_at) || '-'}</span>
            </div>
            <div class="talent-interview-row">
                <span class="talent-interview-label">创建时间</span>
                <span class="talent-interview-value">${formatDateTime(interview.created_at) || '-'}</span>
            </div>
        </div>
    `;
}

function renderEvalBox(evaluation) {
    return `
        <div class="talent-eval-box">
            <div class="talent-eval-scores">
                <div class="talent-eval-score-card overall">
                    <div class="talent-eval-score-value">${evaluation.overall_score || 0}</div>
                    <div class="talent-eval-score-label">综合评分</div>
                </div>
                <div class="talent-eval-score-card">
                    <div class="talent-eval-score-value">${evaluation.technical_score || 0}</div>
                    <div class="talent-eval-score-label">技术能力</div>
                </div>
                <div class="talent-eval-score-card">
                    <div class="talent-eval-score-value">${evaluation.project_score || 0}</div>
                    <div class="talent-eval-score-label">项目能力</div>
                </div>
                <div class="talent-eval-score-card">
                    <div class="talent-eval-score-value">${evaluation.communication_score || 0}</div>
                    <div class="talent-eval-score-label">表达能力</div>
                </div>
            </div>
            ${evaluation.strengths ? `<div class="talent-eval-summary"><strong>优势：</strong>${escapeHtml(evaluation.strengths)}</div>` : ''}
            ${evaluation.weaknesses ? `<div class="talent-eval-summary"><strong>不足：</strong>${escapeHtml(evaluation.weaknesses)}</div>` : ''}
            ${evaluation.suggestions ? `<div class="talent-eval-summary"><strong>建议：</strong>${escapeHtml(evaluation.suggestions)}</div>` : ''}
            <div class="talent-resume-meta" style="margin-top:10px;">评估生成于 ${formatDateTime(evaluation.created_at)}</div>
        </div>
    `;
}

function showTalentDetailError(message) {
    const container = document.getElementById('talentDetail');
    if (!container) return;
    container.innerHTML = `
        <div class="hr-empty-state">
            <div class="hr-empty-state-icon">⚠️</div>
            <div class="hr-empty-state-text" style="color:#e53e3e;">${escapeHtml(message)}</div>
        </div>
    `;
}

// ========== 简历下载 ==========
function downloadResume(candidateId, resumeId) {
    const url = `${TALENT_API}/${candidateId}/resume/${resumeId}/download`;
    // 使用隐藏a标签触发下载
    const a = document.createElement('a');
    a.href = url;
    a.download = '';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
}

// ========== 工具函数 ==========
function escapeHtml(text) {
    if (text === null || text === undefined) return '';
    const div = document.createElement('div');
    div.appendChild(document.createTextNode(String(text)));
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

function formatDateTime(dateStr) {
    if (!dateStr) return '-';
    try {
        const date = new Date(dateStr);
        const y = date.getFullYear();
        const m = String(date.getMonth() + 1).padStart(2, '0');
        const d = String(date.getDate()).padStart(2, '0');
        const h = String(date.getHours()).padStart(2, '0');
        const min = String(date.getMinutes()).padStart(2, '0');
        return `${y}-${m}-${d} ${h}:${min}`;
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
