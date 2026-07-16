#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HR岗位管理服务 (JobService)
Phase 4.2: HR岗位管理中心

职责:
  - 岗位CRUD
  - 岗位状态管理（发布/关闭）
  - 仅负责HR端岗位管理，不涉及匹配、候选人等业务

禁止:
  - 调用ResumeService
  - 读取Candidate简历
  - 岗位匹配/推荐
"""

import json
from models.job import Job
from core.logger import StructuredLogger

logger = StructuredLogger('hr-job-service')


class JobService:
    """HR岗位管理服务"""

    def create_job(self, hr_id: int, data: dict) -> dict:
        """
        创建岗位

        Args:
            hr_id: HR用户ID
            data: 岗位数据 {title, department, description, required_skills, experience, education}

        Returns:
            {'success': bool, 'message': str, 'job': dict}
        """
        try:
            title = (data.get('title') or '').strip()
            if not title:
                return {'success': False, 'message': '岗位名称不能为空'}

            required_skills = data.get('required_skills')
            if isinstance(required_skills, list):
                required_skills = json.dumps(required_skills, ensure_ascii=False)

            job = Job(
                hr_id=hr_id,
                title=title,
                department=data.get('department', ''),
                description=data.get('description', ''),
                required_skills=required_skills or '',
                experience=data.get('experience', ''),
                education=data.get('education', ''),
                status=Job.STATUS_DRAFT
            )
            job.save()

            logger.info('岗位创建成功', extra={
                'hr_id': hr_id,
                'job_id': job.id,
                'title': job.title
            })

            return {
                'success': True,
                'message': '岗位创建成功',
                'job': job.to_dict()
            }

        except Exception as e:
            logger.error('岗位创建异常', extra={'hr_id': hr_id, 'error': str(e)})
            return {'success': False, 'message': f'岗位创建异常: {str(e)}'}

    def get_job_list(self, hr_id: int, status: str = None, keyword: str = None) -> dict:
        """
        获取HR的岗位列表

        Args:
            hr_id: HR用户ID
            status: 筛选状态（可选）
            keyword: 搜索关键词（可选）

        Returns:
            {'success': bool, 'jobs': list}
        """
        try:
            query = Job.query.filter_by(hr_id=hr_id)

            if status:
                query = query.filter_by(status=status)

            if keyword:
                keyword = keyword.strip()
                query = query.filter(
                    Job.title.contains(keyword) |
                    Job.description.contains(keyword) |
                    Job.department.contains(keyword)
                )

            jobs = query.order_by(Job.updated_at.desc()).all()

            job_list = []
            for job in jobs:
                job_dict = job.to_simple_dict()
                if job.required_skills:
                    try:
                        job_dict['required_skills'] = json.loads(job.required_skills)
                    except (json.JSONDecodeError, TypeError):
                        job_dict['required_skills'] = []
                else:
                    job_dict['required_skills'] = []
                job_list.append(job_dict)

            return {
                'success': True,
                'jobs': job_list
            }

        except Exception as e:
            logger.error('获取岗位列表异常', extra={'hr_id': hr_id, 'error': str(e)})
            return {'success': False, 'message': f'获取岗位列表异常: {str(e)}', 'jobs': []}

    def get_job_detail(self, hr_id: int, job_id: int) -> dict:
        """
        获取岗位详情

        Args:
            hr_id: HR用户ID
            job_id: 岗位ID

        Returns:
            {'success': bool, 'job': dict}
        """
        try:
            job = Job.get_by_id(job_id)
            if job is None:
                return {'success': False, 'message': '岗位不存在'}

            if job.hr_id != hr_id:
                logger.warning('越权访问岗位', extra={
                    'hr_id': hr_id,
                    'job_id': job_id,
                    'job_hr_id': job.hr_id
                })
                return {'success': False, 'message': '无权访问该岗位'}

            job_dict = job.to_dict()
            if job.required_skills:
                try:
                    job_dict['required_skills'] = json.loads(job.required_skills)
                except (json.JSONDecodeError, TypeError):
                    job_dict['required_skills'] = []
            else:
                job_dict['required_skills'] = []

            return {
                'success': True,
                'job': job_dict
            }

        except Exception as e:
            logger.error('获取岗位详情异常', extra={'hr_id': hr_id, 'job_id': job_id, 'error': str(e)})
            return {'success': False, 'message': f'获取岗位详情异常: {str(e)}'}

    def update_job(self, hr_id: int, job_id: int, data: dict) -> dict:
        """
        更新岗位

        Args:
            hr_id: HR用户ID
            job_id: 岗位ID
            data: 更新数据

        Returns:
            {'success': bool, 'message': str, 'job': dict}
        """
        try:
            job = Job.get_by_id(job_id)
            if job is None:
                return {'success': False, 'message': '岗位不存在'}

            if job.hr_id != hr_id:
                logger.warning('越权更新岗位', extra={
                    'hr_id': hr_id,
                    'job_id': job_id
                })
                return {'success': False, 'message': '无权操作该岗位'}

            update_data = {}
            if 'title' in data:
                title = data['title'].strip()
                if not title:
                    return {'success': False, 'message': '岗位名称不能为空'}
                update_data['title'] = title

            if 'department' in data:
                update_data['department'] = data['department']
            if 'description' in data:
                update_data['description'] = data['description']
            if 'experience' in data:
                update_data['experience'] = data['experience']
            if 'education' in data:
                update_data['education'] = data['education']

            if 'required_skills' in data:
                skills = data['required_skills']
                if isinstance(skills, list):
                    update_data['required_skills'] = json.dumps(skills, ensure_ascii=False)
                else:
                    update_data['required_skills'] = skills or ''

            job.update(**update_data)

            logger.info('岗位更新成功', extra={
                'hr_id': hr_id,
                'job_id': job_id,
                'updated_fields': list(update_data.keys())
            })

            return {
                'success': True,
                'message': '岗位更新成功',
                'job': job.to_dict()
            }

        except Exception as e:
            logger.error('岗位更新异常', extra={'hr_id': hr_id, 'job_id': job_id, 'error': str(e)})
            return {'success': False, 'message': f'岗位更新异常: {str(e)}'}

    def delete_job(self, hr_id: int, job_id: int) -> dict:
        """
        删除岗位

        Args:
            hr_id: HR用户ID
            job_id: 岗位ID

        Returns:
            {'success': bool, 'message': str}
        """
        try:
            job = Job.get_by_id(job_id)
            if job is None:
                return {'success': False, 'message': '岗位不存在'}

            if job.hr_id != hr_id:
                logger.warning('越权删除岗位', extra={
                    'hr_id': hr_id,
                    'job_id': job_id
                })
                return {'success': False, 'message': '无权操作该岗位'}

            from models.db import db
            db.session.delete(job)
            db.session.commit()

            logger.info('岗位删除成功', extra={
                'hr_id': hr_id,
                'job_id': job_id,
                'title': job.title
            })

            return {'success': True, 'message': '岗位删除成功'}

        except Exception as e:
            logger.error('岗位删除异常', extra={'hr_id': hr_id, 'job_id': job_id, 'error': str(e)})
            return {'success': False, 'message': f'岗位删除异常: {str(e)}'}

    def publish_job(self, hr_id: int, job_id: int) -> dict:
        """
        发布岗位

        Args:
            hr_id: HR用户ID
            job_id: 岗位ID

        Returns:
            {'success': bool, 'message': str, 'job': dict}
        """
        try:
            job = Job.get_by_id(job_id)
            if job is None:
                return {'success': False, 'message': '岗位不存在'}

            if job.hr_id != hr_id:
                return {'success': False, 'message': '无权操作该岗位'}

            if job.is_published():
                return {'success': False, 'message': '岗位已处于发布状态'}

            job.update(status=Job.STATUS_PUBLISHED)

            logger.info('岗位发布成功', extra={
                'hr_id': hr_id,
                'job_id': job_id,
                'title': job.title
            })

            return {
                'success': True,
                'message': '岗位发布成功',
                'job': job.to_dict()
            }

        except Exception as e:
            logger.error('岗位发布异常', extra={'hr_id': hr_id, 'job_id': job_id, 'error': str(e)})
            return {'success': False, 'message': f'岗位发布异常: {str(e)}'}

    def close_job(self, hr_id: int, job_id: int) -> dict:
        """
        关闭岗位

        Args:
            hr_id: HR用户ID
            job_id: 岗位ID

        Returns:
            {'success': bool, 'message': str, 'job': dict}
        """
        try:
            job = Job.get_by_id(job_id)
            if job is None:
                return {'success': False, 'message': '岗位不存在'}

            if job.hr_id != hr_id:
                return {'success': False, 'message': '无权操作该岗位'}

            if job.is_closed():
                return {'success': False, 'message': '岗位已处于关闭状态'}

            job.update(status=Job.STATUS_CLOSED)

            logger.info('岗位关闭成功', extra={
                'hr_id': hr_id,
                'job_id': job_id,
                'title': job.title
            })

            return {
                'success': True,
                'message': '岗位关闭成功',
                'job': job.to_dict()
            }

        except Exception as e:
            logger.error('岗位关闭异常', extra={'hr_id': hr_id, 'job_id': job_id, 'error': str(e)})
            return {'success': False, 'message': f'岗位关闭异常: {str(e)}'}

    def get_stats(self, hr_id: int) -> dict:
        """
        获取岗位统计数据

        Args:
            hr_id: HR用户ID

        Returns:
            {'success': bool, 'stats': dict}
        """
        try:
            jobs = Job.get_by_hr(hr_id)
            stats = {
                'total': len(jobs),
                'draft': sum(1 for j in jobs if j.is_draft()),
                'published': sum(1 for j in jobs if j.is_published()),
                'closed': sum(1 for j in jobs if j.is_closed())
            }
            return {'success': True, 'stats': stats}
        except Exception as e:
            logger.error('获取岗位统计异常', extra={'hr_id': hr_id, 'error': str(e)})
            return {'success': False, 'stats': {'total': 0, 'draft': 0, 'published': 0, 'closed': 0}}


job_service = JobService()
