#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简历解析工具（稳定性修复版 Sprint 3.3.4）

架构（四层）：
  OCR
    ↓
  Rule Parser（规则优先，禁止被LLM覆盖）
    ↓
  LLM Enhancement（仅补充为空字段）
    ↓
  Validation（一致性校验）

开发原则：
  - Rule First: 所有字段优先使用规则解析
  - LLM Second: LLM只能补充空字段，不能修改已有字段
  - Never Rewrite Existing Data: 规则已解析的字段禁止被LLM覆盖
"""

import re
import json
from datetime import datetime
from core.tool_registry import BaseTool, tool_registry


class ResumeParserTool(BaseTool):
    """简历解析工具 - Rule Parser + LLM Enhancement + Validation"""

    name = "resume_parser"
    description = "从简历文本中通过规则解析提取姓名、电话、邮箱、技能、工作经历、项目经历等关键信息"

    input_schema = {
        'raw_text': {'type': 'string', 'required': True, 'description': '简历原始文本'}
    }

    output_schema = {
        'name': {'type': 'string', 'description': '姓名'},
        'phone': {'type': 'string', 'description': '手机号'},
        'email': {'type': 'string', 'description': '邮箱'},
        'work_years': {'type': 'integer', 'description': '工作年限'},
        'skills': {'type': 'array', 'description': '技能列表'},
        'work_experience': {'type': 'array', 'description': '工作经历(公司/岗位/时间/职责/置信度)'},
        'projects': {'type': 'array', 'description': '项目经历(名称/简介/技术栈/职责/成果/置信度)'},
        'education': {'type': 'string', 'description': '教育经历'},
        'certificates': {'type': 'array', 'description': '证书列表'},
        'self_evaluation': {'type': 'string', 'description': '自我评价'},
        'structured_resume': {'type': 'object', 'description': '结构化简历JSON(供AI分析使用)'},
        'raw_text': {'type': 'string', 'description': '原始文本'},
        'parse_log': {'type': 'array', 'description': '解析日志'}
    }

    # ================================================================
    # 章节关键词映射（规则解析）
    # ================================================================
    SECTION_PATTERNS = {
        'basic_info': [
            r'基本信息', r'个人信息', r'Profile', r'Personal Info',
            r'联系方式', r'Contact', r'通讯地址'
        ],
        'contact': [
            r'联系方式', r'Contact', r'通讯地址', r'手机', r'电话', r'邮箱'
        ],
        'education': [
            r'教育背景', r'教育经历', r'学历', r'教育$',
            r'Education', r'EDUCATION', r'Academic', r'毕业院校', r'学校'
        ],
        'work_experience': [
            r'工作经历', r'工作经验', r'工作背景', r'职业经历',
            r'实习经历', r'Internship', r'Work Experience',
            r'WORK EXPERIENCE', r'Employment', r'Career History', r'EXPERIENCE'
        ],
        'projects': [
            r'项目经历', r'项目经验', r'项目背景', r'主要项目',
            r'Project Experience', r'PROJECT', r'Projects',
            r'项目展示', r'实践经历', r'实践经验', r'项目成果'
        ],
        'skills': [
            r'专业技能', r'技能清单', r'技术技能', r'技能$',
            r'Skills', r'SKILLS', r'Technical Skills', r'技术栈$',
            r'核心技术', r'编程语言', r'技术能力'
        ],
        'certificates': [
            r'证书', r'资格证书', r'获得证书', r'Certifications?',
            r'Qualifications?', r'荣誉', r'Awards', r'获奖'
        ],
        'self_evaluation': [
            r'自我评价', r'个人总结', r'个人简介', r'自我描述',
            r'Self Evaluation', r'Summary', r'About Me', r'Profile$'
        ]
    }

    # 公司名识别模式（严格）
    COMPANY_PATTERNS = [
        r'([\u4e00-\u9fa5]+(?:[（(][\u4e00-\u9fa5]+[）)])?(?:有限公司|股份有限公司|有限责任公司|集团))',
        r'((?:腾讯|阿里巴巴|百度|字节跳动|京东|美团|网易|华为|小米|滴滴|拼多多|快手|微软|谷歌|苹果|亚马逊|蚂蚁集团|蚂蚁金服|大疆|中兴|海尔|联想|OPPO|vivo|小红书|哔哩哔哩|快手|携程|美团点评|饿了么|钉钉|飞书|蔚来|小鹏|理想))',
        r'([A-Z][a-z]+\s+(?:[A-Z][a-z]+\s*)+(?:Ltd\.?|Inc\.?|Corp\.?|LLC\.?|Co\.?))',
        r'([A-Z][a-z]+\s+[A-Z][a-z]+(?:\s+\([^\)]+\))?)',
    ]

    # 公司关键词（用于判断是否是工作经历）
    COMPANY_KEYWORDS = ['有限公司', '股份有限公司', '有限责任公司', '集团', '公司', '科技', '技术', '网络', '数据', '软件', '信息', '通信', '互联网', '金融', '投资']

    # 技能关键词
    SKILL_KEYWORDS = {
        '编程语言': ['Python', 'Java', 'JavaScript', 'C++', 'C#', 'Go', 'Rust', 'PHP', 'Ruby', 'Swift', 'Kotlin', 'Scala', 'TypeScript'],
        '框架': ['Flask', 'Django', 'Spring', 'SpringBoot', 'Spring Boot', 'React', 'Vue', 'Angular', 'Node.js', 'Express', 'FastAPI', 'gin', 'Echo'],
        '数据库': ['MySQL', 'PostgreSQL', 'MongoDB', 'Redis', 'Oracle', 'SQL Server', 'SQLite', 'Elasticsearch', 'ClickHouse'],
        '工具': ['Git', 'Docker', 'Kubernetes', 'Jenkins', 'Linux', 'Nginx', 'AWS', 'Azure', 'Maven', 'Gradle', 'CI/CD'],
        'AI/ML': ['TensorFlow', 'PyTorch', 'Keras', 'Scikit-learn', 'Pandas', 'NumPy', '机器学习', '深度学习', 'NLP', '计算机视觉'],
        'AI框架': ['LangChain', 'RAG', 'Prompt Engineering', 'DeepSeek', 'OpenAI', 'Claude', 'Agent', 'OCR', 'Playwright'],
        '其他': ['HTML', 'CSS', 'REST API', '微服务', '云计算', '大数据', 'Spark', 'Hadoop', 'Kafka', 'RabbitMQ', 'gRPC']
    }

    # 项目内字段标记
    PROJECT_FIELD_MARKERS = {
        'tech_stack': [r'技术栈', r'技术选型', r'使用技术', r'tech stack'],
        'description': [r'内容[：:]', r'简介[：:]', r'描述[：:]', r'项目描述'],
        'responsibilities': [r'项目职责', r'职责[：:]', r'负责内容'],
        'achievements': [r'成果[：:]', r'业绩[：:]', r'效果[：:]']
    }

    # LLM 允许补充的字段（禁止修改的字段不在这里）
    LLM_ALLOWED_FIELDS = ['description', 'responsibilities', 'achievements', 'self_evaluation', 'skills_summary']

    # ================================================================
    # 主入口
    # ================================================================
    def execute(self, **kwargs):
        raw_text = kwargs.get('raw_text', '')
        self.parse_log = []

        if not raw_text or len(raw_text.strip()) < 10:
            return {'success': False, 'error': '简历内容过短或为空', 'parse_log': self.parse_log}

        try:
            self._log('OCR', '开始', {'text_length': len(raw_text)})

            # Step 1: 文本清洗
            cleaned_text = self._clean_text(raw_text)
            self._log('OCR', '完成', {'cleaned_length': len(cleaned_text)})

            # Step 2: Rule Parser - 章节识别
            sections = self._detect_sections(cleaned_text)
            self._log('RuleParser', '章节识别', {'sections': list(sections.keys())})

            # Step 3: Rule Parser - 分模块提取
            basic_info = self._extract_basic_info(sections)
            self._log('RuleParser', '基本信息', basic_info)

            education = self._extract_education(sections)
            self._log('RuleParser', '教育经历', {'education': education[:50] + '...' if len(education) > 50 else education})

            skills = self._extract_skills(sections)
            self._log('RuleParser', '技能', {'count': len(skills), 'skills': skills[:5]})

            work_experience = self._extract_work_experience(sections)
            self._log('RuleParser', '工作经历', {'count': len(work_experience)})
            for i, w in enumerate(work_experience):
                self._log('RuleParser', f'工作经历[{i}]', {k: str(v)[:30] for k, v in w.items()})

            projects = self._extract_projects(sections)
            self._log('RuleParser', '项目经历', {'count': len(projects)})
            for i, p in enumerate(projects):
                self._log('RuleParser', f'项目经历[{i}]', {k: str(v)[:30] for k, v in p.items()})

            certificates = self._extract_certificates(sections)
            self._log('RuleParser', '证书', {'count': len(certificates)})

            self_evaluation = self._extract_self_evaluation(sections)
            self._log('RuleParser', '自我评价', {'length': len(self_evaluation)})

            work_years = self._extract_work_years(sections, work_experience)
            self._log('RuleParser', '工作年限', {'work_years': work_years})

            # Step 4: Validation - 一致性校验
            work_experience, projects = self._validate_separation(work_experience, projects)
            self._log('Validation', '工作/项目分离', {'work_count': len(work_experience), 'project_count': len(projects)})

            # Step 5: LLM Enhancement - 仅补充空字段
            llm_result = self._llm_enhancement(
                basic_info, education, work_experience, projects,
                skills, certificates, self_evaluation
            )
            self._log('LLM', '增强完成', {'changed': llm_result.get('changed', 0), 'added': llm_result.get('added', 0), 'overwritten': llm_result.get('overwritten', 0)})

            # Step 6: 构建结构化简历
            structured_resume = self._build_structured_resume(
                basic_info, education, work_experience, projects,
                skills, certificates, llm_result.get('self_evaluation', self_evaluation), work_years
            )
            self._log('Final', '结构化简历构建完成', {'work_count': len(work_experience), 'project_count': len(projects), 'skill_count': len(skills)})

            result = {
                'success': True,
                'name': basic_info.get('name', '未识别'),
                'phone': basic_info.get('phone', ''),
                'email': basic_info.get('email', ''),
                'work_years': work_years,
                'skills': skills,
                'work_experience': work_experience,
                'projects': projects,
                'education': education,
                'certificates': certificates,
                'self_evaluation': llm_result.get('self_evaluation', self_evaluation),
                'structured_resume': structured_resume,
                'raw_text': raw_text,
                'parse_log': self.parse_log
            }

            return result

        except Exception as e:
            self._log('Error', '解析异常', {'error': str(e)})
            print(f"[ResumeParser] 解析异常: {e}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'error': str(e), 'parse_log': self.parse_log}

    # ================================================================
    # 调试日志
    # ================================================================
    def _log(self, stage, action, data):
        """记录解析日志"""
        log_entry = {
            'stage': stage,
            'action': action,
            'data': data,
            'timestamp': datetime.now().isoformat()
        }
        self.parse_log.append(log_entry)
        print(f"[{stage}] {action}: {json.dumps(data, ensure_ascii=False, default=str)[:150]}")

    # ================================================================
    # Step 1: 文本清洗
    # ================================================================
    def _clean_text(self, text):
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        lines = [line.strip() for line in text.split('\n')]
        cleaned_lines = []
        prev_empty = False
        for line in lines:
            if not line:
                if not prev_empty:
                    cleaned_lines.append('')
                prev_empty = True
            else:
                cleaned_lines.append(line)
                prev_empty = False
        return '\n'.join(cleaned_lines)

    # ================================================================
    # Step 2: 章节识别（简单规则）
    # ================================================================
    def _detect_sections(self, text):
        """章节识别 - 使用固定标题模式匹配（简单稳定）"""
        lines = text.split('\n')
        sections = {}
        current_section = 'header'
        current_lines = []

        for line in lines:
            stripped = line.strip()
            if not stripped:
                if current_lines:
                    current_lines.append('')
                continue

            matched_section = self._match_section_header(stripped)

            if matched_section:
                if current_lines:
                    sections[current_section] = '\n'.join(current_lines).strip()
                current_section = matched_section
                current_lines = [line]
                print(f"[ResumeParser] 发现章节: {matched_section}")
            else:
                current_lines.append(line)

        if current_lines:
            sections[current_section] = '\n'.join(current_lines).strip()

        if 'header' not in sections:
            sections['header'] = text[:500]

        return sections

    def _match_section_header(self, line):
        """匹配章节标题 - 简单规则（支持双栏布局）"""
        line_clean = line.strip()
        if len(line_clean) > 25:
            if '              ' in line_clean or '\t\t' in line_clean:
                parts = re.split(r'\s{6,}|\t{2,}', line_clean)
                for part in parts:
                    result = self._match_section_header(part)
                    if result:
                        return result
            return None

        if line_clean.startswith(('-', '•', '·', '●', '*', '1.', '2.', '3.', '①', '②', '③')):
            return None

        basic_info_fields = ['姓名', '性别', '年龄', '学历', '学校', '专业', '电话', '邮箱', '地址', '籍贯', '出生', '政治面貌', '工作经验', '毕业院校']
        for field in basic_info_fields:
            if line_clean.startswith(field) and ('：' in line_clean or ':' in line_clean):
                return None

        header_candidate = line_clean.rstrip(':：').strip()
        if len(header_candidate) > 20:
            return None

        if '：' in line_clean or ':' in line_clean:
            content_after = re.split(r'[：:]', line_clean, 1)[-1].strip()
            if len(content_after) > 3:
                return None

        for section, patterns in self.SECTION_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, header_candidate, re.IGNORECASE):
                    return section

        return None

    # ================================================================
    # Step 3: 基本信息（规则解析，禁止LLM覆盖）
    # ================================================================
    def _extract_basic_info(self, sections):
        """提取基本信息 - 从所有章节中搜索联系方式"""
        search_text = '\n'.join(sections.values())

        name = self._extract_name(search_text)
        phone = self._extract_phone(search_text)
        email = self._extract_email(search_text)

        return {'name': name, 'phone': phone, 'email': email}

    def _extract_name(self, text):
        patterns = [
            r'姓\s*名[：:]\s*([\u4e00-\u9fa5]{2,4})',
            r'姓\s*名\s+([\u4e00-\u9fa5]{2,4})',
            r'^([\u4e00-\u9fa5]{2,4})\s*$',
            r'^([\u4e00-\u9fa5]{2,4})\s*[|\-]',
            r'Name[：:]\s*([A-Za-z\s]+)',
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.MULTILINE)
            if match:
                name = match.group(1).strip()
                if name and name not in ['姓名', 'Name']:
                    return name

        first_line = text.split('\n')[0].strip()
        if len(first_line) <= 10 and not any(c.isdigit() for c in first_line):
            return first_line

        cn_match = re.search(r'([\u4e00-\u9fa5]{2,4})', text)
        if cn_match:
            return cn_match.group(1)

        return "未识别"

    def _extract_phone(self, text):
        pattern = r'1[3-9]\d{9}'
        match = re.search(pattern, text)
        if match:
            return match.group()

        pattern2 = r'1[3-9]\d[\s\-]?\d{4}[\s\-]?\d{4}'
        match2 = re.search(pattern2, text)
        if match2:
            return match2.group().replace(' ', '').replace('-', '')

        return ""

    def _extract_email(self, text):
        pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        match = re.search(pattern, text)
        if match:
            return match.group().lower()
        return ""

    # ================================================================
    # Step 4: 工作经历（规则解析，禁止LLM覆盖）
    # ================================================================
    def _extract_work_experience(self, sections):
        """提取工作经历 - 必须包含公司名称"""
        work_section = sections.get('work_experience', '')
        if not work_section:
            return []

        entries = []
        lines = work_section.split('\n')
        current_entry = None

        responsibility_keywords = ['负责', '参与', '实现', '开发', '设计', '主导', '维护', '优化', '支持', '协助', '完成', '编写']

        for line in lines:
            stripped = line.strip()
            if not stripped or len(stripped) < 3:
                continue

            stripped_clean = re.sub(r'^[•·●\-\*\u25CF\u00B7]\s*', '', stripped)
            starts_with_resp = any(stripped_clean.startswith(kw) for kw in responsibility_keywords)

            if starts_with_resp and current_entry:
                if not current_entry.get('responsibilities'):
                    current_entry['responsibilities'] = []
                current_entry['responsibilities'].append(stripped)
                continue

            entry = self._parse_work_entry(stripped)

            if entry:
                if current_entry:
                    entries.append(current_entry)
                current_entry = entry
            elif current_entry and len(stripped) > 10:
                if not current_entry.get('responsibilities'):
                    current_entry['responsibilities'] = []
                current_entry['responsibilities'].append(stripped)

        if current_entry:
            entries.append(current_entry)

        for entry in entries:
            if 'responsibilities' in entry and isinstance(entry['responsibilities'], list):
                entry['responsibilities'] = '\n'.join(entry['responsibilities'])
            entry['confidence'] = self._calculate_confidence(entry, ['company', 'position', 'time'])

        valid_entries = [e for e in entries if self._is_valid_work_entry(e)]
        print(f"[ResumeParser] 工作经历: {len(entries)}条 -> 有效: {len(valid_entries)}条")

        return valid_entries[:10]

    def _parse_work_entry(self, line):
        """解析工作经历 - 必须有公司名称才返回（支持中英文时间格式）"""
        time_patterns = [
            r'(20\d{2})[.\-/年]?\s*(\d{1,2})?[月.]?'
            r'\s*[-—~至到\s]+\s*'
            r'(20\d{2}|至今|now|present|现在)[.\-/年]?\s*(\d{1,2})?[月.]?',
            r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(20\d{2})'
            r'\s*[-—~to\s]+\s*'
            r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(20\d{2}|Present|present)',
            r'(Sep|Oct|Nov|Dec|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug)\s+(20\d{2})\s*-\s*(20\d{2}|Present)',
        ]

        entry = {}
        matched_time = None

        for pattern in time_patterns:
            time_match = re.search(pattern, line, re.IGNORECASE)
            if time_match:
                matched_time = time_match.group(0).strip()
                break

        if matched_time:
            entry['time'] = matched_time
            remaining = line.replace(matched_time, '').strip()
            remaining = re.sub(r'^[\s|\-—–·:：]+', '', remaining).strip()
        else:
            remaining = line.strip()

        company = self._extract_company_from_text(remaining)

        if not company:
            return None

        entry['company'] = company
        position = remaining.replace(company, '').strip().strip('|-—–·:：')
        entry['position'] = position

        entry.setdefault('responsibilities', [])

        return entry

    def _is_valid_work_entry(self, entry):
        """判断工作经历是否有效 - 必须包含公司名称（支持中英文）"""
        company = entry.get('company', '')
        if not company:
            return False

        for kw in self.COMPANY_KEYWORDS:
            if kw in company:
                return True

        famous_companies = ['腾讯', '阿里巴巴', '百度', '字节跳动', '京东', '美团', '网易', '华为', '小米', '滴滴', '拼多多', '快手', '微软', '谷歌', '苹果', '亚马逊', '蚂蚁集团', '蚂蚁金服', '大疆', '中兴', '海尔', '联想', 'OPPO', 'vivo', '小红书', '哔哩哔哩', '携程', '饿了么', '钉钉', '飞书', '蔚来', '小鹏', '理想']
        if company in famous_companies:
            return True

        if re.match(r'^[A-Z][a-z]+', company):
            return True

        return False

    def _extract_company_from_text(self, text):
        """从文本中提取公司名"""
        for pattern in self.COMPANY_PATTERNS:
            match = re.search(pattern, text)
            if match:
                return match.group(1).strip()
        return ''

    # ================================================================
    # Step 5: 项目经历（规则解析，禁止LLM覆盖）
    # ================================================================
    def _extract_projects(self, sections):
        """提取项目经历 - 必须包含项目名称（支持从工作经历中提取，排除公司名）"""
        project_section = sections.get('projects', '')
        work_section = sections.get('work_experience', '')

        all_text = project_section + '\n' + work_section
        if not all_text:
            return []

        entries = []
        lines = all_text.split('\n')
        current_entry = None

        company_names = self._extract_company_names(sections)

        for line in lines:
            stripped = line.strip()
            if not stripped or len(stripped) < 3:
                continue

            is_title = self._is_project_title(stripped)
            is_field_marker = self._is_field_marker(stripped)

            if is_title and not is_field_marker:
                if self._contains_company_name(stripped, company_names):
                    continue

                if current_entry:
                    entries.append(current_entry)
                current_entry = self._parse_project_entry(stripped)
                print(f"[ResumeParser] 项目标题: {current_entry.get('name')}")
            elif current_entry and is_field_marker:
                field_type = self._get_field_type(stripped)
                value = re.sub(r'^[^：:]*[：:]\s*', '', stripped)
                if field_type and value:
                    if current_entry.get(field_type):
                        current_entry[field_type] += '\n' + value
                    else:
                        current_entry[field_type] = value
            elif current_entry and len(stripped) > 5:
                self._append_project_detail(current_entry, stripped)

        if current_entry:
            entries.append(current_entry)

        for entry in entries:
            entry['confidence'] = self._calculate_confidence(entry, ['name'])

        valid_entries = [e for e in entries if e.get('name')]
        print(f"[ResumeParser] 项目经历: {len(entries)}条 -> 有效: {len(valid_entries)}条")

        return valid_entries[:10]

    def _extract_company_names(self, sections):
        companies = []
        work_section = sections.get('work_experience', '')
        for line in work_section.split('\n'):
            company = self._extract_company_from_text(line)
            if company:
                companies.append(company)
        return companies

    def _contains_company_name(self, text, company_names):
        for company in company_names:
            if company in text:
                return True
        return False

    def _is_project_title(self, line):
        """判断是否是项目标题行"""
        if self._is_field_marker(line):
            return False

        stripped = line.strip()

        date_pattern = (
            r'^(20\d{2})[.\-/年]?\s*(\d{1,2})?[月.]?'
            r'\s*[-—~至到\s]+\s*'
            r'(20\d{2}|至今|now|present|现在)'
        )
        if re.match(date_pattern, stripped, re.IGNORECASE) and len(stripped) < 80:
            return True

        date_suffix_pattern = (
            r'^(.+?)\s+'
            r'20\d{2}[.\-/年]?\s*\d{0,2}[月.]?'
            r'\s*[-—~至到\s]+\s*'
            r'(?:20\d{2}|至今|now|present)'
        )
        match = re.match(date_suffix_pattern, stripped, re.IGNORECASE)
        if match and len(stripped) < 80:
            name_part = match.group(1).strip()
            if not any(kw in name_part for kw in ['公司', '有限', '集团', '部门', '职位', '岗位', '大学', '学院']):
                return True

        if re.match(r'^[①②③④⑤⑥⑦⑧⑨⑩\d]+[.\s、]\s*\S+', stripped):
            if len(stripped) < 80:
                cleaned = re.sub(r'^[①②③④⑤⑥⑦⑧⑨⑩\d]+[.\s、]\s*', '', stripped)
                if not any(kw in cleaned for kw in ['负责', '参与', '实现', '开发', '设计', '使用', '基于']):
                    if len(cleaned) < 30:
                        return True

        if re.match(r'^项目[一二三四五六七八九十\d]+[：:]', stripped):
            return True
        if re.match(r'^项目名称[：:]', stripped):
            return True
        if re.match(r'^[【\[][^】\]]+[】\]]$', stripped):
            return True

        verb_prefixes = ['负责', '参与', '实现', '设计', '使用', '基于', '优化', '开发', '主导', '完成', '搭建', '重构', '改造', '升级', '迁移', '维护']
        if any(stripped.startswith(prefix) for prefix in verb_prefixes):
            return False

        if stripped.startswith(('-', '•', '·', '●')):
            return False

        project_keywords = ['系统', '平台', '组件', '服务', '后台', '管理', '中心', '框架', '引擎']
        if any(kw in stripped for kw in project_keywords) and len(stripped) < 40 and not self._is_field_marker(stripped):
            if not self._extract_company_from_text(stripped):
                return True

        return False

    def _is_field_marker(self, line):
        for markers in self.PROJECT_FIELD_MARKERS.values():
            for pattern in markers:
                if re.search(pattern, line, re.IGNORECASE) and len(line) < 30:
                    return True
        return False

    def _get_field_type(self, line):
        for field_type, patterns in self.PROJECT_FIELD_MARKERS.items():
            for pattern in patterns:
                if re.search(pattern, line, re.IGNORECASE):
                    return field_type
        return None

    def _parse_project_entry(self, line):
        entry = {
            'name': '',
            'role': '',
            'time': '',
            'description': '',
            'tech_stack': '',
            'responsibilities': '',
            'achievements': ''
        }

        time_pattern = (
            r'(20\d{2})[.\-/年]?\s*(\d{1,2})?[月.]?'
            r'\s*[-—~至到\s]+\s*'
            r'(20\d{2}|至今|now|present|现在)[.\-/年]?\s*(\d{1,2})?[月.]?'
        )
        time_match = re.search(time_pattern, line, re.IGNORECASE)
        if time_match:
            entry['time'] = time_match.group(0).strip()
            remaining = line.replace(time_match.group(0), '').strip()
        else:
            remaining = line

        remaining = re.sub(r'^[①②③④⑤⑥⑦⑧⑨⑩\d]+[.\s、]\s*', '', remaining)
        remaining = re.sub(r'^项目[一二三四五六七八九十\d]+[：:]\s*', '', remaining)
        remaining = re.sub(r'^项目名称[：:]\s*', '', remaining)
        remaining = re.sub(r'^[【\[]|[】\]]$', '', remaining).strip()
        remaining = re.sub(r'^[\s|\-—–·:：]+', '', remaining).strip()

        parts = remaining.split()
        if len(parts) >= 2:
            entry['name'] = parts[0]
            entry['role'] = ' '.join(parts[1:])
        elif remaining:
            entry['name'] = remaining

        return entry

    def _append_project_detail(self, entry, line):
        lower = line.lower()

        tech_patterns = [r'技术栈', r'技术选型', r'使用技术', r'tech', r'环境', r'栈[：:]']
        resp_patterns = [r'负责', r'职责', r'参与', r'实现', r'开发', r'设计', r'主导']
        achieve_patterns = [r'成果', r'业绩', r'效果', r'结果', r'提升', r'优化', r'降低']

        if any(re.search(p, lower) for p in tech_patterns):
            if entry['tech_stack']:
                entry['tech_stack'] += '\n' + line
            else:
                entry['tech_stack'] = line
        elif any(re.search(p, lower) for p in achieve_patterns):
            if entry['achievements']:
                entry['achievements'] += '\n' + line
            else:
                entry['achievements'] = line
        elif any(re.search(p, lower) for p in resp_patterns):
            if entry['responsibilities']:
                entry['responsibilities'] += '\n' + line
            else:
                entry['responsibilities'] = line
        else:
            if entry['description']:
                entry['description'] += '\n' + line
            else:
                entry['description'] = line

    # ================================================================
    # Step 6: 技能、教育、证书、自我评价（规则解析）
    # ================================================================
    def _extract_skills(self, sections):
        skill_section = sections.get('skills', '')
        search_text = skill_section if skill_section else '\n'.join(sections.values())

        found_skills = []
        text_lower = search_text.lower()

        for category, skills in self.SKILL_KEYWORDS.items():
            for skill in skills:
                skill_lower = skill.lower()
                if skill_lower in text_lower and skill not in found_skills:
                    found_skills.append(skill)

        return found_skills

    def _extract_education(self, sections):
        edu_section = sections.get('education', '')
        if edu_section:
            lines = [l.strip() for l in edu_section.split('\n') if l.strip()]
            return '\n'.join(lines[:5]) if lines else ''

        education_lines = []
        edu_keywords = ['大学', '学院', '学历', '毕业', '硕士', '本科', '博士', '学士', '研究生', 'University', 'College']

        for section_name, section_content in sections.items():
            if section_name in ['skills', 'certificates']:
                continue
            for line in section_content.split('\n'):
                line = line.strip()
                if any(kw in line for kw in edu_keywords):
                    if line not in education_lines:
                        education_lines.append(line)

        return '\n'.join(education_lines[:3]) if education_lines else ""

    def _extract_certificates(self, sections):
        cert_section = sections.get('certificates', '')
        if not cert_section:
            return []

        certs = []
        for line in cert_section.split('\n'):
            stripped = line.strip()
            if stripped and len(stripped) > 2 and len(stripped) < 100:
                cleaned = re.sub(r'^[•·●\-\*\d.]+\s*', '', stripped)
                if cleaned:
                    certs.append(cleaned)

        return certs[:10]

    def _extract_self_evaluation(self, sections):
        return sections.get('self_evaluation', '').strip()[:2000] if sections.get('self_evaluation') else ''

    # ================================================================
    # Step 7: 工作年限
    # ================================================================
    def _extract_work_years(self, sections, work_experience=None):
        if work_experience:
            years = self._calculate_work_years_from_entries(work_experience)
            if years > 0:
                return years

        work_section = sections.get('work_experience', '')
        if work_section:
            range_pattern = (
                r'(20\d{2})[.\-/年]?(?:\d{1,2})?[月.]?'
                r'\s*[-—~至到\s]+\s*'
                r'(20\d{2}|至今|now|present|现在)'
            )
            ranges = re.findall(range_pattern, work_section, re.IGNORECASE)
            if ranges:
                current_year = datetime.now().year
                earliest_start = min(int(r[0]) for r in ranges)
                latest_end = current_year
                for r in ranges:
                    end_str = r[1].lower()
                    if end_str not in ['至今', 'now', 'present', '现在']:
                        latest_end = max(latest_end, int(r[1]))
                years = latest_end - earliest_start
                if 0 <= years <= 50:
                    return years

        return 0

    def _calculate_work_years_from_entries(self, work_experience):
        try:
            earliest = None
            latest = None
            now = datetime.now()

            time_pattern = (
                r'(20\d{2})[.\-/年]?\s*(\d{1,2})?[月.]?'
                r'\s*[-—~至到\s]+\s*'
                r'(20\d{2}|至今|now|present|现在)[.\-/年]?\s*(\d{1,2})?[月.]?'
            )

            for exp in work_experience:
                time_str = exp.get('time', '') or ''
                if not time_str:
                    continue

                match = re.search(time_pattern, time_str, re.IGNORECASE)
                if match:
                    start_year = int(match.group(1))
                    start_month = int(match.group(2)) if match.group(2) else 1
                    start_date = datetime(start_year, min(max(start_month, 1), 12), 1)

                    if earliest is None or start_date < earliest:
                        earliest = start_date

                    end_str = match.group(3).lower()
                    if end_str in ['至今', 'now', 'present', '现在']:
                        end_date = now
                    else:
                        end_year = int(match.group(3))
                        end_month = int(match.group(4)) if match.group(4) else 12
                        end_date = datetime(end_year, min(max(end_month, 1), 12), 1)

                    if latest is None or end_date > latest:
                        latest = end_date

            if earliest and latest and earliest <= latest:
                months = (latest.year - earliest.year) * 12 + (latest.month - earliest.month)
                years = months // 12
                return max(0, min(years, 50))
        except Exception as e:
            print(f"[ResumeParser] 工作年限计算异常: {e}")

        return 0

    # ================================================================
    # Step 8: Validation - 一致性校验
    # ================================================================
    def _validate_separation(self, work_experience, projects):
        """一致性校验 - 确保工作经历和项目经历不混淆"""
        work_companies = set()
        for w in work_experience:
            if w.get('company'):
                work_companies.add(w['company'].lower())

        project_names = set()
        for p in projects:
            if p.get('name'):
                project_names.add(p['name'].lower())

        cleaned_projects = []
        for p in projects:
            name = p.get('name', '').lower()
            if name in work_companies:
                print(f"[Validation] 警告: 项目[{name}]与公司同名，移入工作经历")
                continue
            cleaned_projects.append(p)

        cleaned_work = []
        for w in work_experience:
            company = w.get('company', '').lower()
            if company in project_names and not w.get('time'):
                print(f"[Validation] 警告: 工作经历[{company}]疑似项目，移除")
                continue
            cleaned_work.append(w)

        return cleaned_work, cleaned_projects

    # ================================================================
    # Step 9: LLM Enhancement - 仅补充空字段
    # ================================================================
    def _llm_enhancement(self, basic_info, education, work_experience, projects,
                         skills, certificates, self_evaluation):
        """LLM 增强 - 仅补充为空的字段，禁止修改已有字段"""
        result = {
            'changed': 0,
            'added': 0,
            'overwritten': 0,
            'self_evaluation': self_evaluation
        }

        try:
            from core.tool_registry import tool_registry
            llm_tool = tool_registry.get_tool('llm')
            if not llm_tool:
                print("[LLM] 未找到LLM工具，跳过增强")
                return result

            need_enhance = False
            if not self_evaluation:
                need_enhance = True

            if not need_enhance:
                print("[LLM] 无需增强，跳过")
                return result

            structured_preview = {
                'basic_info': basic_info,
                'education': education[:200] if education else '',
                'work_experience': [{k: str(v)[:50] for k, v in w.items()} for w in work_experience[:3]],
                'projects': [{k: str(v)[:50] for k, v in p.items()} for p in projects[:3]],
                'skills': skills[:10],
                'certificates': certificates[:5],
                'self_evaluation': ''
            }

            prompt = f"""请根据以下结构化简历信息，补充空缺的字段。

