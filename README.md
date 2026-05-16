# AI 智能招聘系统

一个基于 Flask 和 DeepSeek 大语言模型的智能招聘系统，提供 AI 招聘咨询和简历筛选功能。

## 项目介绍

本项目是一个 AI 招聘系统，集成了以下核心功能：

- **AI 招聘咨询**：基于 RAG 知识库的智能问答系统，可以回答招聘流程、面试技巧、简历撰写等问题
- **AI 简历筛选**：对候选人简历进行深度分析，提供评分、优势劣势分析及录用建议

## 技术栈

### 后端
- **Python 3.10+**
- **Flask 2.3.3** - 轻量级 Web 框架
- **LangChain** - AI 应用开发框架
- **DeepSeek API** - 大语言模型支持

### AI 能力
- **RAG（检索增强生成）** - 结合知识库提供准确回答
- **FAISS 向量数据库** - 高效相似度检索
- **HuggingFace Embeddings** - 文本向量化

### 前端
- **原生 HTML5 + CSS3 + JavaScript** - 无框架依赖，易于理解
- **响应式设计** - 适配各种屏幕尺寸

## 功能模块

### 模块一：AI 招聘咨询
- 输入招聘相关问题
- 基于 RAG 知识库检索相关内容
- DeepSeek AI 生成专业回答

### 模块二：AI 简历筛选
- 输入目标岗位和简历内容
- AI 智能分析简历与岗位匹配度
- 输出综合评分（0-100）
- 列出匹配技能、优势、不足
- 给出录用建议

## 项目结构

```
ai-recruitment-agent/
├── app.py                  # Flask 主程序入口
├── requirements.txt        # Python 依赖列表
├── README.md              # 项目文档
├── .env.example           # 环境变量模板
├── .gitignore             # Git 忽略配置
│
├── api/                    # API 接口层
│   ├── chat_api.py        # AI 招聘咨询接口
│   └── resume_api.py      # AI 简历筛选接口
│
├── services/              # 业务逻辑层
│   ├── deepseek_service.py  # DeepSeek AI 服务
│   ├── rag_service.py       # RAG 知识库服务
│   └── resume_service.py    # 简历分析服务
│
├── knowledge/             # RAG 知识库
│   └── recruit_knowledge.txt
│
├── resumes/               # 简历样例
│   └── demo_resume.txt
│
├── templates/             # 前端页面
│   └── index.html
│
└── static/                # 静态资源
    ├── style.css          # 样式文件
    └── main.js            # JavaScript 文件
```

## 安装教程

### 1. 克隆项目
```bash
git clone <your-repo-url>
cd ai-recruitment-agent
```

### 2. 创建虚拟环境（推荐）
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 3. 安装依赖
```bash
pip install -r requirements.txt
```

### 4. 配置环境变量

创建 `.env` 文件，添加以下内容：

```env
# DeepSeek API 密钥
DEEPSEEK_API_KEY=your_api_key_here

# Flask 调试模式
FLASK_DEBUG=True
```

> **注意**：请访问 [DeepSeek API 平台](https://platform.deepseek.com/) 获取 API 密钥

### 5. 启动服务

```bash
python app.py
```

服务启动后，访问 http://localhost:5000

## 启动方式

### 开发模式
```bash
python app.py
```
访问 http://localhost:5000

### 生产模式（推荐使用 Gunicorn）
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

## API 接口说明

### AI 招聘咨询

**接口地址**：`POST /api/chat`

**请求参数**：
```json
{
    "question": "如何面试 Python 开发工程师？"
}
```

**响应示例**：
```json
{
    "success": true,
    "answer": "面试 Python 开发工程师时，建议从以下几个方面...",
    "has_context": true
}
```

### AI 简历筛选

**接口地址**：`POST /api/resume/analyze`

**请求参数**：
```json
{
    "resume_content": "张三\n3年 Python 开发经验\n熟悉 Flask、Django...",
    "target_position": "Python 后端开发工程师"
}
```

**响应示例**：
```json
{
    "success": true,
    "score": 85,
    "matched_skills": ["Python", "Flask", "Django", "MySQL"],
    "advantages": ["核心技能匹配度高", "项目经验丰富"],
    "disadvantages": ["缺少云计算经验"],
    "recommendation": "推荐面试"
}
```

### 健康检查

**接口地址**：`GET /health`

**响应示例**：
```json
{
    "status": "healthy",
    "service": "AI智能招聘系统",
    "version": "1.0.0",
    "timestamp": "2024-01-01T12:00:00"
}
```

## 页面展示

### 首页
- 统一的导航栏
- Hero 区域展示系统功能
- 两个主要功能模块卡片
- 关于系统说明
- 页脚信息

### AI 招聘咨询
- 问题输入框（支持 500 字符）
- 发送和清空按钮
- 加载动画
- AI 回答展示区

### AI 简历筛选
- 目标岗位输入框
- 简历内容文本框（支持 5000 字符）
- 字符计数
- 分析和清空按钮
- 综合评分展示
- 匹配技能标签
- 优势列表
- 不足列表
- 推荐建议

## 项目亮点

1. **代码质量**：代码结构清晰，注释详细
2. **无复杂依赖**：前端使用原生 HTML/CSS/JS，无框架学习成本
3. **RAG 知识库**：结合自有知识库，提供准确的招聘领域回答
4. **多岗位支持**：支持 Python、AI、数据分析等多种岗位的简历分析
5. **完善的错误处理**：前后端都有完善的错误提示和异常处理
6. **响应式设计**：自适应桌面和移动设备

## 注意事项

### 安全问题

1. **API 密钥保护**：
   - 不要将 `.env` 文件提交到 GitHub
   - API 密钥仅在本地环境使用
   - 生产环境建议使用环境变量

2. **敏感信息**：
   - 简历内容可能包含敏感个人信息
   - 请勿在公网环境下暴露服务
   - 建议使用 HTTPS

### 文件上传限制

以下文件不应该上传到 GitHub：
- `.env` - 包含 API 密钥
- `__pycache__/` - Python 缓存
- `.pyc` 文件 - 编译的 Python 文件
- `venv/` 或 `env/` - 虚拟环境
- `.gitignore` 中指定的其他文件

## 开发记录

- **第一阶段**：初始化 Flask 项目
- **第二阶段**：实现 AI 招聘咨询接口
- **第三阶段**：实现 AI 简历筛选接口
- **第四阶段**：开发简单前端页面
- **第五阶段**：项目整合与优化

## 许可证

MIT License

## 联系方式

如有问题，欢迎提交 Issue 或 Pull Request。
