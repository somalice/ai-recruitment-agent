# AI智能招聘系统

企业级AI招聘平台，支持候选人全流程管理和HR招聘工作流。

## 📋 项目介绍

本系统是重构后的AI智能招聘平台，采用分层架构设计，支持Candidate和HR两种角色的独立业务流程。系统融合了DeepSeek大语言模型、RAG检索增强生成技术和Agent智能体架构，提供专业的AI招聘解决方案。

## 🔄 项目演进说明

- **legacy/** - 旧版本项目（v1.0），保留用于历史参考
- **root** - 当前生产设计版本（重构版本），包含完整的企业级架构

## 🛠️ 技术栈

- **Flask** - Web服务框架
- **RAG** - 检索增强生成技术
- **DeepSeek** - 大语言模型推理
- **Agent** - 智能体架构（Planner/Executor/Memory/Reflector）
- **Embedding** - Sentence Transformers文本向量化
- **SQLite** - 关系型数据库
- **JWT** - 身份认证

## 🏗️ 技术架构

```
┌─────────────────────────────────────────────────────────────┐
│                        API Layer                            │
│  api/auth/      api/candidate/      api/hr/      api/common │
├─────────────────────────────────────────────────────────────┤
│                      Service Layer                          │
│  services/auth/  services/candidate/  services/hr/          │
│  services/resume/  services/workflow/  services/knowledge/  │
├─────────────────────────────────────────────────────────────┤
│                        Agent Layer                          │
│  agents/base_agent.py  agents/*_agent.py                    │
├─────────────────────────────────────────────────────────────┤
│                         Tool Layer                          │
│  tools/database_tool.py  tools/llm_tool.py  tools/*_tool.py│
├─────────────────────────────────────────────────────────────┤
│                       Model Layer                           │
│  models/*.py                                                │
├─────────────────────────────────────────────────────────────┤
│                       Database                              │
│  data/recruitment.db (SQLite) - 首次运行自动创建             │
└─────────────────────────────────────────────────────────────┘
```

## ✨ 功能模块

### 👤 Candidate（候选人）
- **智能咨询** - RAG知识库增强的招聘流程咨询
- **简历解析** - 自动解析简历并生成结构化分析报告
- **AI模拟面试** - 智能生成面试问题，模拟真实面试场景
- **评估报告** - 面试结束后生成详细的评估报告

### 👥 HR（招聘人员）
- **岗位管理** - 创建、编辑、管理招聘岗位
- **人才库** - 查看和管理候选人简历
- **AI岗位匹配** - 基于Embedding的智能候选人匹配
- **面试管理** - 面试邀请发送、状态追踪、面试记录管理

## 📁 项目结构

```
ai-recruitment-agent/
├── app.py                     # Flask应用主入口
├── start_server.py            # 服务器启动脚本
├── start_server.bat           # Windows启动批处理
├── requirements.txt           # Python依赖清单
├── README.md                  # 项目文档
├── .gitignore                 # Git忽略配置
├── .env.example               # 环境变量模板
│
├── api/                       # API接口模块
│   ├── auth/                  # 认证API
│   ├── candidate/             # 候选人API
│   ├── hr/                    # HR API
│   └── common/                # 公共API
│
├── services/                  # 业务逻辑层
│   ├── auth/                  # 认证服务
│   ├── candidate/             # 候选人服务
│   ├── hr/                    # HR服务
│   ├── resume/                # 简历服务
│   ├── workflow/              # 工作流服务
│   ├── knowledge/             # 知识库服务
│   └── common/                # 公共服务
│
├── agents/                    # Agent层
│   ├── base_agent.py          # Agent基类
│   ├── consultation_agent.py  # 咨询Agent
│   ├── evaluation_agent.py    # 评估Agent
│   ├── interview_agent.py     # 面试Agent
│   └── resume_analysis_agent.py  # 简历分析Agent
│
├── tools/                     # 工具层
│   ├── llm_tool.py            # LLM调用封装
│   ├── database_tool.py       # 数据库工具
│   ├── ocr_tool.py            # OCR工具
│   ├── resume_parser_tool.py  # 简历解析工具
│   ├── scoring_tool.py        # 评分工具
│   └── vector_search_tool.py  # 向量检索工具
│
├── models/                    # 数据模型层
│   ├── user.py                # 用户模型
│   ├── candidate.py           # 候选人模型
│   ├── job.py                 # 岗位模型
│   ├── resume.py              # 简历模型
│   ├── interview.py           # 面试模型
│   ├── interview_invitation.py # 面试邀请模型
│   └── evaluation_report.py   # 评估报告模型
│
├── workflow/                  # 工作流引擎
│   ├── state_machine.py       # 状态机
│   ├── states.py              # 状态定义
│   └── transitions.py         # 状态转换
│
├── templates/                 # 前端页面
│   ├── login.html             # 候选人登录
│   ├── dashboard.html         # 候选人仪表盘
│   ├── resume.html            # 简历上传
│   ├── interview.html         # AI模拟面试
│   ├── hr_login.html          # HR登录
│   ├── hr_dashboard.html      # HR仪表盘
│   ├── hr_jobs.html           # 岗位管理
│   └── hr_interview.html      # 面试管理
│
├── static/                    # 静态资源
│   ├── style.css              # 全局样式
│   ├── resume.css             # 简历页面样式
│   ├── consult.css            # 咨询页面样式
│   └── *.js                   # 前端脚本
│
├── prompts/                   # Prompt模板
│   ├── resume_parser.txt      # 简历解析Prompt
│   ├── interview_generator.txt # 面试问题生成Prompt
│   ├── evaluation.txt         # 评估Prompt
│   └── consultation.txt       # 咨询Prompt
│
├── knowledge/                 # RAG知识库
│   └── recruit_knowledge.txt  # 招聘知识库
│
├── config/                    # 配置文件
│   └── database.py            # 数据库配置
│
├── middleware/                # 中间件
│   └── auth_middleware.py     # 认证中间件
│
├── core/                      # 核心模块
│   ├── logger.py              # 日志系统
│   ├── memory.py              # 记忆模块
│   └── reflect.py             # 反思模块
│
└── legacy/                    # 旧版本项目
    └── old_project/           # v1.0版本代码
```

## 🚀 运行方式

### 环境要求
- Python 3.10+

### 安装依赖

```bash
# 克隆项目
git clone https://github.com/somalice/ai-recruitment-agent.git
cd ai-recruitment-agent

# 创建虚拟环境
python -m venv venv
venv\Scripts\activate     # Windows
source venv/bin/activate  # Linux/Mac

# 安装依赖
pip install -r requirements.txt
```

### 配置环境变量

```bash
# 复制环境变量模板
copy .env.example .env    # Windows
cp .env.example .env      # Linux/Mac

# 编辑.env文件，填入DEEPSEEK_API_KEY等配置
```

**配置说明：**
```
DEEPSEEK_API_KEY=your_deepseek_api_key
SECRET_KEY=your_secret_key
DATABASE_URL=sqlite:///data/recruitment.db
```

### 启动项目

```bash
# 启动服务
python app.py
```

**首次运行说明：**
- 数据库文件 `data/recruitment.db` 将在首次运行时自动创建
- 默认管理员账号：admin / admin

访问 `http://localhost:5000` 即可使用系统。

## 🔐 安全说明

- API密钥通过环境变量管理，不硬编码在代码中
- `.env` 文件已加入 `.gitignore`，不会提交到版本控制
- 生产环境建议使用HTTPS加密传输

## 📄 许可证

MIT License