# AI智能招聘系统

一个基于大语言模型与RAG技术的智能招聘系统，支持简历解析、岗位匹配分析与智能招聘咨询。

## 📋 项目简介

本系统融合了DeepSeek大语言模型与RAG检索增强生成技术，提供专业的AI招聘咨询和简历筛选服务。系统通过向量数据库实现精准的知识检索，结合大模型的推理能力，为招聘场景提供智能化的解决方案。

## ✨ 核心功能模块

### 🔍 简历上传与解析
- 支持文本格式简历内容输入
- 自动解析候选人关键信息
- 结构化提取技能、工作经历等数据

### 📊 AI简历评分与匹配分析
- 多维度简历评分体系（0-100分）
- 岗位技能匹配度分析
- 优势与不足智能识别
- 录用建议生成

### 🎯 招聘岗位智能匹配
- 基于简历内容的岗位推荐
- 技能标签自动提取
- 候选人与岗位双向匹配度评估

### 💬 智能招聘咨询对话
- RAG知识库增强的智能问答
- 覆盖招聘流程、面试技巧等问题
- 基于专业知识库的准确回答

### 🔮 RAG知识库增强问答
- FAISS向量数据库支持
- HuggingFace Embedding模型
- 语义相似度检索
- 上下文增强生成

### 🤖 DeepSeek大模型推理
- DeepSeek-Chat模型驱动
- 自然语言理解与生成
- 专业的招聘领域知识输出

## 🛠️ 技术栈

### 后端框架
- **Flask** - 轻量级Web服务框架
- **Python** - 核心开发语言

### AI能力层
- **DeepSeek API** - 大语言模型推理
- **LangChain** - AI应用开发框架
- **RAG** - 检索增强生成技术

### 向量与检索
- **FAISS** - 高效向量相似度检索
- **Sentence Transformers** - 文本向量化
- **HuggingFace Transformers** - 模型支持

### 前端技术
- **HTML5** - 页面结构
- **CSS3** - 样式设计与响应式布局
- **JavaScript** - 前端交互逻辑
- **Fetch API** - 异步数据请求

## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────┐
│                      前端层                              │
│   ┌─────────────┐  ┌─────────────┐  ┌─────────────┐   │
│   │   简历筛选   │  │   招聘咨询   │  │   首页导航   │   │
│   └──────┬──────┘  └──────┬──────┘  └──────┬──────┘   │
└──────────┼────────────────┼────────────────┼───────────┘
           │                │                │
           └────────────────┼────────────────┘
                            │ HTTP Request
                            ▼
┌─────────────────────────────────────────────────────────┐
│                      API层                              │
│   ┌─────────────┐  ┌─────────────┐                      │
│   │ /api/resume │  │ /api/chat  │                      │
│   └──────┬──────┘  └──────┬──────┘                      │
└──────────┼────────────────┼────────────────────────────┘
           │                │
           ▼                ▼
┌──────────────────┐  ┌─────────────────────────────────┐
│   Resume Service │  │      RAG Service               │
│                  │  │  ┌─────────────────────────┐   │
│  - 简历解析      │  │  │  FAISS Vector Store    │   │
│  - 评分算法      │  │  │  ┌───────────────────┐ │   │
│  - 匹配分析      │  │  │  │ Embedding Models  │ │   │
│                  │  │  │  └───────────────────┘ │   │
└──────────────────┘  │  └─────────────────────────┘   │
                      └─────────────┬───────────────────┘
                                    │
                                    ▼
                      ┌─────────────────────────┐
                      │    DeepSeek Service     │
                      │                         │
                      │  - LLM Inference       │
                      │  - Response Generation │
                      └─────────────────────────┘
