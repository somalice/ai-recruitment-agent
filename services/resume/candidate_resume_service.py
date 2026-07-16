#!/usr/bin/env python3
# -*- coding: utf-8 -*-


import os
import json
import uuid

from models.base_model import db
from models.resume import Resume, ResumeReport
from models.candidate import Candidate
from tools.ocr_tool import OCRTool
from tools.resume_parser_tool import ResumeParserTool
from tools.vector_search_tool import VectorSearchTool
from services.common.deepseek_service import DeepSeekService
from services.workflow.candidate_workflow_service import candidate_workflow_service


class CandidateResumeService:
    
    def __init__(self):
        self.ocr_tool = OCRTool()
        self.parser_tool = ResumeParserTool()
        self.vector_tool = VectorSearchTool()
        self.ai_service = DeepSeekService()
        self._ensure_resume_dir()
    
    def _ensure_resume_dir(self):
        resume_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'resumes')
        os.makedirs(resume_dir, exist_ok=True)
    
    def _get_resume_dir(self):
        return os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'resumes')
    
    def upload_resume(self, file_obj, file_name, candidate_id):
        file_ext = file_name.rsplit('.', 1)[-1].lower() if '.' in file_name else ''
        if file_ext not in ['pdf', 'docx', 'doc']:
            return {'success': False, 'error': '不支持的文件格式，仅支持PDF和DOCX'}
        
        try:
            file_bytes = file_obj.read()
            storage_name = f"{uuid.uuid4()}.{file_ext}"
            storage_path = os.path.join(self._get_resume_dir(), storage_name)
            
            with open(storage_path, 'wb') as f:
                f.write(file_bytes)
            
            resume = Resume(
                candidate_id=candidate_id,
                file_name=file_name,
                file_path=storage_path,
                file_type=file_ext,
                status=Resume.STATUS_UPLOADED
            )
            resume.save()
            
            print(f"[ResumeService] 简历上传成功: id={resume.id}, file={file_name}")
            try:
                candidate_workflow_service.update_resume_stage(candidate_id, 'uploaded')
                print(f"[ResumeService] Workflow更新: resume_stage=uploaded, candidate_id={candidate_id}")
            except Exception as e:
                print(f"[ResumeService] Workflow更新失败: {str(e)}")
            return {'success': True, 'resume_id': resume.id, 'message': '文件上传成功'}
        
        except Exception as e:
            print(f"[ResumeService] 上传失败: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def process_resume(self, resume_id):
        print(f"[ResumeService] 开始处理简历: {resume_id}")
        
        try:
            resume = Resume.get_by_id(resume_id)
            if not resume:
                print(f"[ResumeService] 简历不存在: {resume_id}")
                return {'success': False, 'error': '简历不存在'}
            
            with open(resume.file_path, 'rb') as f:
                file_bytes = f.read()
            
            self._run_processing_pipeline(resume, file_bytes)
            
            resume = Resume.get_by_id(resume_id)
            resume.update(status=Resume.STATUS_COMPLETED)
            print(f"[ResumeService] 简历处理完成: {resume_id}")
            
            try:
                candidate_workflow_service.update_resume_stage(candidate_id, 'ready')
                print(f"[ResumeService] Workflow更新: resume_stage=ready, candidate_id={candidate_id}")
            except Exception as e:
                print(f"[ResumeService] Workflow更新失败: {str(e)}")
            
            return {'success': True, 'resume_id': resume_id, 'message': '处理完成'}
        
        except Exception as e:
            print(f"[ResumeService] 处理失败: {resume_id}, error={str(e)}")
            import traceback
            traceback.print_exc()
            try:
                resume = Resume.get_by_id(resume_id)
                if resume:
                    resume.update(status=Resume.STATUS_FAILED)
            except:
                pass
            return {'success': False, 'error': str(e)}
    
    def _run_processing_pipeline(self, resume, file_bytes):
        print(f"[ResumeService] 步骤1: OCR识别")
        ocr_text = self._step_ocr(resume, file_bytes)
        print(f"[ResumeService] OCR完成, 文本长度: {len(ocr_text)}")
        
        print(f"[ResumeService] 步骤2: 简历解析")
        parsed_info = self._step_parse(resume, ocr_text)
        print(f"[ResumeService] 解析完成, 姓名: {parsed_info.get('name', '未知')}")
        
        print(f"[ResumeService] 步骤3: 结构化处理")
        self._step_structure(resume, parsed_info)
        print(f"[ResumeService] 结构化完成")
        
        print(f"[ResumeService] 步骤4: Embedding生成")
        self._step_embedding(resume)
        print(f"[ResumeService] Embedding完成")
        
        print(f"[ResumeService] 步骤5: AI分析报告")
        self._step_analysis(resume)
        print(f"[ResumeService] 分析报告生成完成")
    
    def _step_ocr(self, resume, file_bytes):
        resume = Resume.get_by_id(resume.id)
        resume.update(status=Resume.STATUS_OCR)
        
        result = self.ocr_tool.execute(file_bytes=file_bytes, file_type=resume.file_type)
        
        if result.get('success'):
            text_content = result.get('text_content', '')
            resume = Resume.get_by_id(resume.id)
            resume.update(raw_text=text_content)
            return text_content
        else:
            error_msg = result.get('error', 'OCR解析失败')
            print(f"[ResumeService] OCR失败: {error_msg}")
            resume = Resume.get_by_id(resume.id)
            resume.update(raw_text='')
            return ''
    
    def _step_parse(self, resume, raw_text):
        resume = Resume.get_by_id(resume.id)
        resume.update(status=Resume.STATUS_PARSING)
        
        if not raw_text or len(raw_text.strip()) < 10:
            print("[ResumeService] 文本为空，跳过解析")
            return {
                'name': '未识别',
                'phone': '',
                'email': '',
                'work_years': 0,
                'skills': [],
                'projects': [],
                'education': ''
            }
        
        result = self.parser_tool.execute(raw_text=raw_text)
        
        if result.get('success'):
            return result
        else:
            print(f"[ResumeService] 解析失败: {result.get('error')}")
            return {
                'name': '未识别',
                'phone': '',
                'email': '',
                'work_years': 0,
                'skills': [],
                'projects': [],
                'education': ''
            }
    
    def _step_structure(self, resume, parsed_info):
        resume = Resume.get_by_id(resume.id)
        resume.update(status=Resume.STATUS_STRUCTURED)

        work_years = parsed_info.get('work_years', 0)
        work_experience = parsed_info.get('work_experience', [])

        if not work_years and work_experience:
            work_years = self._calculate_work_years_from_experience(work_experience)
            print(f"[ResumeService] Parser未提取工作年限，从工作经历计算: {work_years}年")

        resume = Resume.get_by_id(resume.id)
        resume.update(
            name=parsed_info.get('name', ''),
            phone=parsed_info.get('phone', ''),
            email=parsed_info.get('email', ''),
            work_years=work_years,
            skills=json.dumps(parsed_info.get('skills', []), ensure_ascii=False),
            projects=json.dumps(parsed_info.get('projects', []), ensure_ascii=False),
            work_experience=json.dumps(work_experience, ensure_ascii=False),
            education=parsed_info.get('education', '')
        )

    def _calculate_work_years_from_experience(self, work_experience) -> int:
        """根据工作经历自动计算工作年限（月精度，向下取整）

        支持的日期格式：
          - 2024.07 - 至今
          - 2022.03 - 2025.06
          - 2020-2023
          - 2020年-2023年
        """
        try:
            import re
            from datetime import datetime

            now = datetime.now()
            earliest = None
            latest = None

            time_pattern = (
                r'(20\d{2})[.\-/年]?\s*(\d{1,2})?[月.]?'
                r'\s*[-—~至到\s]+\s*'
                r'(20\d{2}|至今|now|present|现在)[.\-/年]?\s*(\d{1,2})?[月.]?'
            )

            for exp in work_experience:
                if not isinstance(exp, dict):
                    continue

                time_str = exp.get('time', '') or ''
                if not time_str:
                    continue

                match = re.search(time_pattern, time_str, re.IGNORECASE)
                if match:
                    start_year = int(match.group(1))
                    start_month = int(match.group(2)) if match.group(2) else 1

                    try:
                        start_date = datetime(start_year, min(max(start_month, 1), 12), 1)
                    except ValueError:
                        start_date = datetime(start_year, 1, 1)

                    if earliest is None or start_date < earliest:
                        earliest = start_date

                    end_str = match.group(3).lower()
                    if end_str in ['至今', 'now', 'present', '现在']:
                        end_date = now
                    else:
                        end_year = int(match.group(3))
                        end_month = int(match.group(4)) if match.group(4) else 12
                        try:
                            end_date = datetime(end_year, min(max(end_month, 1), 12), 1)
                        except ValueError:
                            end_date = datetime(end_year, 12, 1)

                    if latest is None or end_date > latest:
                        latest = end_date

            if earliest and latest and earliest <= latest:
                months = (latest.year - earliest.year) * 12 + (latest.month - earliest.month)
                years = months // 12
                return max(0, min(years, 50))

        except Exception as e:
            print(f"[ResumeService] 计算工作年限失败: {e}")

        return 0
    
    def _step_embedding(self, resume):
        resume = Resume.get_by_id(resume.id)
        resume.update(status=Resume.STATUS_EMBEDDING)
        
        try:
            text_for_embedding = resume.raw_text or ''
            if not text_for_embedding:
                print("[ResumeService] 无文本，跳过Embedding")
                return
            
            if hasattr(self.vector_tool, 'embeddings') and self.vector_tool.embeddings:
                embedding = self.vector_tool.embeddings.embed_query(text_for_embedding)
                resume = Resume.get_by_id(resume.id)
                resume.update(embedding_vector=json.dumps(embedding))
                print(f"[ResumeService] Embedding生成成功, 维度: {len(embedding)}")
        except Exception as e:
            print(f"[ResumeService] Embedding失败（忽略）: {str(e)}")
    
    def _step_analysis(self, resume):
        resume = Resume.get_by_id(resume.id)
        resume.update(status=Resume.STATUS_ANALYZING)

        try:
            analysis_result = self._analyze_with_ai(resume)

            if analysis_result:
                report = ResumeReport(
                    resume_id=resume.id,
                    report_type='analysis',
                    advantages=json.dumps(analysis_result.get('advantages', []), ensure_ascii=False),
                    skills_summary=analysis_result.get('skills_summary', ''),
                    project_evaluation=analysis_result.get('project_evaluation', ''),
                    career_advice=analysis_result.get('career_advice', ''),
                    analysis_text=analysis_result.get('analysis_text', ''),
                    comprehensive_score=analysis_result.get('comprehensive_score', 0),
                    skill_profile=json.dumps(analysis_result.get('skill_profile', {}), ensure_ascii=False),
                    work_experience_summary=analysis_result.get('work_experience_summary', ''),
                    project_experience_summary=analysis_result.get('project_experience_summary', ''),
                    technical_analysis=analysis_result.get('technical_analysis', ''),
                    risk_analysis=json.dumps(analysis_result.get('risk_analysis', []), ensure_ascii=False),
                    growth_suggestion=analysis_result.get('growth_suggestion', '')
                )
                report.save()
                print(f"[ResumeService] 报告保存成功: report_id={report.id}")
            else:
                print("[ResumeService] 分析结果为空，生成默认报告")
                self._generate_default_report(resume)

        except Exception as e:
            print(f"[ResumeService] AI分析失败，生成默认报告: {str(e)}")
            self._generate_default_report(resume)

    def _generate_default_report(self, resume):
        try:
            skills = []
            projects = []
            work_exp = []
            try:
                skills = json.loads(resume.skills) if resume.skills else []
            except:
                pass
            try:
                projects = json.loads(resume.projects) if resume.projects else []
            except:
                pass
            try:
                work_exp = json.loads(resume.work_experience) if resume.work_experience else []
            except:
                pass

            report = ResumeReport(
                resume_id=resume.id,
                report_type='analysis',
                advantages=json.dumps(['简历已成功上传并解析'], ensure_ascii=False),
                skills_summary=f'已识别技能：{len(skills)}项',
                project_evaluation=f'已识别项目：{len(projects)}个',
                career_advice='建议完善简历中的项目描述和技能细节，以获得更准确的分析',
                analysis_text='简历已成功上传并完成基础解析。建议补充更详细的项目经历和技能描述。',
                comprehensive_score=0,
                skill_profile=json.dumps({}),
                work_experience_summary=f'已识别工作经历：{len(work_exp)}段',
                project_experience_summary=f'已识别项目：{len(projects)}个',
                technical_analysis='技术分析待完善',
                risk_analysis=json.dumps([]),
                growth_suggestion='建议完善简历中的项目描述和技能细节'
            )
            report.save()
            print(f"[ResumeService] 默认报告保存成功: report_id={report.id}")
        except Exception as e:
            print(f"[ResumeService] 默认报告保存失败: {str(e)}")

    def _analyze_with_ai(self, resume):
        try:
            resume_text = resume.raw_text or ''
            if not resume_text:
                return None

            skills = []
            projects = []
            work_exp = []
            try:
                skills = json.loads(resume.skills) if resume.skills else []
            except:
                pass
            try:
                projects = json.loads(resume.projects) if resume.projects else []
            except:
                pass
            try:
                work_exp = json.loads(resume.work_experience) if resume.work_experience else []
            except:
                pass

            projects_text = json.dumps(projects, ensure_ascii=False, indent=2) if projects else '暂无'
            work_exp_text = json.dumps(work_exp, ensure_ascii=False, indent=2) if work_exp else '暂无'

            # 使用 Structured Resume 替代 OCR 全文
            structured_text = json.dumps({
                'basic_info': {
                    'name': resume.name or '未识别',
                    'work_years': resume.work_years,
                    'email': resume.email or '',
                    'phone': resume.phone or ''
                },
                'education': resume.education or '',
                'skills': skills,
                'work_experience': work_exp,
                'projects': projects
            }, ensure_ascii=False, indent=2)

            prompt = f"""
你是一位资深的职业顾问和人才评估专家，请对以下简历进行深度分析，生成企业级个人简历分析报告。

## 候选人信息
姓名：{resume.name or '未识别'}
工作年限：{resume.work_years}年
技能：{', '.join(skills) if skills else '暂无'}
教育背景：{resume.education or '暂无'}

## 工作经历
{work_exp_text}

## 项目经历
{projects_text}

## 结构化简历数据
{structured_text}

## 分析要求
请从以下8个维度进行深度分析：

1. **综合评分**：综合评估简历质量，给出0-100的评分（整数）
2. **技能画像**：分析技能广度、深度、技术栈完整性
3. **工作经历总结**：分析职业发展轨迹、稳定性、成长性
4. **项目经历总结**：分析项目复杂度、技术深度、个人贡献
5. **技术能力分析**：评估技术栈匹配度、技术深度、实践能力
6. **优势分析**：核心竞争力、突出优势
7. **风险分析**：潜在短板、需要注意的风险点
8. **成长建议**：职业发展建议、技能提升方向

## 输出要求
请严格按照以下JSON格式输出，不要输出任何其他内容：
{{
  "comprehensive_score": 75,
  "skill_profile": {{
    "breadth": "技能广度评价",
    "depth": "技能深度评价",
    "stack_completeness": "技术栈完整性评价"
  }},
  "work_experience_summary": "工作经历总结分析文本",
  "project_experience_summary": "项目经历总结分析文本",
  "technical_analysis": "技术能力分析文本",
  "advantages": ["优势1", "优势2", "优势3"],
  "risk_analysis": ["风险1", "风险2"],
  "growth_suggestion": "成长建议文本",
  "skills_summary": "技能总结文本",
  "project_evaluation": "项目评价文本",
  "career_advice": "职业建议文本",
  "analysis_text": "完整分析报告汇总文本"
}}

重要提示：
- 只输出JSON，不要包含markdown代码块
- 不要输出任何解释性文字
- comprehensive_score必须是0-100的整数
- advantages和risk_analysis必须是数组格式
- skill_profile必须是对象格式
- 禁止涉及岗位匹配、岗位推荐、Offer建议
- 只分析候选人自身能力
""".strip()

            response = self.ai_service.get_answer(prompt)
            clean_response = response.strip().replace("```json", "").replace("```", "")

            try:
                result = json.loads(clean_response)
                if 'comprehensive_score' not in result:
                    result['comprehensive_score'] = 0
                if 'risk_analysis' not in result:
                    result['risk_analysis'] = []
                if 'skill_profile' not in result:
                    result['skill_profile'] = {}
                if 'growth_suggestion' not in result:
                    result['growth_suggestion'] = ''
                return result
            except json.JSONDecodeError:
                return {
                    'comprehensive_score': 0,
                    'skill_profile': {},
                    'work_experience_summary': f'已识别工作经历：{len(work_exp)}段',
                    'project_experience_summary': f'已识别项目：{len(projects)}个',
                    'technical_analysis': '技术分析待完善',
                    'advantages': ['简历已成功解析'],
                    'risk_analysis': [],
                    'growth_suggestion': '建议完善简历中的项目描述和技能细节',
                    'skills_summary': f'已识别技能：{len(skills)}项',
                    'project_evaluation': f'已识别项目：{len(projects)}个',
                    'career_advice': '建议完善简历中的项目描述和技能细节',
                    'analysis_text': response
                }

        except Exception as e:
            print(f"[ResumeService] AI调用失败: {str(e)}")
            return None
    
    def get_resumes(self, candidate_id):
        resumes = Resume.get_by_candidate(candidate_id)
        return [r.to_dict() for r in resumes]
    
    def get_resume(self, resume_id, candidate_id):
        resume = Resume.get_by_id(resume_id)
        if not resume:
            return None
        if resume.candidate_id != candidate_id:
            return None
        return resume.to_dict()
    
    def get_resume_status(self, resume_id, candidate_id):
        resume = Resume.get_by_id(resume_id)
        if not resume or resume.candidate_id != candidate_id:
            return {'success': False, 'error': '简历不存在'}
        
        return {
            'success': True,
            'resume_id': resume.id,
            'status': resume.status,
            'file_name': resume.file_name,
            'created_at': resume.created_at.isoformat()
        }
    
    def get_resume_report(self, resume_id, candidate_id):
        resume = Resume.get_by_id(resume_id)
        if not resume or resume.candidate_id != candidate_id:
            return {'success': False, 'error': '简历不存在'}
        
        report = resume.reports.first()
        if report:
            return {'success': True, 'report': report.to_dict()}
        
        return {'success': False, 'error': '报告未生成'}
    
    def delete_resume(self, resume_id, candidate_id):
        resume = Resume.get_by_id(resume_id)
        if not resume:
            return {'success': False, 'error': '简历不存在'}
        if resume.candidate_id != candidate_id:
            return {'success': False, 'error': '无权访问'}
        
        try:
            if os.path.exists(resume.file_path):
                os.remove(resume.file_path)
            
            for report in resume.reports.all():
                db.session.delete(report)
            
            db.session.delete(resume)
            db.session.commit()
            
            print(f"[ResumeService] 删除成功: {resume_id}")
            return {'success': True, 'message': '删除成功'}
        except Exception as e:
            print(f"[ResumeService] 删除失败: {str(e)}")
            db.session.rollback()
            return {'success': False, 'error': str(e)}


candidate_resume_service = CandidateResumeService()