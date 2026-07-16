#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
面试邀请服务 - InterviewInvitationService
负责HR面试邀请的业务逻辑
"""

from datetime import datetime

from models.interview_invitation import InterviewInvitation
from models.candidate import Candidate
from models.job import Job
from models.user import User
from models.resume import Resume
from core.logger import StructuredLogger
from services.workflow.candidate_workflow_service import candidate_workflow_service

logger = StructuredLogger('interview-invitation-service')


class InterviewInvitationService:
    """面试邀请服务"""

    def create_invitation(self, hr_id, candidate_id, job_id, data):
        """
        创建面试邀请
        
        参数:
            hr_id: HR用户ID
            candidate_id: 候选人ID
            job_id: 岗位ID
            data: {
                interview_title: 面试标题
                interview_time: 面试时间 (ISO格式字符串)
                interview_platform: 面试平台
                meeting_url: 会议链接
                message: 邀请说明
            }
        
        返回:
            {'success': bool, 'message': str, 'invitation': dict}
        """
        try:
            candidate = Candidate.get_by_id(candidate_id)
            if not candidate:
                return {'success': False, 'message': '候选人不存在'}

            job = Job.get_by_id(job_id)
            if not job:
                return {'success': False, 'message': '岗位不存在'}

            hr = User.get_by_id(hr_id)
            if not hr or not hr.is_hr():
                return {'success': False, 'message': 'HR用户不存在或无权限'}

            # 确定绑定的简历：优先使用HR指定的resume_id，否则默认选最新简历
            resume_id = data.get('resume_id')
            if resume_id:
                resume = Resume.get_by_id(resume_id)
                if not resume or resume.candidate_id != candidate_id:
                    return {'success': False, 'message': '指定的简历不存在或不属于该候选人'}
            else:
                latest_resume = Resume.query.filter_by(
                    candidate_id=candidate_id
                ).order_by(Resume.created_at.desc()).first()
                resume_id = latest_resume.id if latest_resume else None

            interview_time = None
            if data.get('interview_time'):
                try:
                    interview_time = datetime.fromisoformat(data['interview_time'].replace('Z', '+00:00'))
                except (ValueError, TypeError):
                    pass

            invitation = InterviewInvitation(
                candidate_id=candidate_id,
                job_id=job_id,
                hr_id=hr_id,
                resume_id=resume_id,
                interview_title=data.get('interview_title', f'面试邀请 - {job.title}'),
                interview_time=interview_time,
                interview_platform=data.get('interview_platform'),
                meeting_url=data.get('meeting_url'),
                message=data.get('message'),
                status=InterviewInvitation.STATUS_PENDING,
                candidate_response=InterviewInvitation.RESPONSE_PENDING
            )
            invitation.save()

            try:
                candidate_workflow_service.update_interview_stage(candidate_id, 'invited')
                logger.info(f'Workflow更新: interview_stage=invited, candidate_id={candidate_id}')
            except Exception as e:
                logger.error(f'Workflow更新失败: {str(e)}')

            logger.info('创建面试邀请成功', extra={
                'invitation_id': invitation.id,
                'hr_id': hr_id,
                'candidate_id': candidate_id,
                'job_id': job_id
            })

            return {
                'success': True,
                'message': '面试邀请已发送',
                'invitation': invitation.to_detail_dict()
            }

        except Exception as e:
            logger.error('创建面试邀请失败', extra={
                'hr_id': hr_id,
                'candidate_id': candidate_id,
                'job_id': job_id,
                'error': str(e)
            })
            return {'success': False, 'message': f'创建面试邀请失败: {str(e)}'}

    def get_invitations_by_hr(self, hr_id, status=None):
        """
        获取HR创建的面试邀请列表

        参数:
            hr_id: HR用户ID
            status: 状态筛选（可选）

        返回:
            {'success': bool, 'invitations': list}
        """
        try:
            if status:
                invitations = InterviewInvitation.get_by_hr_and_status(hr_id, status)
            else:
                invitations = InterviewInvitation.get_by_hr(hr_id)

            return {
                'success': True,
                'invitations': [inv.to_detail_dict() for inv in invitations]
            }

        except Exception as e:
            logger.error('获取面试邀请列表失败', extra={
                'hr_id': hr_id,
                'error': str(e)
            })
            return {'success': False, 'message': f'获取面试邀请列表失败: {str(e)}'}

    def get_candidate_resumes(self, candidate_id):
        """
        获取候选人的所有简历列表（供HR创建邀请时选择）

        参数:
            candidate_id: 候选人ID

        返回:
            {'success': bool, 'resumes': list}
        """
        try:
            resumes = Resume.query.filter_by(
                candidate_id=candidate_id
            ).order_by(Resume.created_at.desc()).all()

            return {
                'success': True,
                'resumes': [{
                    'id': r.id,
                    'file_name': r.file_name,
                    'file_type': r.file_type,
                    'status': r.status,
                    'created_at': r.created_at.isoformat() if r.created_at else None,
                    'is_latest': idx == 0
                } for idx, r in enumerate(resumes)]
            }

        except Exception as e:
            logger.error('获取候选人简历列表失败', extra={
                'candidate_id': candidate_id,
                'error': str(e)
            })
            return {'success': False, 'message': f'获取简历列表失败: {str(e)}'}

    def get_invitation_by_id(self, hr_id, invitation_id):
        """
        获取面试邀请详情（HR视角）
        
        参数:
            hr_id: HR用户ID
            invitation_id: 邀请ID
        
        返回:
            {'success': bool, 'invitation': dict}
        """
        try:
            invitation = InterviewInvitation.get_by_id(invitation_id)
            if not invitation:
                return {'success': False, 'message': '邀请不存在'}

            if invitation.hr_id != hr_id:
                return {'success': False, 'message': '无权限查看此邀请'}

            return {
                'success': True,
                'invitation': invitation.to_detail_dict()
            }

        except Exception as e:
            logger.error('获取面试邀请详情失败', extra={
                'hr_id': hr_id,
                'invitation_id': invitation_id,
                'error': str(e)
            })
            return {'success': False, 'message': f'获取面试邀请详情失败: {str(e)}'}

    def update_invitation(self, hr_id, invitation_id, data):
        """
        更新面试邀请信息（HR视角）
        
        参数:
            hr_id: HR用户ID
            invitation_id: 邀请ID
            data: 更新数据
        
        返回:
            {'success': bool, 'message': str, 'invitation': dict}
        """
        try:
            invitation = InterviewInvitation.get_by_id(invitation_id)
            if not invitation:
                return {'success': False, 'message': '邀请不存在'}

            if invitation.hr_id != hr_id:
                return {'success': False, 'message': '无权限修改此邀请'}

            if invitation.is_completed() or invitation.is_cancelled():
                return {'success': False, 'message': '已完成或已取消的邀请无法修改'}

            if 'interview_time' in data and data['interview_time']:
                try:
                    data['interview_time'] = datetime.fromisoformat(data['interview_time'].replace('Z', '+00:00'))
                except (ValueError, TypeError):
                    data.pop('interview_time', None)

            invitation.update(**data)

            logger.info('更新面试邀请成功', extra={
                'invitation_id': invitation_id,
                'hr_id': hr_id
            })

            return {
                'success': True,
                'message': '面试邀请已更新',
                'invitation': invitation.to_detail_dict()
            }

        except Exception as e:
            logger.error('更新面试邀请失败', extra={
                'hr_id': hr_id,
                'invitation_id': invitation_id,
                'error': str(e)
            })
            return {'success': False, 'message': f'更新面试邀请失败: {str(e)}'}

    def update_status(self, hr_id, invitation_id, new_status):
        """
        更新面试状态（HR视角）
        
        参数:
            hr_id: HR用户ID
            invitation_id: 邀请ID
            new_status: 新状态
        
        返回:
            {'success': bool, 'message': str, 'invitation': dict}
        """
        try:
            invitation = InterviewInvitation.get_by_id(invitation_id)
            if not invitation:
                return {'success': False, 'message': '邀请不存在'}

            if invitation.hr_id != hr_id:
                return {'success': False, 'message': '无权限修改此邀请'}

            if not invitation.can_update_status(new_status):
                return {'success': False, 'message': f'无法从状态 "{invitation.status}" 转换为 "{new_status}"'}

            update_data = {'status': new_status}
            if new_status in [InterviewInvitation.STATUS_COMPLETED, InterviewInvitation.STATUS_CANCELLED]:
                update_data['is_archived'] = True
            else:
                update_data['is_archived'] = False

            invitation.update(**update_data)

            logger.info('更新面试状态成功', extra={
                'invitation_id': invitation_id,
                'hr_id': hr_id,
                'old_status': invitation.status,
                'new_status': new_status
            })

            return {
                'success': True,
                'message': f'面试状态已更新为 {InterviewInvitation.STATUS_LABELS.get(new_status, new_status)}',
                'invitation': invitation.to_detail_dict()
            }

        except Exception as e:
            logger.error('更新面试状态失败', extra={
                'hr_id': hr_id,
                'invitation_id': invitation_id,
                'new_status': new_status,
                'error': str(e)
            })
            return {'success': False, 'message': f'更新面试状态失败: {str(e)}'}

    def cancel_invitation(self, hr_id, invitation_id):
        """
        取消面试邀请（HR视角）
        
        参数:
            hr_id: HR用户ID
            invitation_id: 邀请ID
        
        返回:
            {'success': bool, 'message': str}
        """
        try:
            invitation = InterviewInvitation.get_by_id(invitation_id)
            if not invitation:
                return {'success': False, 'message': '邀请不存在'}

            if invitation.hr_id != hr_id:
                return {'success': False, 'message': '无权限取消此邀请'}

            if invitation.is_completed() or invitation.is_cancelled():
                return {'success': False, 'message': '已完成或已取消的邀请无法再次取消'}

            invitation.update(status=InterviewInvitation.STATUS_CANCELLED, is_archived=True)

            logger.info('取消面试邀请成功', extra={
                'invitation_id': invitation_id,
                'hr_id': hr_id
            })

            return {
                'success': True,
                'message': '面试邀请已取消'
            }

        except Exception as e:
            logger.error('取消面试邀请失败', extra={
                'hr_id': hr_id,
                'invitation_id': invitation_id,
                'error': str(e)
            })
            return {'success': False, 'message': f'取消面试邀请失败: {str(e)}'}

    def archive_invitation(self, hr_id, invitation_id):
        """
        归档面试邀请
        
        参数:
            hr_id: HR用户ID
            invitation_id: 邀请ID
        
        返回:
            {'success': bool, 'message': str}
        """
        try:
            invitation = InterviewInvitation.get_by_id(invitation_id)
            if not invitation:
                return {'success': False, 'message': '邀请不存在'}

            if invitation.hr_id != hr_id:
                return {'success': False, 'message': '无权限归档此邀请'}

            if not invitation.is_completed() and not invitation.is_cancelled():
                return {'success': False, 'message': '只有已完成或已取消的邀请才能归档'}

            invitation.update(is_archived=True)

            logger.info('归档面试邀请成功', extra={
                'invitation_id': invitation_id,
                'hr_id': hr_id
            })

            return {
                'success': True,
                'message': '面试邀请已归档'
            }

        except Exception as e:
            logger.error('归档面试邀请失败', extra={
                'hr_id': hr_id,
                'invitation_id': invitation_id,
                'error': str(e)
            })
            return {'success': False, 'message': f'归档面试邀请失败: {str(e)}'}

    def delete_archived_invitation(self, hr_id, invitation_id):
        """
        删除已归档的面试邀请（软删除）
        
        参数:
            hr_id: HR用户ID
            invitation_id: 邀请ID
        
        返回:
            {'success': bool, 'message': str}
        """
        try:
            invitation = InterviewInvitation.get_by_id(invitation_id)
            if not invitation:
                return {'success': False, 'message': '邀请不存在'}

            if invitation.hr_id != hr_id:
                return {'success': False, 'message': '无权限删除此邀请'}

            if not invitation.is_archived:
                return {'success': False, 'message': '只能删除归档记录'}

            invitation.update(is_deleted=True)

            logger.info('删除归档面试邀请成功', extra={
                'invitation_id': invitation_id,
                'hr_id': hr_id
            })

            return {
                'success': True,
                'message': '面试记录已删除'
            }

        except Exception as e:
            logger.error('删除归档面试邀请失败', extra={
                'hr_id': hr_id,
                'invitation_id': invitation_id,
                'error': str(e)
            })
            return {'success': False, 'message': f'删除归档面试邀请失败: {str(e)}'}

    def get_archived_invitations_by_hr(self, hr_id):
        """
        获取HR已归档的面试邀请列表
        
        参数:
            hr_id: HR用户ID
        
        返回:
            {'success': bool, 'invitations': list}
        """
        try:
            invitations = InterviewInvitation.get_archived_by_hr(hr_id)

            return {
                'success': True,
                'invitations': [inv.to_detail_dict() for inv in invitations]
            }

        except Exception as e:
            logger.error('获取归档面试邀请列表失败', extra={
                'hr_id': hr_id,
                'error': str(e)
            })
            return {'success': False, 'message': f'获取归档面试邀请列表失败: {str(e)}'}

    def get_invitations_by_candidate(self, candidate_id):
        """
        获取候选人的面试邀请列表（Candidate视角）
        
        参数:
            candidate_id: 候选人ID
        
        返回:
            {'success': bool, 'invitations': list}
        """
        try:
            invitations = InterviewInvitation.get_by_candidate(candidate_id)

            return {
                'success': True,
                'invitations': [inv.to_detail_dict() for inv in invitations]
            }

        except Exception as e:
            logger.error('获取候选人面试邀请列表失败', extra={
                'candidate_id': candidate_id,
                'error': str(e)
            })
            return {'success': False, 'message': f'获取面试邀请列表失败: {str(e)}'}

    def get_invitation_for_candidate(self, candidate_id, invitation_id):
        """
        获取候选人的面试邀请详情（Candidate视角）
        
        参数:
            candidate_id: 候选人ID
            invitation_id: 邀请ID
        
        返回:
            {'success': bool, 'invitation': dict}
        """
        try:
            invitation = InterviewInvitation.get_by_id(invitation_id)
            if not invitation:
                return {'success': False, 'message': '邀请不存在'}

            if invitation.candidate_id != candidate_id:
                return {'success': False, 'message': '无权限查看此邀请'}

            return {
                'success': True,
                'invitation': invitation.to_detail_dict()
            }

        except Exception as e:
            logger.error('获取候选人面试邀请详情失败', extra={
                'candidate_id': candidate_id,
                'invitation_id': invitation_id,
                'error': str(e)
            })
            return {'success': False, 'message': f'获取面试邀请详情失败: {str(e)}'}

    def accept_invitation(self, candidate_id, invitation_id):
        """
        候选人接受面试邀请
        
        参数:
            candidate_id: 候选人ID
            invitation_id: 邀请ID
        
        返回:
            {'success': bool, 'message': str}
        """
        try:
            invitation = InterviewInvitation.get_by_id(invitation_id)
            if not invitation:
                return {'success': False, 'message': '邀请不存在'}

            if invitation.candidate_id != candidate_id:
                return {'success': False, 'message': '无权限操作此邀请'}

            if invitation.status != InterviewInvitation.STATUS_PENDING or invitation.candidate_response != InterviewInvitation.RESPONSE_PENDING:
                return {'success': False, 'message': '当前状态不允许接受'}

            invitation.update(status=InterviewInvitation.STATUS_ACCEPTED, candidate_response=InterviewInvitation.RESPONSE_ACCEPTED, is_archived=False)

            logger.info('候选人接受面试邀请', extra={
                'invitation_id': invitation_id,
                'candidate_id': candidate_id
            })

            return {
                'success': True,
                'message': '已接受面试邀请'
            }

        except Exception as e:
            logger.error('候选人接受面试邀请失败', extra={
                'candidate_id': candidate_id,
                'invitation_id': invitation_id,
                'error': str(e)
            })
            return {'success': False, 'message': f'接受面试邀请失败: {str(e)}'}

    def reject_invitation(self, candidate_id, invitation_id):
        """
        候选人拒绝面试邀请
        
        参数:
            candidate_id: 候选人ID
            invitation_id: 邀请ID
        
        返回:
            {'success': bool, 'message': str}
        """
        try:
            invitation = InterviewInvitation.get_by_id(invitation_id)
            if not invitation:
                return {'success': False, 'message': '邀请不存在'}

            if invitation.candidate_id != candidate_id:
                return {'success': False, 'message': '无权限操作此邀请'}

            if invitation.status != InterviewInvitation.STATUS_PENDING or invitation.candidate_response != InterviewInvitation.RESPONSE_PENDING:
                return {'success': False, 'message': '当前状态不允许拒绝'}

            invitation.update(candidate_response=InterviewInvitation.RESPONSE_REJECTED, is_archived=True)

            logger.info('候选人拒绝面试邀请', extra={
                'invitation_id': invitation_id,
                'candidate_id': candidate_id
            })

            return {
                'success': True,
                'message': '已拒绝面试邀请'
            }

        except Exception as e:
            logger.error('候选人拒绝面试邀请失败', extra={
                'candidate_id': candidate_id,
                'invitation_id': invitation_id,
                'error': str(e)
            })
            return {'success': False, 'message': f'拒绝面试邀请失败: {str(e)}'}

    def get_invitation_stats_by_hr(self, hr_id):
        """
        获取HR的面试邀请统计
        
        参数:
            hr_id: HR用户ID
        
        返回:
            {'success': bool, 'stats': dict}
        """
        try:
            invitations = InterviewInvitation.get_by_hr(hr_id)
            archived_invitations = InterviewInvitation.get_archived_by_hr(hr_id)
            
            stats = {
                'total': len(invitations) + len(archived_invitations),
                'pending': len([inv for inv in invitations if inv.is_pending()]),
                'scheduled': len([inv for inv in invitations if inv.is_scheduled()]),
                'ongoing': len([inv for inv in invitations if inv.is_ongoing()]),
                'completed': len([inv for inv in invitations if inv.is_completed()]),
                'cancelled': len([inv for inv in invitations if inv.is_cancelled()]),
                'archived': len(archived_invitations)
            }

            return {
                'success': True,
                'stats': stats
            }

        except Exception as e:
            logger.error('获取面试邀请统计失败', extra={
                'hr_id': hr_id,
                'error': str(e)
            })
            return {'success': False, 'message': f'获取面试邀请统计失败: {str(e)}'}


interview_invitation_service = InterviewInvitationService()