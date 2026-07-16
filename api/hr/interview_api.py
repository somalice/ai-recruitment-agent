#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HR面试管理 API
路径前缀: /api/hr/interview

Sprint 4.5: HR面试邀请与面试流程管理模块
"""

from flask import Blueprint, jsonify, request

from services.auth.auth_service import auth_service
from services.hr.interview_invitation_service import interview_invitation_service

hr_interview_bp = Blueprint('hr_interview', __name__)


@hr_interview_bp.route('', methods=['GET'])
def list_interviews():
    """
    获取HR的面试邀请列表
    
    参数:
        status: 状态筛选（可选）
    
    响应:
        {
            "success": true,
            "invitations": [...]
        }
    """
    user = auth_service.get_current_hr()
    if not user or not user.is_hr():
        return jsonify({'success': False, 'error': '未登录或无权限'}), 401

    status = request.args.get('status')
    result = interview_invitation_service.get_invitations_by_hr(user.id, status)
    
    if result['success']:
        return jsonify({
            'success': True,
            'invitations': result['invitations']
        }), 200
    else:
        return jsonify({'success': False, 'error': result['message']}), 500


@hr_interview_bp.route('/<int:invitation_id>', methods=['GET'])
def get_interview_detail(invitation_id):
    """
    获取面试邀请详情
    
    响应:
        {
            "success": true,
            "invitation": {...}
        }
    """
    user = auth_service.get_current_hr()
    if not user or not user.is_hr():
        return jsonify({'success': False, 'error': '未登录或无权限'}), 401

    result = interview_invitation_service.get_invitation_by_id(user.id, invitation_id)
    
    if result['success']:
        return jsonify({
            'success': True,
            'invitation': result['invitation']
        }), 200
    else:
        return jsonify({'success': False, 'error': result['message']}), 404


@hr_interview_bp.route('', methods=['POST'])
def create_interview():
    """
    创建面试邀请
    
    请求体:
        {
            "candidate_id": int,
            "job_id": int,
            "interview_title": str,
            "interview_time": str (ISO格式),
            "interview_platform": str,
            "meeting_url": str,
            "message": str
        }
    
    响应:
        {
            "success": true,
            "message": "面试邀请已发送",
            "invitation": {...}
        }
    """
    user = auth_service.get_current_hr()
    if not user or not user.is_hr():
        return jsonify({'success': False, 'error': '未登录或无权限'}), 401

    try:
        data = request.get_json()
        candidate_id = data.get('candidate_id')
        job_id = data.get('job_id')
        
        if not candidate_id or not job_id:
            return jsonify({'success': False, 'error': '候选人ID和岗位ID不能为空'}), 400

        result = interview_invitation_service.create_invitation(
            hr_id=user.id,
            candidate_id=candidate_id,
            job_id=job_id,
            data=data
        )

        if result['success']:
            return jsonify({
                'success': True,
                'message': result['message'],
                'invitation': result['invitation']
            }), 201
        else:
            return jsonify({'success': False, 'error': result['message']}), 400

    except Exception as e:
        return jsonify({'success': False, 'error': f'创建面试邀请失败: {str(e)}'}), 500


@hr_interview_bp.route('/<int:invitation_id>', methods=['PUT'])
def update_interview(invitation_id):
    """
    更新面试邀请信息
    
    请求体:
        {
            "interview_title": str,
            "interview_time": str (ISO格式),
            "interview_platform": str,
            "meeting_url": str,
            "message": str
        }
    
    响应:
        {
            "success": true,
            "message": "面试邀请已更新",
            "invitation": {...}
        }
    """
    user = auth_service.get_current_hr()
    if not user or not user.is_hr():
        return jsonify({'success': False, 'error': '未登录或无权限'}), 401

    try:
        data = request.get_json()
        result = interview_invitation_service.update_invitation(user.id, invitation_id, data)

        if result['success']:
            return jsonify({
                'success': True,
                'message': result['message'],
                'invitation': result['invitation']
            }), 200
        else:
            return jsonify({'success': False, 'error': result['message']}), 400

    except Exception as e:
        return jsonify({'success': False, 'error': f'更新面试邀请失败: {str(e)}'}), 500


@hr_interview_bp.route('/<int:invitation_id>/status', methods=['PUT'])
def update_interview_status(invitation_id):
    """
    更新面试状态
    
    请求体:
        {
            "status": "scheduled" | "in_progress" | "completed" | "cancelled"
        }
    
    响应:
        {
            "success": true,
            "message": "面试状态已更新",
            "invitation": {...}
        }
    """
    user = auth_service.get_current_hr()
    if not user or not user.is_hr():
        return jsonify({'success': False, 'error': '未登录或无权限'}), 401

    try:
        data = request.get_json()
        new_status = data.get('status')
        
        if not new_status:
            return jsonify({'success': False, 'error': '状态不能为空'}), 400

        result = interview_invitation_service.update_status(user.id, invitation_id, new_status)

        if result['success']:
            return jsonify({
                'success': True,
                'message': result['message'],
                'invitation': result['invitation']
            }), 200
        else:
            return jsonify({'success': False, 'error': result['message']}), 400

    except Exception as e:
        return jsonify({'success': False, 'error': f'更新面试状态失败: {str(e)}'}), 500


@hr_interview_bp.route('/<int:invitation_id>/cancel', methods=['POST'])
def cancel_interview(invitation_id):
    """
    取消面试邀请
    
    响应:
        {
            "success": true,
            "message": "面试邀请已取消"
        }
    """
    user = auth_service.get_current_hr()
    if not user or not user.is_hr():
        return jsonify({'success': False, 'error': '未登录或无权限'}), 401

    result = interview_invitation_service.cancel_invitation(user.id, invitation_id)

    if result['success']:
        return jsonify({
            'success': True,
            'message': result['message']
        }), 200
    else:
        return jsonify({'success': False, 'error': result['message']}), 400


@hr_interview_bp.route('/<int:invitation_id>/archive', methods=['PATCH'])
def archive_interview(invitation_id):
    """
    归档面试邀请
    
    响应:
        {
            "success": true,
            "message": "面试邀请已归档"
        }
    """
    user = auth_service.get_current_hr()
    if not user or not user.is_hr():
        return jsonify({'success': False, 'error': '未登录或无权限'}), 401

    result = interview_invitation_service.archive_invitation(user.id, invitation_id)

    if result['success']:
        return jsonify({
            'success': True,
            'message': result['message']
        }), 200
    else:
        return jsonify({'success': False, 'error': result['message']}), 400


@hr_interview_bp.route('/archive', methods=['GET'])
def list_archived_interviews():
    """
    获取HR已归档的面试邀请列表
    
    响应:
        {
            "success": true,
            "invitations": [...]
        }
    """
    user = auth_service.get_current_hr()
    if not user or not user.is_hr():
        return jsonify({'success': False, 'error': '未登录或无权限'}), 401

    result = interview_invitation_service.get_archived_invitations_by_hr(user.id)

    if result['success']:
        return jsonify({
            'success': True,
            'invitations': result['invitations']
        }), 200
    else:
        return jsonify({'success': False, 'error': result['message']}), 500


@hr_interview_bp.route('/archive/<int:invitation_id>', methods=['DELETE'])
def delete_archived_interview(invitation_id):
    """
    删除已归档的面试邀请
    
    响应:
        {
            "success": true,
            "message": "面试记录已删除"
        }
    """
    user = auth_service.get_current_hr()
    if not user or not user.is_hr():
        return jsonify({'success': False, 'error': '未登录或无权限'}), 401

    result = interview_invitation_service.delete_archived_invitation(user.id, invitation_id)

    if result['success']:
        return jsonify({
            'success': True,
            'message': result['message']
        }), 200
    else:
        return jsonify({'success': False, 'error': result['message']}), 400


@hr_interview_bp.route('/stats', methods=['GET'])
def get_interview_stats():
    """
    获取HR的面试邀请统计
    
    响应:
        {
            "success": true,
            "stats": {
                "total": int,
                "pending": int,
                "scheduled": int,
                "in_progress": int,
                "completed": int,
                "cancelled": int
            }
        }
    """
    user = auth_service.get_current_hr()
    if not user or not user.is_hr():
        return jsonify({'success': False, 'error': '未登录或无权限'}), 401

    result = interview_invitation_service.get_invitation_stats_by_hr(user.id)

    if result['success']:
        return jsonify({
            'success': True,
            'stats': result['stats']
        }), 200
    else:
        return jsonify({'success': False, 'error': result['message']}), 500


@hr_interview_bp.route('/candidate/<int:candidate_id>/resumes', methods=['GET'])
def get_candidate_resumes(candidate_id):
    """
    获取候选人的所有简历列表（供HR创建邀请时选择）

    响应:
        {
            "success": true,
            "resumes": [
                {"id": 1, "file_name": "xxx.pdf", "status": "completed", "is_latest": true},
                ...
            ]
        }
    """
    user = auth_service.get_current_hr()
    if not user or not user.is_hr():
        return jsonify({'success': False, 'error': '未登录或无权限'}), 401

    result = interview_invitation_service.get_candidate_resumes(candidate_id)

    if result['success']:
        return jsonify({
            'success': True,
            'resumes': result['resumes']
        }), 200
    else:
        return jsonify({'success': False, 'error': result['message']}), 500
