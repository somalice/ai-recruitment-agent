document.addEventListener('DOMContentLoaded', function() {
    initNavigation();
    initChat();
    initResume();
});

function initNavigation() {
    const navLinks = document.querySelectorAll('.nav-link');
    const sections = document.querySelectorAll('section[id]');

    window.addEventListener('scroll', () => {
        let current = '';
        sections.forEach(section => {
            const sectionTop = section.offsetTop;
            const sectionHeight = section.clientHeight;
            if (scrollY >= sectionTop - 200) {
                current = section.getAttribute('id');
            }
        });

        navLinks.forEach(link => {
            link.classList.remove('active');
            if (link.getAttribute('href') === '#' + current) {
                link.classList.add('active');
            }
        });
    });
}

function showToast(message, type = 'info') {
    const container = document.getElementById('toastContainer');
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;

    const icons = {
        success: '✅',
        error: '❌',
        info: 'ℹ️'
    };

    toast.innerHTML = `
        <span class="toast-icon">${icons[type]}</span>
        <span class="toast-message">${message}</span>
    `;

    container.appendChild(toast);

    setTimeout(() => {
        toast.classList.add('hiding');
        setTimeout(() => {
            toast.remove();
        }, 300);
    }, 3000);
}

function initChat() {
    const chatForm = document.getElementById('chatForm');
    const chatLoading = document.getElementById('chatLoading');
    const chatError = document.getElementById('chatError');
    const chatResult = document.getElementById('chatResult');
    const chatAnswer = document.getElementById('chatAnswer');
    const chatBtn = document.getElementById('chatBtn');
    const chatQuestion = document.getElementById('chatQuestion');
    const chatCharCount = document.getElementById('chatCharCount');

    chatQuestion.addEventListener('input', function() {
        chatCharCount.textContent = this.value.length;
    });

    if (chatForm) {
        chatForm.addEventListener('submit', async function(e) {
            e.preventDefault();

            const question = chatQuestion.value.trim();

            if (!question) {
                showError(chatError, '请输入您的问题');
                showToast('请输入您的问题', 'error');
                return;
            }

            if (question.length < 5) {
                showError(chatError, '问题内容太短，请输入更详细的问题');
                showToast('问题内容太短', 'error');
                return;
            }

            hideError(chatError);
            hideResult(chatResult);
            showLoading(chatLoading);
            chatBtn.disabled = true;

            try {
                const response = await fetch('/api/chat', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({ question: question })
                });

                const data = await response.json();

                if (data.success) {
                    chatAnswer.textContent = data.answer;
                    showResult(chatResult);
                    showToast('问题已回答', 'success');
                } else {
                    showError(chatError, data.error || '请求失败');
                    showToast(data.error || '请求失败', 'error');
                }
            } catch (error) {
                showError(chatError, '网络错误，请稍后重试');
                showToast('网络错误，请稍后重试', 'error');
                console.error('Chat error:', error);
            } finally {
                hideLoading(chatLoading);
                chatBtn.disabled = false;
            }
        });
    }
}

