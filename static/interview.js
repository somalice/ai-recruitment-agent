var currentSessionId = null;
var currentQuestionNo = 0;
var totalQuestions = 8;
var selectedResumeId = null;
var isLoading = false;
var pollInterval = null;
var heartbeatInterval = null;

document.addEventListener('DOMContentLoaded', function() {
    checkActiveInterview();
    
    document.getElementById('btnUpload').addEventListener('click', triggerFileInput);
    document.getElementById('fileInput').addEventListener('change', handleFileSelect);
    document.getElementById('uploadArea').addEventListener('dragover', handleDragOver);
    document.getElementById('uploadArea').addEventListener('dragleave', handleDragLeave);
    document.getElementById('uploadArea').addEventListener('drop', handleDrop);
    
    document.getElementById('btnStart').addEventListener('click', startInterview);
    document.getElementById('sendBtn').addEventListener('click', sendAnswer);
    document.getElementById('btnExit').addEventListener('click', exitInterview);
    document.getElementById('btnRestart').addEventListener('click', restartInterview);
    document.getElementById('btnGenerateReport').addEventListener('click', function() {
        showToast('该功能将在下一阶段开放', 'info');
    });

    document.getElementById('btnResumeInterview').addEventListener('click', resumeInterview);
    document.getElementById('btnRestartNew').addEventListener('click', restartNewInterview);

    document.getElementById('chatInput').addEventListener('keydown', function(e) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendAnswer();
        }
        if (e.key === 'Enter' && e.shiftKey) {
            setTimeout(function() {
                autoResizeTextarea(this);
            }.bind(this), 0);
        }
    });

    document.getElementById('chatInput').addEventListener('input', function() {
        autoResizeTextarea(this);
    });
});

function autoResizeTextarea(textarea) {
    textarea.style.height = 'auto';
    textarea.style.height = Math.min(textarea.scrollHeight, 150) + 'px';
}

function checkActiveInterview() {
    switchToSection('checkResumeSection');
    
    fetch('/api/candidate/interview/check-active', {
        method: 'GET'
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            if (data.has_active && data.session) {
                renderActiveInterview(data.session);
                switchToSection('resumeInterviewSection');
            } else {
                checkAvailableResume();
            }
        } else {
            showToast(data.error || '检测面试状态失败', 'error');
            checkAvailableResume();
        }
    })
    .catch(error => {
        showToast('网络错误，请重试', 'error');
        console.error('Check active interview error:', error);
        checkAvailableResume();
    });
}

var activeSessionId = null;

function renderActiveInterview(session) {
    activeSessionId = session.id;
    document.getElementById('resumeResumeFileName').textContent = session.resume_file_name || '未知';
    document.getElementById('resumeCurrentNo').textContent = session.current_question_no || 0;
    document.getElementById('resumeTotalNo').textContent = session.total_questions || 8;
    document.getElementById('resumeAnsweredCount').textContent = session.answered_count || 0;
    
    var progressPercent = 0;
    if (session.total_questions) {
        progressPercent = ((session.answered_count || 0) / session.total_questions) * 100;
    }
    document.getElementById('resumeProgressBar').style.width = progressPercent + '%';
    
    var lastActiveTime = session.last_active_time;
    if (lastActiveTime) {
        var date = new Date(lastActiveTime);
        document.getElementById('resumeLastActiveTime').textContent = date.toLocaleString('zh-CN');
    } else {
        document.getElementById('resumeLastActiveTime').textContent = '未知';
    }
}