结构化简历：
{json.dumps(structured_preview, ensure_ascii=False, indent=2)}

需要补充的字段（仅补充为空的字段）：
- self_evaluation：自我评价（如果为空，请根据工作经历和技能生成一段简短的自我评价，不超过200字）

禁止修改的字段（即使为空也不要填充）：
- name, phone, email（基本信息）
- work_experience（工作经历）
- projects（项目经历）
- education（教育经历）
- skills（技能）
- certificates（证书）

请只返回JSON格式，包含需要补充的字段，不要解释。示例：
{{
  "self_evaluation": "3年开发经验..."
}}
"""

            llm_result = llm_tool.execute(prompt=prompt)
            if not llm_result or not llm_result.get('success'):
                print("[LLM] 增强失败")
                return result

            response = llm_result.get('response', '')
            try:
                llm_data = json.loads(response)
            except:
                print("[LLM] 解析响应失败")
                return result

            if 'self_evaluation' in llm_data and llm_data['self_evaluation']:
                if not self_evaluation:
                    result['self_evaluation'] = llm_data['self_evaluation']
                    result['added'] += 1
                    print(f"[LLM] 新增自我评价: {llm_data['self_evaluation'][:50]}...")
                else:
                    result['overwritten'] += 1
                    print(f"[LLM] 警告: 尝试覆盖已有自我评价，已忽略")

        except Exception as e:
            print(f"[LLM] 增强异常: {e}")

        return result

    # ================================================================
    # Step 10: 置信度评分
    # ================================================================
    def _calculate_confidence(self, entry, required_fields):
        if not required_fields:
            return 1.0

        filled = 0
        total = len(required_fields)
        for field in required_fields:
            val = entry.get(field, '')
            if val and str(val).strip():
                filled += 1

        return round(filled / total, 2)

    # ================================================================
    # Step 11: 构建 Structured Resume
    # ================================================================
    def _build_structured_resume(self, basic_info, education, work_experience,
                                  projects, skills, certificates,
                                  self_evaluation, work_years):
        structured = {
            'basic_info': {
                'name': basic_info.get('name', ''),
                'phone': basic_info.get('phone', ''),
                'email': basic_info.get('email', ''),
                'work_years': work_years
            },
            'education': education or '',
            'work_experience': work_experience or [],
            'projects': projects or [],
            'skills': skills or [],
            'certificates': certificates or [],
            'self_evaluation': self_evaluation or '',
            'parse_metadata': {
                'work_count': len(work_experience or []),
                'project_count': len(projects or []),
                'skill_count': len(skills or []),
                'parse_time': datetime.now().isoformat()
            }
        }

        return structured


tool_registry.register(ResumeParserTool)