function initResume() {
    const resumeForm = document.getElementById('resumeForm');
    const resumeLoading = document.getElementById('resumeLoading');
    const resumeError = document.getElementById('resumeError');
    const resumeResult = document.getElementById('resumeResult');
    const resumeBtn = document.getElementById('resumeBtn');
    const targetPosition = document.getElementById('targetPosition');
    const resumeContent = document.getElementById('resumeContent');
    const resumeCharCount = document.getElementById('resumeCharCount');

    resumeContent.addEventListener('input', function() {
        resumeCharCount.textContent = this.value.length;
    });

    if (resumeForm) {
        resumeForm.addEventListener('submit', async function(e) {
            e.preventDefault();

            const position = targetPosition.value.trim();
            const resume = resumeContent.value.trim();

            if (!position) {
                showError(resumeError, '请输入目标岗位');
                showToast('请输入目标岗位', 'error');
                targetPosition.focus();
                return;
            }

            if (!resume) {
                showError(resumeError, '请输入简历内容');
                showToast('请输入简历内容', 'error');
                resumeContent.focus();
                return;
            }

            if (resume.length < 50) {
                showError(resumeError, '简历内容过短，请提供更详细的简历信息');
                showToast('简历内容过短', 'error');
                return;
            }

            hideError(resumeError);
            hideResult(resumeResult);
            showLoading(resumeLoading);
            resumeBtn.disabled = true;

            try {
                const response = await fetch('/api/resume/analyze', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({
                        resume_content: resume,
                        target_position: position
                    })
                });

                const data = await response.json();

                if (data.success) {
                    displayResumeResult(data);
                    showResult(resumeResult);
                    showToast('简历分析完成', 'success');
                } else {
                    showError(resumeError, data.error || '请求失败');
                    showToast(data.error || '请求失败', 'error');
                }
            } catch (error) {
                showError(resumeError, '网络错误，请稍后重试');
                showToast('网络错误，请稍后重试', 'error');
                console.error('Resume error:', error);
            } finally {
                hideLoading(resumeLoading);
                resumeBtn.disabled = false;
            }
        });
    }
}

function displayResumeResult(data) {
    document.getElementById('scoreValue').textContent = data.score;

    const skillsContainer = document.getElementById('matchedSkills');
    skillsContainer.innerHTML = '';
    if (data.matched_skills && data.matched_skills.length > 0) {
        data.matched_skills.forEach(skill => {
            const tag = document.createElement('span');
            tag.className = 'skill-tag';
            tag.textContent = skill;
            skillsContainer.appendChild(tag);
        });
    } else {
        skillsContainer.innerHTML = '<span style="color: #999;">暂无匹配技能</span>';
    }

    const advantagesContainer = document.getElementById('advantages');
    advantagesContainer.innerHTML = '';
    if (data.advantages && data.advantages.length > 0) {
        data.advantages.forEach(advantage => {
            const li = document.createElement('li');
            li.textContent = advantage;
            advantagesContainer.appendChild(li);
        });
    } else {
        advantagesContainer.innerHTML = '<li style="color: #999;">暂无</li>';
    }

    const disadvantagesContainer = document.getElementById('disadvantages');
    disadvantagesContainer.innerHTML = '';
    if (data.disadvantages && data.disadvantages.length > 0) {
        data.disadvantages.forEach(disadvantage => {
            const li = document.createElement('li');
            li.textContent = disadvantage;
            disadvantagesContainer.appendChild(li);
        });
    } else {
        disadvantagesContainer.innerHTML = '<li style="color: #999;">暂无</li>';
    }

    const recommendationEl = document.getElementById('recommendation');
    recommendationEl.textContent = data.recommendation || '暂无';

    if (data.recommendation === '推荐面试') {
        recommendationEl.style.borderColor = '#48bb78';
        recommendationEl.style.background = '#f0fff4';
    } else if (data.recommendation === '不推荐面试') {
        recommendationEl.style.borderColor = '#f56565';
        recommendationEl.style.background = '#fff5f5';
    } else {
        recommendationEl.style.borderColor = '#ecc94b';
        recommendationEl.style.background = '#fffff0';
    }
}

function clearChat() {
    document.getElementById('chatQuestion').value = '';
    document.getElementById('chatCharCount').textContent = '0';
    hideResult(document.getElementById('chatResult'));
    hideError(document.getElementById('chatError'));
    showToast('已清空咨询内容', 'info');
}

function clearResume() {
    document.getElementById('targetPosition').value = '';
    document.getElementById('resumeContent').value = '';
    document.getElementById('resumeCharCount').textContent = '0';
    hideResult(document.getElementById('resumeResult'));
    hideError(document.getElementById('resumeError'));
    showToast('已清空简历内容', 'info');
}

function showLoading(element) {
    element.classList.add('active');
}

function hideLoading(element) {
    element.classList.remove('active');
}

function showError(element, message) {
    element.textContent = message;
    element.classList.add('active');
}

function hideError(element) {
    element.classList.remove('active');
}

function showResult(element) {
    element.classList.add('active');
}

function hideResult(element) {
    element.classList.remove('active');
}