function resumeInterview() {
    if (!activeSessionId) {
        showToast('无法获取面试会话ID', 'error');
        return;
    }
    
    var sessionId = activeSessionId;
    
    switchToSection('checkResumeSection');
    
    fetch('/api/candidate/interview/resume/' + sessionId, {
        method: 'GET'
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            currentSessionId = data.session_id;
            currentQuestionNo = data.current_question_no;
            totalQuestions = data.total_questions;
            
            switchToSection('interviewSection');
            updateStatus('进行中');
            updateProgress();
            
            var chatMessages = document.getElementById('chatMessages');
            chatMessages.innerHTML = '';
            
            if (data.messages && data.messages.length > 0) {
                data.messages.forEach(function(msg) {
                    if (msg.role === 'user') {
                        addUserMessage(msg.content);
                    } else {
                        addAIMessage(msg.content, msg.question_type);
                    }
                });
            }
            
            if (data.conversation_summary) {
                addAIMessage('对话摘要: ' + data.conversation_summary, '系统');
            }
            
            if (data.question) {
                addAIMessage(data.question.content, data.question.type);
            }
            
            scrollToBottom();
            startHeartbeat();
        } else {
            showToast(data.error || '恢复面试失败', 'error');
            checkAvailableResume();
        }
    })
    .catch(error => {
        showToast('网络错误，请重试', 'error');
        console.error('Resume interview error:', error);
        checkAvailableResume();
    });
}

function restartNewInterview() {
    if (heartbeatInterval) {
        clearInterval(heartbeatInterval);
        heartbeatInterval = null;
    }
    currentSessionId = null;
    currentQuestionNo = 0;
    selectedResumeId = null;
    checkAvailableResume();
}

function startHeartbeat() {
    if (heartbeatInterval) {
        clearInterval(heartbeatInterval);
    }
    
    heartbeatInterval = setInterval(function() {
        if (!currentSessionId) {
            clearInterval(heartbeatInterval);
            return;
        }
        
        fetch('/api/candidate/interview/heartbeat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                session_id: currentSessionId
            })
        })
        .then(response => response.json())
        .then(data => {
            if (!data.success) {
                console.warn('Heartbeat failed:', data.error);
            }
        })
        .catch(error => {
            console.warn('Heartbeat error:', error);
        });
    }, 30000);
}

function checkAvailableResume() {
    switchToSection('checkResumeSection');
    
    fetch('/api/candidate/interview/check-resume', {
        method: 'GET'
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            if (data.has_resume && data.resumes && data.resumes.length > 0) {
                renderResumeList(data.resumes);
                switchToSection('resumeListSection');
            } else {
                switchToSection('noResumeSection');
            }
        } else {
            showToast(data.error || '检测简历失败', 'error');
            switchToSection('noResumeSection');
        }
    })
    .catch(error => {
        showToast('网络错误，请重试', 'error');
        console.error('Check resume error:', error);
        switchToSection('noResumeSection');
    });
}

function renderResumeList(resumes) {
    var container = document.getElementById('resumeListContainer');
    container.innerHTML = '';
    
    resumes.forEach(function(resume) {
        var card = document.createElement('div');
        card.className = 'resume-card';
        card.dataset.resumeId = resume.id;
        
        var skillsHtml = '';
        if (resume.skills && resume.skills.length > 0) {
            skillsHtml = resume.skills.map(function(skill) {
                return '<span class="skill-tag">' + skill + '</span>';
            }).join('');
        }
        
        var createdAt = resume.created_at;
        var dateStr = '未知时间';
        if (createdAt) {
            var date = new Date(createdAt);
            dateStr = date.toLocaleDateString('zh-CN');
        }
        
        card.innerHTML = `
            <div class="resume-radio"></div>
            <div class="resume-info">
                <h4>${escapeHtml(resume.file_name || '未知文件名')}</h4>
                <div class="resume-meta">
                    <span>📅 ${dateStr}</span>
                    <span>✅ 解析完成</span>
                    ${resume.work_years > 0 ? '<span>💼 ' + resume.work_years + '年经验</span>' : ''}
                </div>
                ${skillsHtml ? '<div class="resume-skills">' + skillsHtml + '</div>' : ''}
            </div>
        `;
        
        card.addEventListener('click', function() {
            selectResume(resume.id);
        });
        
        container.appendChild(card);
    });
    
    updateStartButton();
}

function selectResume(resumeId) {
    selectedResumeId = resumeId;
    
    document.querySelectorAll('.resume-card').forEach(function(card) {
        if (parseInt(card.dataset.resumeId) === resumeId) {
            card.classList.add('selected');
        } else {
            card.classList.remove('selected');
        }
    });
    
    updateStartButton();
}

