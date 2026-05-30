// AI招聘咨询系统 - 前端交互脚本

document.addEventListener('DOMContentLoaded', function() {
    initConsult();
});

function initConsult() {
    const consultForm = document.getElementById('consultForm');
    const consultLoading = document.getElementById('consultLoading');
    const consultError = document.getElementById('consultError');
    const consultResult = document.getElementById('consultResult');
    const consultAnswer = document.getElementById('consultAnswer');
    const consultBtn = document.getElementById('consultBtn');
    const consultQuestion = document.getElementById('consultQuestion');
    const consultCharCount = document.getElementById('consultCharCount');

    // 字符计数
    consultQuestion.addEventListener('input', function() {
        consultCharCount.textContent = this.value.length;
    });

    // 表单提交
    if (consultForm) {
        consultForm.addEventListener('submit', async function(e) {
            e.preventDefault();

            const question = consultQuestion.value.trim();

            if (!question) {
                showError(consultError, '请输入您的问题');
                return;
            }

            if (question.length < 5) {
                showError(consultError, '问题内容太短，请输入更详细的问题');
                return;
            }

            hideError(consultError);
            hideResult(consultResult);
            showLoading(consultLoading);
            consultBtn.disabled = true;

            try {
                const response = await fetch('/api/consult/chat', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({ question: question })
                });

                const data = await response.json();

                if (data.success) {
                    consultAnswer.textContent = data.answer;
                    showResult(consultResult);
                } else {
                    showError(consultError, data.error || '请求失败');
                }
            } catch (error) {
                showError(consultError, '网络错误，请稍后重试');
                console.error('Consult error:', error);
            } finally {
                hideLoading(consultLoading);
                consultBtn.disabled = false;
            }
        });
    }
}

function clearConsult() {
    document.getElementById('consultQuestion').value = '';
    document.getElementById('consultCharCount').textContent = '0';
    hideResult(document.getElementById('consultResult'));
    hideError(document.getElementById('consultError'));
}

function fillQuestion(question) {
    document.getElementById('consultQuestion').value = question;
    document.getElementById('consultCharCount').textContent = question.length;
    document.getElementById('consultQuestion').focus();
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