```

### 架构层级说明

**前端层（Presentation Layer）**
- 静态HTML页面，响应式设计
- CSS样式统一管理
- JavaScript处理用户交互与API调用

**API层（API Layer）**
- Flask Blueprint模块化路由
- RESTful API接口设计
- 请求参数验证与响应格式化

**服务层（Service Layer）**
- Resume Service：简历解析与评分服务
- RAG Service：知识库检索服务
- DeepSeek Service：大模型推理服务

**数据层（Data Layer）**
- FAISS向量数据库存储
- 知识库文本文件
- 简历样本数据

## 🔌 API接口说明

### 简历分析接口

**端点**：`POST /api/resume/analyze`

**请求参数**：
```json
{
    "resume_content": "候选人简历内容...",
    "target_position": "目标岗位名称"
}
```

**响应示例**：
```json
{
    "success": true,
    "score": 85,
    "matched_skills": ["Python", "Flask", "MySQL"],
    "advantages": ["技术栈匹配度高", "项目经验丰富"],
    "disadvantages": ["缺少云服务经验"],
    "recommendation": "推荐面试"
}
```

### 招聘咨询接口

**端点**：`POST /api/chat`

**请求参数**：
```json
{
    "question": "如何面试Python开发工程师？"
}
```

**响应示例**：
```json
{
    "success": true,
    "answer": "面试Python工程师时，建议从以下几个方面...",
    "has_context": true
}
```

### 页面路由

| 路由 | 方法 | 说明 |
|------|------|------|
| `/` | GET | 系统首页 |
| `/health` | GET | 健康检查接口 |

## 📦 项目结构

```
ai-recruitment-agent/
├── app.py                     # Flask应用主入口
├── requirements.txt           # Python依赖清单
├── .env.example              # 环境变量模板
├── .gitignore                # Git忽略配置
├── README.md                 # 项目文档
│
├── api/                      # API接口模块
│   ├── chat_api.py          # 招聘咨询API
│   └── resume_api.py        # 简历分析API
│
├── services/                 # 业务逻辑层
│   ├── deepseek_service.py  # DeepSeek服务
│   ├── rag_service.py       # RAG服务
│   └── resume_service.py    # 简历服务
│
├── knowledge/               # RAG知识库
│   └── recruit_knowledge.txt
│
├── resumes/                  # 简历样例
│   └── demo_resume.txt
│
├── templates/               # 前端页面
│   └── index.html
│
└── static/                  # 静态资源
    ├── style.css           # 样式文件
    └── main.js             # 脚本文件
```

## 🚀 快速开始

### 环境要求
- Python 3.10+
- DeepSeek API Key

### 安装步骤

```bash
# 克隆项目
git clone <repository-url>
cd ai-recruitment-agent

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑.env文件，填入DEEPSEEK_API_KEY

# 启动服务
python app.py
```

访问 `http://localhost:5000` 即可使用系统。

## 📈 可扩展性说明

本系统采用模块化架构设计，具备良好的可扩展性：

### 模型扩展
- ✅ 支持切换不同大模型（OpenAI、DeepSeek、本地LLM）
- ✅ 可集成更多Embedding模型
- ✅ 支持模型微调与定制

### 功能扩展
- ✅ 可扩展更多岗位分析模型
- ✅ 支持PDF、Word等格式简历解析
- ✅ 可增加面试评估、技能测评等模块

### 数据扩展
- ✅ 可接入MySQL、PostgreSQL等关系型数据库
- ✅ 可集成MongoDB等文档数据库
- ✅ 支持ElasticSearch全文检索

### 架构扩展
- ✅ 可拆分微服务架构
- ✅ 支持Docker容器化部署
- ✅ 可接入Kubernetes集群
- ✅ 支持云原生部署方案

## 🔐 安全说明

- API密钥通过环境变量管理，不硬编码在代码中
- `.env`文件已加入`.gitignore`，不会提交到版本控制
- 生产环境建议使用HTTPS加密传输
- 敏感数据处理遵循最小权限原则

## 📄 许可证

MIT License

## 🙏 致谢

- [DeepSeek](https://platform.deepseek.com/) - 大语言模型支持
- [LangChain](https://www.langchain.com/) - AI应用开发框架
- [FAISS](https://github.com/facebookresearch/faiss) - 向量数据库
- [HuggingFace](https://huggingface.co/) - 模型与工具支持