function updateStartButton() {
    var btnStart = document.getElementById('btnStart');
    if (selectedResumeId) {
        btnStart.classList.remove('btn-disabled');
        btnStart.disabled = false;
    } else {
        btnStart.classList.add('btn-disabled');
        btnStart.disabled = true;
    }
}

function triggerFileInput() {
    document.getElementById('fileInput').click();
}

function handleFileSelect(e) {
    var file = e.target.files[0];
    if (file) {
        uploadResume(file);
    }
}

function handleDragOver(e) {
    e.preventDefault();
    document.getElementById('uploadArea').classList.add('dragover');
}

function handleDragLeave(e) {
    e.preventDefault();
    document.getElementById('uploadArea').classList.remove('dragover');
}

function handleDrop(e) {
    e.preventDefault();
    document.getElementById('uploadArea').classList.remove('dragover');
    
    var files = e.dataTransfer.files;
    if (files.length > 0) {
        uploadResume(files[0]);
    }
}

function uploadResume(file) {
    var fileExt = file.name.split('.').pop().toLowerCase();
    if (!['pdf', 'doc', 'docx'].includes(fileExt)) {
        showToast('不支持的文件格式，请上传PDF、DOC或DOCX格式', 'error');
        return;
    }
    
    if (file.size > 10 * 1024 * 1024) {
        showToast('文件大小不能超过10MB', 'error');
        return;
    }
    
    switchToSection('uploadingSection');
    
    var formData = new FormData();
    formData.append('resume_file', file);
    
    fetch('/api/candidate/resume/upload', {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showToast('简历上传成功！正在解析中...', 'success');
            startPollingResumeStatus(data.resume_id);
        } else {
            showToast(data.error || '上传失败', 'error');
            checkAvailableResume();
        }
    })
    .catch(error => {
        showToast('网络错误，请重试', 'error');
        console.error('Upload resume error:', error);
        checkAvailableResume();
    });
}

function startPollingResumeStatus(resumeId) {
    if (pollInterval) {
        clearInterval(pollInterval);
    }
    
    pollInterval = setInterval(function() {
        fetch('/api/candidate/resume/' + resumeId + '/status')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                var status = data.data ? data.data.status : data.status;
                
                if (status === 'completed') {
                    clearInterval(pollInterval);
                    showToast('简历解析完成！', 'success');
                    checkAvailableResume();
                } else if (status === 'failed' || status === 'error') {
                    clearInterval(pollInterval);
                    showToast('简历解析失败，请重新上传', 'error');
                    checkAvailableResume();
                }
            }
        })
        .catch(error => {
            console.error('Polling error:', error);
        });
    }, 2000);
}

function startInterview() {
    if (!selectedResumeId) {
        showToast('请先选择简历', 'error');
        return;
    }
    
    switchToSection('interviewSection');
    updateStatus('进行中');
    updateProgress();
    
    var chatMessages = document.getElementById('chatMessages');
    chatMessages.innerHTML = '';
    
    addAIMessage('AI正在分析您的简历...', '系统');
    
    fetch('/api/candidate/interview/start', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            resume_id: selectedResumeId
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            currentSessionId = data.session_id;
            currentQuestionNo = data.current_question_no;
            totalQuestions = data.total_questions;
            
            var lastMessage = chatMessages.lastElementChild;
            if (lastMessage) {
                lastMessage.remove();
            }
            
            addAIMessage('你好，根据你的简历，我们开始今天的模拟面试。', '系统');
            addAIMessage(data.question.content, data.question.type);
            scrollToBottom();
            
            startHeartbeat();
        } else {
            showToast(data.error || '开始面试失败', 'error');
            
            if (data.error && data.error.includes('请先上传')) {
                checkAvailableResume();
            }
        }
    })
    .catch(error => {
        showToast('网络错误，请重试', 'error');
        console.error('Start interview error:', error);
    });
}

