#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简历解析模块
支持PDF和DOCX格式的简历文件解析
使用规则方法提取简历中的关键信息
"""

import re
from io import BytesIO

class ResumeParser:
    """
    简历解析器类
    提供简历文件解析和信息提取功能
    """
    
    def __init__(self):
        """
        初始化简历解析器
        """
        # 初始化PDF和DOCX解析器（延迟导入，避免不必要的依赖错误）
        self._pdf_parser = None
        self._docx_parser = None
    
    def _get_pdf_parser(self):
        """
        获取PDF解析器（延迟初始化）
        """
        if self._pdf_parser is None:
            try:
                import pdfplumber
                self._pdf_parser = pdfplumber
            except ImportError:
                raise ImportError("请安装pdfplumber: pip install pdfplumber")
        return self._pdf_parser
    
    def _get_docx_parser(self):
        """
        获取DOCX解析器（延迟初始化）
        """
        if self._docx_parser is None:
            try:
                import docx
                self._docx_parser = docx
            except ImportError:
                raise ImportError("请安装python-docx: pip install python-docx")
        return self._docx_parser
    
    def parse_resume(self, file_obj, file_type):
        """
        解析简历文件
        :param file_obj: 文件对象（BytesIO或上传的文件对象）
        :param file_type: 文件类型（'pdf' 或 'docx'）
        :return: 解析后的文本内容
        """
        file_type = file_type.lower()
        
        if file_type == 'pdf':
            return self._parse_pdf(file_obj)
        elif file_type in ['docx', 'doc']:
            return self._parse_docx(file_obj)
        else:
            raise ValueError(f"不支持的文件格式: {file_type}，仅支持PDF和DOCX格式")
    
    def _parse_pdf(self, file_obj):
        """
        解析PDF文件
        :param file_obj: 文件对象
        :return: PDF文本内容
        """
        try:
            pdf_parser = self._get_pdf_parser()
            
            # 如果是文件上传对象，直接使用
            if hasattr(file_obj, 'read'):
                # 保存当前位置，以便后续可能需要重新读取
                position = file_obj.tell() if hasattr(file_obj, 'tell') else 0
                file_obj.seek(0)
                
                with pdf_parser.open(file_obj) as pdf:
                    text = ""
                    for page in pdf.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + "\n"
                
                # 恢复文件位置
                if hasattr(file_obj, 'seek'):
                    file_obj.seek(position)
                
                return text.strip()
            else:
                raise ValueError("文件对象无效")
                
        except Exception as e:
            raise Exception(f"PDF解析失败: {str(e)}")
    
    def _parse_docx(self, file_obj):
        """
        解析DOCX文件
        :param file_obj: 文件对象
        :return: DOCX文本内容
        """
        try:
            docx_parser = self._get_docx_parser()
            
            # 如果是文件上传对象，需要读取内容
            if hasattr(file_obj, 'read'):
                position = file_obj.tell() if hasattr(file_obj, 'tell') else 0
                file_obj.seek(0)
                content = file_obj.read()
                file_obj.seek(position)
                
                # 从字节内容创建文档
                doc = docx_parser.Document(BytesIO(content))
                
                text = ""
                for paragraph in doc.paragraphs:
                    text += paragraph.text + "\n"
                
                return text.strip()
            else:
                raise ValueError("文件对象无效")
                
        except Exception as e:
            raise Exception(f"DOCX解析失败: {str(e)}")
    
    def extract_resume_info(self, resume_text):
        """
        从简历文本中提取关键信息
        使用规则方法提取，不依赖AI
        :param resume_text: 简历文本内容
        :return: 提取的信息字典
        """
        if not resume_text or len(resume_text.strip()) < 10:
            raise ValueError("简历内容过短或为空")
        
        info = {
            'name': self._extract_name(resume_text),
            'phone': self._extract_phone(resume_text),
            'email': self._extract_email(resume_text),
            'work_years': self._extract_work_years(resume_text),
            'skills': self._extract_skills(resume_text),
            'projects': self._extract_projects(resume_text),
            'education': self._extract_education(resume_text),
            'raw_text': resume_text  # 保留原始文本供AI分析
        }
        
        return info
    
    def _extract_name(self, text):
        """
        提取姓名
        通常在简历开头，查找第一个大写的连续汉字
        """
        # 匹配中文姓名（2-4个汉字）
        patterns = [
            r'^([\u4e00-\u9fa5]{2,4})',  # 行首的中文姓名
            r'姓\s*名[：:]\s*([\u4e00-\u9fa5]{2,4})',  # 姓名：xxx
            r'姓\s*名\s*([\u4e00-\u9fa5]{2,4})',  # 姓名 xxx
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1).strip()
        
        # 返回第一行的前10个字符作为可能的姓名
        first_line = text.split('\n')[0].strip()
        if len(first_line) <= 10:
            return first_line
        
        return "未识别"
    
    def _extract_phone(self, text):
        """
        提取手机号
        匹配中国大陆手机号格式
        """
        # 中国大陆手机号正则
        pattern = r'1[3-9]\d{9}'
        match = re.search(pattern, text)
        
        if match:
            return match.group()
        
        # 匹配带分隔符的手机号
        pattern2 = r'1[3-9]\d[\s\-]?\d{4}[\s\-]?\d{4}'
        match2 = re.search(pattern2, text)
        
        if match2:
            return match2.group().replace(' ', '').replace('-', '')
        
        return ""
    
    def _extract_email(self, text):
        """
        提取邮箱
        """
        pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        match = re.search(pattern, text)
        
        if match:
            return match.group().lower()
        
        return ""
    
    def _extract_work_years(self, text):
        """
        提取工作年限
        """
        patterns = [
            r'(\d+)\s*年.*经验',
            r'经验\s*(\d+)\s*年',
            r'(\d+)\s*年.*工作',
            r'工作\s*(\d+)\s*年',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return int(match.group(1))
        
        return 0
    
    def _extract_skills(self, text):
        """
        提取技能列表
        查找常见的技能关键词
        """
        # 常见技能关键词库
        skill_keywords = {
            '编程语言': ['Python', 'Java', 'JavaScript', 'C++', 'C#', 'Go', 'Rust', 'PHP', 'Ruby', 'Swift'],
            '框架': ['Flask', 'Django', 'Spring', 'React', 'Vue', 'Angular', 'Node.js', 'Express', 'FastAPI'],
            '数据库': ['MySQL', 'PostgreSQL', 'MongoDB', 'Redis', 'Oracle', 'SQL Server', 'SQLite'],
            '工具': ['Git', 'Docker', 'Kubernetes', 'Jenkins', 'Linux', 'Nginx', 'AWS', 'Azure'],
            'AI/ML': ['TensorFlow', 'PyTorch', 'Keras', 'Scikit-learn', 'Pandas', 'NumPy', '机器学习', '深度学习'],
            '其他': ['HTML', 'CSS', 'REST API', '微服务', '云计算', '大数据', 'Spark', 'Hadoop']
        }
        
        found_skills = []
        text_lower = text.lower()
        
        for category, skills in skill_keywords.items():
            for skill in skills:
                # 不区分大小写匹配
                if skill.lower() in text_lower:
                    if skill not in found_skills:
                        found_skills.append(skill)
        
        return found_skills
    
    def _extract_projects(self, text):
        """
        提取项目经历
        查找项目相关的段落
        """
        projects = []
        
        # 常见的项目标题模式
        patterns = [
            r'项目[一二三四五六七八九十\d]+[：:]\s*([^\n]+)',
            r'项目名称[：:]\s*([^\n]+)',
            r'项目经历[：:]\s*([^\n]+)',
        ]
        
        lines = text.split('\n')
        current_project = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # 检查是否是项目标题
            is_project_title = False
            for pattern in patterns:
                if re.search(pattern, line):
                    is_project_title = True
                    break
            
            # 检查是否包含项目相关的关键词
            project_keywords = ['项目', '负责', '开发', '设计', '实现', '参与']
            if any(kw in line for kw in project_keywords):
                is_project_title = True
            
            if is_project_title:
                if current_project:
                    projects.append('\n'.join(current_project))
                current_project = [line]
            elif current_project and len(line) > 10:
                current_project.append(line)
        
        # 添加最后一个项目
        if current_project:
            projects.append('\n'.join(current_project))
        
        # 如果没有找到明确的段落，返回前几行
        if not projects and len(text) > 100:
            projects = text.split('\n')[:5]
        
        return projects[:5]  # 最多返回5个项目
    
    def _extract_education(self, text):
        """
        提取教育经历
        """
        patterns = [
            r'([\u4e00-\u9fa5]+[\u4e00-\u9fa5\d]*大学|[\u4e00-\u9fa5]+[\u4e00-\u9fa5\d]*学院)',
            r'学历[：:]\s*([^\n]+)',
            r'教育背景[：:]\s*([^\n]+)',
        ]
        
        education_lines = []
        lines = text.split('\n')
        
        for line in lines:
            line = line.strip()
            # 检查是否包含教育相关的关键词
            edu_keywords = ['大学', '学院', '学历', '毕业', '硕士', '本科', '博士', '学士', '研究生']
            if any(kw in line for kw in edu_keywords):
                education_lines.append(line)
        
        return '\n'.join(education_lines[:3]) if education_lines else ""
