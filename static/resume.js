// AI简历智能筛选系统 - 前端交互脚本

document.addEventListener('DOMContentLoaded', function() {
    // 获取DOM元素
    const form = document.getElementById('resumeForm');
    const fileInput = document.getElementById('resumeFile');
    const targetPositionInput = document.getElementById('targetPosition');
    const btnAnalyze = document.getElementById('btnAnalyze');
    const fileUploadArea = document.getElementById('fileUploadArea');
    const fileUploadContent = document.getElementById('fileUploadContent');
    const fileInfo = document.getElementById('fileInfo');
    const fileName = document.getElementById('fileName');
    const btnRemove = document.getElementById('btnRemove');
    const loadingSection = document.getElementById('loadingSection');
    const loadingProgress = document.getElementById('loadingProgress');
    const resultSection = document.getElementById('resultSection');
    const errorSection = document.getElementById('errorSection');
    const errorMessage = document.getElementById('errorMessage');
    const btnRetry = document.getElementById('btnRetry');

    // 状态管理
    let selectedFile = null;

    // 初始化
    init();

    function init() {
        // 绑定事件
        bindEvents();
        // 初始化拖拽上传
        initDragDrop();
    }

    function bindEvents() {
        // 岗位建议点击
        document.querySelectorAll('.suggestion-tag').forEach(tag => {
            tag.addEventListener('click', function() {
                targetPositionInput.value = this.dataset.position;
                validateForm();
            });
        });

        // 文件选择
        fileInput.addEventListener('change', handleFileSelect);

        // 移除文件按钮
        btnRemove.addEventListener('click', removeFile);

        // 表单提交
        form.addEventListener('submit', handleSubmit);

        // 重试按钮
        btnRetry.addEventListener('click', function() {
            errorSection.style.display = 'none';
            form.style.display = 'block';
        });

        // 监听输入变化
        targetPositionInput.addEventListener('input', validateForm);
    }

    function initDragDrop() {
        // 拖拽进入
        fileUploadArea.addEventListener('dragover', function(e) {
            e.preventDefault();
            this.classList.add('dragover');
        });

        // 拖拽离开
        fileUploadArea.addEventListener('dragleave', function(e) {
            e.preventDefault();
            this.classList.remove('dragover');
        });

        // 拖拽放下
        fileUploadArea.addEventListener('drop', function(e) {
            e.preventDefault();
            this.classList.remove('dragover');

            const files = e.dataTransfer.files;
            if (files.length > 0) {
                handleFile(files[0]);
            }
        });
    }

    function handleFileSelect(e) {
        const files = e.target.files;
        if (files.length > 0) {
            handleFile(files[0]);
        }
    }

    function handleFile(file) {
        // 验证文件类型
        const allowedExtensions = ['.pdf', '.docx', '.doc'];

        const fileExtension = '.' + file.name.split('.').pop().toLowerCase();

        if (!allowedExtensions.includes(fileExtension)) {
            showError('不支持的文件格式，请上传 PDF 或 DOCX 文件');
            return;
        }

        // 验证文件大小（5MB）
        if (file.size > 5 * 1024 * 1024) {
            showError('文件大小超过 5MB 限制');
            return;
        }

        selectedFile = file;

        // 显示文件信息
        fileUploadContent.style.display = 'none';
        fileInfo.style.display = 'flex';
        fileName.textContent = file.name;

        validateForm();
    }

    function removeFile() {
        selectedFile = null;
        fileInput.value = '';
        fileUploadContent.style.display = 'block';
        fileInfo.style.display = 'none';
        validateForm();
    }

    function validateForm() {
        const hasPosition = targetPositionInput.value.trim().length > 0;
        const hasFile = selectedFile !== null;

        btnAnalyze.disabled = !(hasPosition && hasFile);
    }

    async function handleSubmit(e) {
        e.preventDefault();

        if (!selectedFile) {
            showError('请上传简历文件');
            return;
        }

        const targetPosition = targetPositionInput.value.trim();
        if (!targetPosition) {
            showError('请输入目标岗位');
            return;
        }

        // 显示加载状态
        showLoading();

        try {
            const formData = new FormData();
            formData.append('resume_file', selectedFile);
            formData.append('target_position', targetPosition);

            // 更新进度
            updateProgress('正在上传文件...');

            const response = await fetch('/api/resume/analyze', {
                method: 'POST',
                body: formData
            });

            const result = await response.json();

            if (result.success) {
                updateProgress('分析完成！');
                setTimeout(() => {
                    hideLoading();
                    displayResults(result);
                }, 500);
            } else {
                throw new Error(result.error || '分析失败');
            }

        } catch (error) {
            hideLoading();
            showError(error.message || '网络请求失败，请重试');
        }
    }

    function showLoading() {
        form.style.display = 'none';
        resultSection.style.display = 'none';
        errorSection.style.display = 'none';
        loadingSection.style.display = 'block';
    }

    function hideLoading() {
        loadingSection.style.display = 'none';
    }

    function updateProgress(message) {
        loadingProgress.textContent = message;
    }

    function displayResults(result) {
        form.style.display = 'none';
        errorSection.style.display = 'none';
        resultSection.style.display = 'block';

        // 填充候选人信息
        const candidate = result.candidate || {};
        const analysis = result.analysis || {};

        // 基本信息
        document.getElementById('candidateName').textContent = candidate.name || '未识别';
        document.getElementById('candidateWorkYears').textContent = `工作年限：${candidate.work_years || 0}年`;
        document.getElementById('candidatePhone').textContent = candidate.phone ? `电话：${candidate.phone}` : '';
        document.getElementById('candidateEmail').textContent = candidate.email ? `邮箱：${candidate.email}` : '';

        // 评分
        const score = analysis.score || 0;
        animateScore(score);
        updateRecommendationBadge(analysis.recommendation);

        // 技能标签
        const skillsTags = document.getElementById('skillsTags');
        skillsTags.innerHTML = '';
        const skills = analysis.matched_skills || candidate.skills || [];
        skills.slice(0, 8).forEach(skill => {
            const tag = document.createElement('span');
            tag.className = 'skill-tag';
            tag.textContent = skill;
            skillsTags.appendChild(tag);
        });

        // 教育经历
        if (candidate.education) {
            document.getElementById('educationSection').style.display = 'block';
            document.getElementById('educationText').textContent = candidate.education;
        } else {
            document.getElementById('educationSection').style.display = 'none';
        }

        // 评估详情
        document.getElementById('skillMatch').textContent = analysis.skill_match || '暂无评估';
        document.getElementById('projectMatch').textContent = analysis.project_match || '暂无评估';
        document.getElementById('experienceMatch').textContent = analysis.experience_match || '暂无评估';
        document.getElementById('educationMatch').textContent = analysis.education_match || '暂无评估';

        // 优势
        const advantagesList = document.getElementById('advantagesList');
        advantagesList.innerHTML = '';
        (analysis.advantages || []).forEach(item => {
            const li = document.createElement('li');
            li.textContent = item;
            advantagesList.appendChild(li);
        });

        // 不足
        const disadvantagesList = document.getElementById('disadvantagesList');
        disadvantagesList.innerHTML = '';
        (analysis.disadvantages || []).forEach(item => {
            const li = document.createElement('li');
            li.textContent = item;
            disadvantagesList.appendChild(li);
        });

        // 风险点
        const riskPointsList = document.getElementById('riskPointsList');
        riskPointsList.innerHTML = '';
        (analysis.risk_points || []).forEach(item => {
            const li = document.createElement('li');
            li.textContent = item;
            riskPointsList.appendChild(li);
        });

        // 综合评价
        if (analysis.overall_summary) {
            document.getElementById('summaryCard').style.display = 'block';
            document.getElementById('summaryText').textContent = analysis.overall_summary;
        } else {
            document.getElementById('summaryCard').style.display = 'none';
        }

        // 面试问题
        const questionsList = document.getElementById('interviewQuestionsList');
        questionsList.innerHTML = '';
        (analysis.interview_questions || []).forEach(question => {
            const li = document.createElement('li');
            li.textContent = question;
            questionsList.appendChild(li);
        });
    }

    function animateScore(targetScore) {
        const scoreValue = document.getElementById('scoreValue');
        let currentScore = 0;
        const duration = 1500;
        const steps = 60;
        const increment = targetScore / steps;
        const interval = duration / steps;

        const timer = setInterval(() => {
            currentScore += increment;
            if (currentScore >= targetScore) {
                currentScore = targetScore;
                clearInterval(timer);
            }
            scoreValue.textContent = Math.round(currentScore);
        }, interval);
    }

    function updateRecommendationBadge(recommendation) {
        const badge = document.getElementById('recommendationBadge');
        badge.textContent = recommendation || '评估中';

        badge.className = 'recommendation-badge';

        if (recommendation === '推荐面试') {
            badge.classList.add('excellent');
        } else if (recommendation === '建议进一步评估') {
            badge.classList.add('average');
        } else if (recommendation === '不推荐面试') {
            badge.classList.add('poor');
        } else {
            badge.classList.add('average');
        }
    }

    function showError(message) {
        form.style.display = 'block';
        loadingSection.style.display = 'none';
        resultSection.style.display = 'none';
        errorSection.style.display = 'block';
        errorMessage.textContent = message;
    }
});