function sendAnswer() {
    var chatInput = document.getElementById('chatInput');
    var sendBtn = document.getElementById('sendBtn');
    var answer = chatInput.value.trim();
    
    if (!answer || isLoading) {
        return;
    }
    
    isLoading = true;
    sendBtn.disabled = true;
    
    addUserMessage(answer);
    chatInput.value = '';
    chatInput.style.height = 'auto';
    
    var loadingMessageId = addLoadingMessage();
    scrollToBottom();
    
    fetch('/api/candidate/interview/answer', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            session_id: currentSessionId,
            question_no: currentQuestionNo,
            answer: answer
        })
    })
    .then(response => response.json())
    .then(data => {
        removeLoadingMessage(loadingMessageId);
        
        if (data.success) {
            if (data.is_last) {
                updateStatus('已完成');
                showInterviewComplete();
            } else {
                if (data.is_followup) {
                    addAIMessage(data.question.content, '追问');
                } else {
                    currentQuestionNo = data.question_no;
                    updateProgress();
                    addAIMessage(data.question.content, data.question.type);
                }
                scrollToBottom();
            }
        } else {
            showToast(data.error || '提交回答失败', 'error');
        }
    })
    .catch(error => {
        removeLoadingMessage(loadingMessageId);
        showToast('网络错误，请重试', 'error');
        console.error('Submit answer error:', error);
    })
    .finally(() => {
        isLoading = false;
        sendBtn.disabled = false;
        chatInput.focus();
    });
}

function addLoadingMessage() {
    var chatMessages = document.getElementById('chatMessages');
    var loadingId = 'loading-' + Date.now();
    
    var loadingElement = document.createElement('div');
    loadingElement.id = loadingId;
    loadingElement.className = 'message message-assistant';
    loadingElement.innerHTML = `
        <div class="avatar avatar-assistant">🤖</div>
        <div class="message-content-wrapper">
            <div class="message-bubble" style="background: #f0f0ff;">
                <div style="display: flex; align-items: center; gap: 8px;">
                    <span class="loading-dots">
                        <span style="animation: dot 1.4s infinite ease-in-out; animation-delay: 0s;">•</span>
                        <span style="animation: dot 1.4s infinite ease-in-out; animation-delay: 0.2s;">•</span>
                        <span style="animation: dot 1.4s infinite ease-in-out; animation-delay: 0.4s;">•</span>
                    </span>
                    <span style="color: #667eea;">AI面试官正在思考...</span>
                </div>
                <style>
                    @keyframes dot {
                        0%, 80%, 100% { opacity: 0.2; }
                        40% { opacity: 1; }
                    }
                </style>
            </div>
        </div>
    `;
    
    chatMessages.appendChild(loadingElement);
    return loadingId;
}

function removeLoadingMessage(loadingId) {
    var loadingElement = document.getElementById(loadingId);
    if (loadingElement) {
        loadingElement.remove();
    }
}

function addUserMessage(message) {
    var chatMessages = document.getElementById('chatMessages');
    
    var messageElement = document.createElement('div');
    messageElement.className = 'message message-user';
    messageElement.innerHTML = `
        <div class="avatar avatar-user">👤</div>
        <div class="message-content-wrapper">
            <div class="message-bubble">${escapeHtml(message)}</div>
            <div class="message-time">${getCurrentTime()}</div>
        </div>
    `;
    
    chatMessages.appendChild(messageElement);
}

function addAIMessage(message, type) {
    var chatMessages = document.getElementById('chatMessages');
    
    var typeTag = '';
    if (type) {
        var tagClass = type === '追问' ? 'question-type-followup' : 'question-type-tag';
        typeTag = `<span class="${tagClass}">${type}</span>`;
    }
    
    var messageElement = document.createElement('div');
    messageElement.className = 'message message-assistant';
    messageElement.innerHTML = `
        <div class="avatar avatar-assistant">🤖</div>
        <div class="message-content-wrapper">
            ${typeTag}
            <div class="message-bubble">${escapeHtml(message)}</div>
            <div class="message-time">${getCurrentTime()}</div>
        </div>
    `;
    
    chatMessages.appendChild(messageElement);
}

function scrollToBottom() {
    var chatMessages = document.getElementById('chatMessages');
    setTimeout(function() {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }, 100);
}

