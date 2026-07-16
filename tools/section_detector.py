#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
企业级 Section Detector（Sprint 3.3.4）

架构：
  Document Preprocess
    ↓
  Section Candidate Extraction
    ↓
  Section Classification（Rule-based + LLM fallback）
    ↓
  Classified Sections

特点：
  - 不依赖固定标题关键词
  - 综合标题、正文、关键词密度、结构特征、上下文进行分类
  - 支持无标题简历
  - 输出 confidence 评分
  - Rule 优先，LLM 辅助
"""

import re
from datetime import datetime
from typing import List, Dict, Tuple, Optional


# ================================================================
# 分类类型
# ================================================================
SECTION_TYPES = [
    'basic_info',
    'education',
    'work_experience',
    'project',
    'skills',
    'certificate',
    'summary',
    'other'
]


# ================================================================
# Section Candidate
# ================================================================
class SectionCandidate:
    """候选章节 - 标题 + 正文"""

    def __init__(self, title: str = '', content: str = '',
                 position: int = 0, line_count: int = 0):
        self.title = title
        self.content = content
        self.position = position
        self.line_count = line_count
        self.has_explicit_title = bool(title)


# ================================================================
# Classification Result
# ================================================================
class ClassificationResult:
    """分类结果"""

    def __init__(self, section_type: str, confidence: float,
                 scores: Dict[str, float], method: str = 'rule'):
        self.section_type = section_type
        self.confidence = confidence
        self.scores = scores
        self.method = method


# ================================================================
# 关键词词典（用于语义分类）
# ================================================================
CLASSIFICATION_KEYWORDS = {
    'work_experience': {
        'high': ['有限公司', '股份有限公司', '科技公司', '集团', '分公司',
                  '部门', '岗位', '职位', '汇报对象', '直接汇报',
                  '担任', '任职', '入职', '离职', '晋升',
                  'Leader', 'Manager', 'Director', 'VP',
                  '工作内容', '工作职责'],
        'medium': ['公司', '企业', '团队', '管理', '负责', '参与', '主导'],
    },
    'project': {
        'high': ['技术栈', '技术选型', '使用技术', '项目描述', '项目简介',
                  '项目职责', '项目名称', '项目成果', '项目背景',
                  '开源项目', '个人项目', '毕业设计',
                  'Flask', 'Django', 'React', 'Vue', 'Spring Boot',
                  'LangChain', 'Agent', 'RAG', 'LLM', 'OCR',
                  'MySQL', 'Redis', 'MongoDB', 'Kafka',
                  'Docker', 'Kubernetes', 'Git', 'Linux',
                  'API', 'RESTful', '微服务', 'GitHub'],
        'medium': ['项目', '开发', '实现', '设计', '部署', '优化',
                    '负责', '参与', '构建', '架构'],
    },
    'education': {
        'high': ['大学', '学院', '学校', '本科', '硕士', '博士',
                  '研究生', '学士', '毕业', '学历', '专业', '系',
                  '主修', 'GPA', '绩点', 'University', 'College',
                  'Bachelor', 'Master', 'PhD'],
        'medium': ['课程', '学习', '奖学金', '优秀毕业生'],
    },
    'skills': {
        'high': ['专业技能', '技术技能', '技能清单', '掌握技能',
                  '熟练掌握', '熟练运用', '精通', '熟悉', '了解',
                  'Technical Skills', 'Skills', 'Core Competencies'],
        'medium': ['技能', '能力', '工具', '技术栈', '编程语言'],
    },
    'certificate': {
        'high': ['证书', '认证', '资格证', '执业证', '计算机等级',
                  'CET', '英语六级', '英语四级', '雅思', '托福',
                  'PMP', 'CPA', 'CFA', 'AWS认证', 'Certification'],
        'medium': ['获奖', '荣誉', '奖项'],
    },
    'summary': {
        'high': ['自我评价', '个人简介', '个人总结', '自我描述',
                  'Self Evaluation', 'Personal Summary', 'About Me',
                  'Profile', '个人优势', '核心优势'],
        'medium': ['本人', '我是', '热爱', '善于', '具有', '具备'],
    }
}


# ================================================================
# Section Detector
# ================================================================
class SectionDetector:
    """企业级章节检测器 - Candidate Extraction + Classification"""

    def __init__(self, use_llm: bool = False):
        self.use_llm = use_llm

    # ================================================================
    # 主入口
    # ================================================================
    def detect(self, text: str) -> Dict[str, str]:
        """检测并分类所有章节

        返回: {section_type: content}
        """
        # Step 1: 文档预处理
        cleaned_text = self._preprocess(text)

        # Step 2: 提取候选章节
        candidates = self._extract_candidates(cleaned_text)

        # Step 3: 分类所有候选章节
        classified = {}
        for i, candidate in enumerate(candidates):
            context = {
                'index': i,
                'total': len(candidates),
                'prev_type': list(classified.keys())[-1] if classified else None,
            }
            result = self._classify(candidate, context)

            section_type = result.section_type
            if section_type == 'other':
                continue

            if section_type in classified:
                classified[section_type] += '\n' + candidate.content
            else:
                classified[section_type] = candidate.content

        # header：第一段如果没有明确分类，作为 basic_info 的补充
        if candidates and candidates[0].has_explicit_title is False:
            if 'basic_info' in classified:
                classified['basic_info'] = candidates[0].content + '\n' + classified['basic_info']
            else:
                classified['basic_info'] = candidates[0].content

        if 'basic_info' not in classified:
            classified['basic_info'] = text[:500]

        return classified

    # ================================================================
    # Step 1: 文档预处理
    # ================================================================
    def _preprocess(self, text: str) -> str:
        """文档预处理"""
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
    # Step 2: 候选章节提取
    # ================================================================
    def _extract_candidates(self, text: str) -> List[SectionCandidate]:
        """提取所有候选章节

        章节标题判定规则（宽松）：
        1. 短行（< 25字）+ 非句号结尾 + 下一行有内容
        2. 含冒号且冒号后无实质内容
        3. 全是名词/专有名词
        4. 数字编号开头（如 "一、" "1." "【"）
        5. 无标题也可以（由后续结构特征判断）

        后处理：对于大段内容，尝试按条目（项目/工作经历）进一步切分
        """
        lines = text.split('\n')
        candidates = []
        current_title = ''
        current_lines = []
        current_position = 0

        i = 0
        while i < len(lines):
            line = lines[i].strip()

            if not line:
                i += 1
                continue

            is_title = self._is_candidate_title(line, lines, i)

            if is_title:
                if current_lines or current_title:
                    candidates.append(SectionCandidate(
                        title=current_title,
                        content='\n'.join(current_lines).strip(),
                        position=current_position,
                        line_count=len(current_lines)
                    ))
                current_title = line
                current_lines = []
                current_position = i
            else:
                current_lines.append(line)

            i += 1

        if current_lines or current_title:
            candidates.append(SectionCandidate(
                title=current_title,
                content='\n'.join(current_lines).strip(),
                position=current_position,
                line_count=len(current_lines)
            ))

        refined = self._refine_candidates(candidates)
        return refined

    def _refine_candidates(self, candidates: List[SectionCandidate]) -> List[SectionCandidate]:
        """细化候选章节 - 将大段内容按条目进一步切分

        对于没有明确标题或内容混杂的章节，尝试识别其中的条目
        （如项目、工作经历）并拆分为多个候选章节
        """
        refined = []

        for candidate in candidates:
            content = candidate.content
            if not content:
                refined.append(candidate)
                continue

            lines = [l.strip() for l in content.split('\n') if l.strip()]

            if len(lines) < 5:
                refined.append(candidate)
                continue

            entries = self._find_entry_boundaries(lines)

            if len(entries) <= 1:
                refined.append(candidate)
                continue

            base_pos = candidate.position
            for entry_title, entry_lines, offset in entries:
                refined.append(SectionCandidate(
                    title=entry_title,
                    content='\n'.join(entry_lines).strip(),
                    position=base_pos + offset,
                    line_count=len(entry_lines)
                ))

        return refined

    def _find_entry_boundaries(self, lines: List[str]) -> List[Tuple[str, List[str], int]]:
        """在一组行中查找条目边界（项目/工作经历）

        返回: [(title, lines, offset), ...]
        """
        entries = []
        current_title = ''
        current_lines = []
        current_offset = 0

        i = 0
        while i < len(lines):
            line = lines[i]

            is_entry_start, entry_name = self._is_entry_start(line, lines, i)

            if is_entry_start:
                if current_lines:
                    entries.append((current_title, current_lines, current_offset))
                current_title = entry_name
                current_lines = [line]
                current_offset = i
            else:
                if not current_lines:
                    current_offset = i
                current_lines.append(line)

            i += 1

        if current_lines:
            entries.append((current_title, current_lines, current_offset))

        return entries

    def _is_entry_start(self, line: str, lines: List[str], idx: int) -> Tuple[bool, str]:
        """判断一行是否是新条目（项目/工作）的开始

        返回: (is_start, entry_name)
        """
        stripped = line.strip()
        if not stripped:
            return False, ''

        if len(stripped) > 80:
            return False, ''

        date_pattern = (
            r'^(?:[①②③④⑤⑥⑦⑧⑨⑩\d]+\.?[.\s、]+)?'
            r'([^\d]{2,30})'
            r'\s+'
            r'20\d{2}[.\-/年]?\s*\d{0,2}[月.]?'
            r'\s*[-—~至到\s]+\s*'
            r'(?:20\d{2}|至今|now|present)'
        )
        match = re.match(date_pattern, stripped, re.IGNORECASE)
        if match:
            name = match.group(1).strip()
            name = re.sub(r'^[\d.、\s]+', '', name).strip()
            if name and len(name) < 40:
                return True, name

        date_prefix_pattern = (
            r'^20\d{2}[.\-/年]?\s*\d{0,2}[月.]?'
            r'\s*[-—~至到\s]+\s*'
            r'(?:20\d{2}|至今|now|present)'
            r'[\s|\-—–·]+'
            r'(.+)'
        )
        match2 = re.match(date_prefix_pattern, stripped, re.IGNORECASE)
        if match2:
            rest = match2.group(1).strip()
            if '有限公司' in rest or '集团' in rest or '公司' in rest:
                return False, ''
            if rest and len(rest) < 50:
                return True, rest

        numbered_pattern = r'^[①②③④⑤⑥⑦⑧⑨⑩\d]+[.\s、]\s*([^\d]{2,40})$'
        match3 = re.match(numbered_pattern, stripped)
        if match3 and idx + 1 < len(lines):
            name = match3.group(1).strip()
            next_line = lines[idx + 1].strip() if idx + 1 < len(lines) else ''
            tech_keywords = ['技术栈', '使用', '负责', '项目', '基于', '实现', '开发', '设计']
            if any(kw in next_line for kw in tech_keywords) or '：' in next_line or ':' in next_line:
                return True, name

        return False, ''

    def _is_candidate_title(self, line: str, lines: List[str], idx: int) -> bool:
        """判断一行是否可能是章节标题（宽松判定）"""
        if not line:
            return False

        stripped = line.strip()

        # 太长不可能是标题
        if len(stripped) > 25:
            return False

        # 下一行不存在，不可能是标题
        if idx + 1 >= len(lines):
            return False

        next_line = lines[idx + 1].strip()
        if not next_line:
            return False

        # 明显是内容行（以动词/形容词开头）
        content_starters = ['负责', '参与', '实现', '开发', '设计', '主导',
                             '维护', '优化', '支持', '协助', '完成',
                             '编写', '基于', '使用', '通过', '利用',
                             '•', '·', '-', '*', '❶', '❷', '❸',
                             '1.', '2.', '3.', '4.', '5.', '6.', '7.', '8.', '9.']
        if any(stripped.startswith(s) for s in content_starters):
            return False

        # 包含句号或逗号，通常不是标题
        if '。' in stripped or '，' in stripped:
            return False

        # 日期范围行（如 2025.06-2026.06）— 不是章节标题
        if re.match(r'^20\d{2}[.\-]', stripped) and len(stripped) < 20:
            return False

        # 明显的标题特征
        # 1. 独立成段，长度 < 10
        if len(stripped) <= 10 and not any(c.isdigit() for c in stripped):
            return True

        # 2. 含冒号且冒号后无内容
        if stripped.endswith(':') or stripped.endswith('：'):
            if len(stripped) <= 20:
                return True

        # 3. 数字或序号开头
        if re.match(r'^[一二三四五六七八九十]+、', stripped):
            return True
        if re.match(r'^第[一二三四五六七八九十]+[章节部分]', stripped):
            return True

        # 4. 括号包裹
        if re.match(r'^[【\[\(]', stripped) and re.search(r'[】\]\)]$', stripped):
            return True

        # 5. 全大写英文（如 WORK EXPERIENCE）
        if re.match(r'^[A-Z\s]+$', stripped) and len(stripped) >= 3:
            return True

        # 6. 常见章节名词结尾
        title_endings = ['经历', '经验', '背景', '简介', '总结', '评价',
                          '信息', '概况', '清单', '证书', '技能',
                          '教育', '项目', '工作', '特长', '优势',
                          'Experience', 'Education', 'Skills', 'Projects',
                          'Summary', 'Profile', 'Certifications']
        if any(stripped.endswith(e) for e in title_endings) and len(stripped) < 25:
            return True

        return False

    # ================================================================
    # Step 3: 章节分类
    # ================================================================
    def _classify(self, candidate: SectionCandidate,
                  context: Dict) -> ClassificationResult:
        """对候选章节进行分类

        综合：标题 + 正文关键词密度 + 结构特征 + 上下文
        """
        title = candidate.title or ''
        content = candidate.content or ''
        full_text = title + '\n' + content if title else content

        scores = {}

        # --- 标题得分 ---
        title_scores = self._score_by_title(title)

        # --- 关键词密度得分 ---
        keyword_scores = self._score_by_keywords(full_text)

        # --- 结构特征得分 ---
        structure_scores = self._score_by_structure(candidate)

        # --- 上下文得分 ---
        context_scores = self._score_by_context(context)

        # --- 融合得分 ---
        for stype in SECTION_TYPES:
            t_score = title_scores.get(stype, 0) * 0.4
            k_score = keyword_scores.get(stype, 0) * 0.35
            s_score = structure_scores.get(stype, 0) * 0.2
            c_score = context_scores.get(stype, 0) * 0.05
            scores[stype] = t_score + k_score + s_score + c_score

        best_type = max(scores, key=scores.get)
        best_score = scores[best_type]

        if best_score < 0.1:
            return ClassificationResult('other', 0.0, scores, 'rule')

        if best_score < 0.3 and self.use_llm:
            llm_result = self._llm_classify(candidate, list(scores.keys()))
            if llm_result:
                llm_scores = {stype: 0.0 for stype in SECTION_TYPES}
                llm_scores[llm_result.section_type] = llm_result.confidence
                for stype in SECTION_TYPES:
                    scores[stype] = scores[stype] * 0.6 + llm_scores.get(stype, 0) * 0.4
                best_type = max(scores, key=scores.get)
                best_score = scores[best_type]
                method = 'fused'
            else:
                method = 'rule'
        else:
            method = 'rule'

        print(f"[SectionDetector] 分类: '{title or '(无标题)'}' → {best_type} "
              f"(conf={best_score:.2f}, {method})")

        return ClassificationResult(best_type, round(best_score, 3), scores, method)

    # ================================================================
    # 评分：标题匹配
    # ================================================================
    def _score_by_title(self, title: str) -> Dict[str, float]:
        """根据标题关键词评分"""
        scores = {stype: 0.0 for stype in SECTION_TYPES}
        if not title:
            return scores

        title_lower = title.lower()

        # 已知的高置信度标题模式
        title_patterns = {
            'work_experience': [
                '工作经历', '工作经验', '职业经历', '工作背景',
                'work experience', 'employment', 'career history',
                'experience'
            ],
            'project': [
                '项目经历', '项目经验', '项目背景', '主要项目',
                'project', 'projects', 'project experience',
                '实践经历', '实践经验', '项目展示'
            ],
            'education': [
                '教育经历', '教育背景', '学历', '教育',
                'education', 'academic background', 'academic'
            ],
            'skills': [
                '专业技能', '技术技能', '技能清单', '技能',
                '技术栈', '核心技术', '掌握技能',
                'skills', 'technical skills', 'core competencies'
            ],
            'certificate': [
                '证书', '资格证书', '获得证书', '荣誉证书',
                'certification', 'certifications', 'qualifications',
                '获奖', '荣誉', '奖项'
            ],
            'summary': [
                '自我评价', '个人总结', '个人简介', '自我描述',
                'self evaluation', 'summary', 'about me',
                '个人优势', '核心优势', 'profile'
            ],
            'basic_info': [
                '基本信息', '个人信息', 'basic info', 'personal info',
                '联系方式', 'contact'
            ]
        }

        for section_type, patterns in title_patterns.items():
            for pattern in patterns:
                if pattern in title_lower:
                    scores[section_type] = 1.0
                    return scores

        # 模糊匹配（部分匹配）
        for section_type, patterns in title_patterns.items():
            for pattern in patterns:
                if len(pattern) >= 3 and pattern in title_lower:
                    scores[section_type] = max(scores[section_type], 0.7)

        return scores

    # ================================================================
    # 评分：关键词密度
    # ================================================================
    def _score_by_keywords(self, text: str) -> Dict[str, float]:
        """根据正文关键词密度评分"""
        scores = {stype: 0.0 for stype in SECTION_TYPES}
        if not text:
            return scores

        text_len = len(text)
        if text_len < 10:
            return scores

        for section_type, keyword_groups in CLASSIFICATION_KEYWORDS.items():
            score = 0.0
            for weight, keywords in keyword_groups.items():
                factor = 1.0 if weight == 'high' else 0.4
                count = 0
                for kw in keywords:
                    if kw.lower() in text.lower():
                        count += 1
                score += count * factor

            # 归一化（每100字出现1个关键词 = 0.1分，最高1.0）
            normalized = min(score * 10 / (text_len / 100), 1.0)
            scores[section_type] = normalized

        return scores

    # ================================================================
    # 评分：结构特征
    # ================================================================
    def _score_by_structure(self, candidate: SectionCandidate) -> Dict[str, float]:
        """根据结构特征评分"""
        scores = {stype: 0.0 for stype in SECTION_TYPES}

        content = candidate.content
        if not content:
            return scores

        lines = [l.strip() for l in content.split('\n') if l.strip()]
        if not lines:
            return scores

        # 特征1：日期范围数量
        date_pattern = (
            r'20\d{2}[.\-/年]?\s*\d{0,2}[月.]?'
            r'\s*[-—~至到\s]+\s*'
            r'(?:20\d{2}|至今|now|present)'
        )
        date_ranges = re.findall(date_pattern, content, re.IGNORECASE)
        date_count = len(date_ranges)

        # 特征2：公司名出现次数
        company_pattern = (
            r'[\u4e00-\u9fa5]+(?:[（(][\u4e00-\u9fa5]+[）)])?'
            r'(?:有限公司|股份有限公司|集团|科技|网络|技术)'
        )
        company_matches = re.findall(company_pattern, content)
        company_count = len(company_matches)

        # 特征3：bullet/列表项数量
        bullet_lines = sum(1 for l in lines
                          if re.match(r'^[•·●\-\*\d\.]+\s', l))
        bullet_ratio = bullet_lines / len(lines) if lines else 0

        # 特征4：技能词密度
        skill_words = ['Python', 'Java', 'Flask', 'Django', 'MySQL',
                       'Redis', 'Git', 'Docker', 'Linux', 'React',
                       'Vue', 'LangChain', 'RAG', 'Agent']
        skill_count = sum(1 for sw in skill_words
                          if sw.lower() in content.lower())

        # 特征5：教育关键词
        edu_words = ['大学', '学院', '本科', '硕士', '博士', '毕业', '专业']
        edu_count = sum(1 for ew in edu_words if ew in content)

        # Work Experience 结构特征
        work_score = 0.0
        if company_count >= 1:
            work_score += 0.5
        if date_count >= 1 and company_count >= 1:
            work_score += 0.3
        if '岗位' in content or '职位' in content:
            work_score += 0.2
        if '部门' in content or '汇报' in content:
            work_score += 0.2
        if 'Leader' in content or 'Manager' in content:
            work_score += 0.1
        scores['work_experience'] = min(work_score, 1.0)

        # Project 结构特征
        project_score = 0.0
        if '技术栈' in content or '技术选型' in content or '使用技术' in content:
            project_score += 0.5
        if skill_count >= 5:
            project_score += 0.3
        elif skill_count >= 3:
            project_score += 0.15
        if date_count >= 1 and company_count == 0 and bullet_ratio > 0.2:
            project_score += 0.2
        if bullet_ratio > 0.5:
            project_score += 0.1
        tech_line_pattern = r'^[\w\s+]+(?:[、,，]\s*[\w\s+]+)+$'
        tech_lines = sum(1 for l in lines
                        if re.match(tech_line_pattern, l) and len(l) < 80)
        if tech_lines >= 1 and skill_count >= 2:
            project_score += 0.2
        if '项目描述' in content or '项目简介' in content or '项目职责' in content or '项目成果' in content:
            project_score += 0.3
        if candidate.title and company_count == 0 and date_count >= 1:
            if not any(c_kw in candidate.title for c_kw in ['公司', '有限', '集团', '部门', '职位', '岗位']):
                if skill_count >= 2:
                    project_score += 0.2
        scores['project'] = min(project_score, 1.0)

        # Education 结构特征
        edu_score = 0.0
        if edu_count >= 2:
            edu_score += 0.5
        if date_count >= 1 and edu_count >= 1:
            edu_score += 0.3
        if '大学' in content or '学院' in content:
            edu_score += 0.3
        scores['education'] = min(edu_score, 1.0)

        # Skills 结构特征
        skills_score = 0.0
        if skill_count >= 5:
            skills_score += 0.6
        if bullet_ratio > 0.5 and skill_count >= 3:
            skills_score += 0.3
        if candidate.has_explicit_title and len(lines) < 15 and skill_count >= 3:
            skills_score += 0.3
        scores['skills'] = min(skills_score, 1.0)

        return scores

    # ================================================================
    # 评分：上下文
    # ================================================================
    def _score_by_context(self, context: Dict) -> Dict[str, float]:
        """根据上下文位置评分"""
        scores = {stype: 0.0 for stype in SECTION_TYPES}

        idx = context.get('index', 0)
        total = context.get('total', 1)
        prev_type = context.get('prev_type')

        # 第一段通常是基本信息
        if idx == 0:
            scores['basic_info'] = 0.3
            scores['summary'] = 0.2

        # 前1/3 可能是教育/基本信息
        if idx < max(1, total // 3):
            scores['education'] += 0.1
            scores['basic_info'] += 0.1

        # 中间部分可能是工作/项目
        if total > 3 and idx >= total // 3 and idx <= 2 * total // 3:
            scores['work_experience'] += 0.1
            scores['project'] += 0.1

        # 最后可能是技能/证书/自我评价
        if idx >= max(1, total - 2):
            scores['summary'] += 0.1
            scores['certificate'] += 0.1
            scores['skills'] += 0.1

        return scores

    # ================================================================
    # LLM 辅助分类（可选）
    # ================================================================
    def _llm_classify(self, candidate: SectionCandidate,
                      possible_types: List[str]) -> Optional[ClassificationResult]:
        """LLM 辅助分类 - 只分类，不解析内容"""
        try:
            from core.tool_registry import tool_registry
            llm_tool = tool_registry.get_tool('llm')
            if not llm_tool:
                return None

            title_preview = candidate.title[:50] if candidate.title else '(无标题)'
            content_preview = candidate.content[:300]

            prompt = f"""请对以下简历章节进行分类。

章节标题：{title_preview}

章节内容（前300字）：
{content_preview}

可选分类：
- basic_info：基本信息
- education：教育经历
- work_experience：工作经历
- project：项目经历
- skills：技能
- certificate：证书/获奖
- summary：自我评价/总结

请只返回一个分类名称，不要解释。"""

            result = llm_tool.execute(prompt=prompt)
            if not result or not result.get('success'):
                return None

            text = result.get('response', '').strip().lower()

            type_map = {
                'work_experience': ['work', '工作', '职业', 'employment'],
                'project': ['project', '项目', '实践'],
                'education': ['education', '教育', '学历'],
                'skills': ['skill', '技能', '技术'],
                'certificate': ['certificate', '证书', '获奖', '荣誉'],
                'summary': ['summary', '评价', '总结', '简介'],
                'basic_info': ['basic', '基本', '信息'],
            }

            for stype, keywords in type_map.items():
                for kw in keywords:
                    if kw in text:
                        return ClassificationResult(stype, 0.7, {}, 'llm')

            return None

        except Exception as e:
            print(f"[SectionDetector] LLM分类失败: {e}")
            return None