function showInterviewComplete() {
    var chatMessages = document.getElementById('chatMessages');
    
    var completeElement = document.createElement('div');
    completeElement.className = 'message message-assistant';
    completeElement.innerHTML = `
        <div class="avatar avatar-assistant">🎉</div>
        <div class="message-content-wrapper">
            <div class="message-bubble" style="text-align: center;">
                <div style="font-size: 1.2rem; font-weight: 700; margin-bottom: 10px;">恭喜，本轮模拟面试已完成！</div>
                <div style="color: #666; margin-bottom: 15px;">感谢您的参与，面试记录已保存。</div>
                <div style="background: #f0f0ff; padding: 15px; border-radius: 10px; margin-bottom: 20px;">
                    <div style="font-size: 0.9rem; color: #667eea; font-weight: 600; margin-bottom: 5px;">是否生成评估报告？</div>
                    <button class="btn-primary btn-disabled" style="margin-right: 10px; margin-bottom: 10px;" onclick="showToast('Sprint3.5 即将开放', 'info')">生成评估报告</button>
                    <span style="font-size: 0.85rem; color: #999;">Sprint3.5 即将开放</span>
                </div>
                <div style="margin-top: 20px; display: flex; gap: 15px; justify-content: center;">
                    <button class="btn-primary" onclick="restartInterview()">重新开始</button>
                    <button class="btn-secondary" onclick="window.location.href='/dashboard'">返回首页</button>
                </div>
            </div>
            <div class="message-time">${getCurrentTime()}</div>
        </div>
    `;
    
    chatMessages.appendChild(completeElement);
    scrollToBottom();
    
    document.getElementById('sendBtn').disabled = true;
    document.getElementById('chatInput').disabled = true;
    document.getElementById('chatInput').placeholder = '面试已结束';
}

function getCurrentTime() {
    var now = new Date();
    return now.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' });
}

function escapeHtml(text) {
    var div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function exitInterview() {
    if (!currentSessionId) return;
    
    if (!confirm('确定要退出面试吗？已回答的问题将被保存。')) {
        return;
    }
    
    if (heartbeatInterval) {
        clearInterval(heartbeatInterval);
        heartbeatInterval = null;
    }
    
    fetch('/api/candidate/interview/end', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            session_id: currentSessionId
        })
    })
    .then(response => response.json())
    .then(data => {
        window.location.href = '/dashboard';
    })
    .catch(error => {
        console.error('Exit interview error:', error);
        window.location.href = '/dashboard';
    });
}

function restartInterview() {
    currentSessionId = null;
    currentQuestionNo = 0;
    selectedResumeId = null;
    checkAvailableResume();
}

function switchToSection(sectionId) {
    var sections = ['checkResumeSection', 'resumeInterviewSection', 'resumeListSection', 'noResumeSection', 'uploadingSection', 'interviewSection', 'completeSection'];
    sections.forEach(function(id) {
        var el = document.getElementById(id);
        if (el) {
            el.style.display = (id === sectionId) ? 'block' : 'none';
        }
    });
}

function updateStatus(status) {
    var badge = document.getElementById('interviewStatus');
    badge.textContent = status;
    
    if (status === '进行中') {
        badge.className = 'status-badge status-in_progress';
    } else if (status === '已完成') {
        badge.className = 'status-badge status-completed';
    } else {
        badge.className = 'status-badge status-ready';
    }
}

function updateProgress() {
    document.getElementById('progressInfo').textContent = currentQuestionNo + '/' + totalQuestions;
}

function showLoading(text) {
    document.getElementById('loadingText').textContent = text;
    document.getElementById('loadingOverlay').style.display = 'flex';
}

function hideLoading() {
    document.getElementById('loadingOverlay').style.display = 'none';
}

function showToast(message, type) {
    var toast = document.getElementById('toast');
    toast.textContent = message;
    toast.className = 'toast toast-' + (type || 'info');
    toast.style.display = 'block';
    
    setTimeout(function() {
        toast.style.display = 'none';
    }, 3000);
}
