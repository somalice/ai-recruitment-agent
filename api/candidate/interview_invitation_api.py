#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Candidate面试邀请 API
路径前缀: /api/candidate/interview-invitations

Sprint 4.5: HR面试邀请与面试流程管理模块
Candidate端只能查看面试邀请，禁止修改状态
"""

from flask import Blueprint, jsonify, request

from services.auth.auth_service import auth_service
from services.hr.interview_invitation_service import interview_invitation_service
from models.candidate import Candidate

candidate_interview_invitation_bp = Blueprint('candidate_interview_invitation', __name__)


def _get_current_candidate():
    """
    获取当前候选人（角色隔离）

    返回:
        Candidate对象或None
    """
    user = auth_service.get_current_candidate()
    if not user:
        return None

    candidate = Candidate.get_or_create_by_user(user)
    return candidate


@candidate_interview_invitation_bp.route('/', methods=['GET'])
def list_invitations():
    """
    获取候选人的面试邀请列表
    
    参数:
        candidate_id: 候选人ID（未登录时使用）
    
    响应:
        {
            "success": true,
            "invitations": [...]
        }
    """
    candidate = _get_current_candidate()
    candidate_id = request.args.get('candidate_id', type=int)
    
    if not candidate and not candidate_id:
        return jsonify({'success': False, 'error': '未登录且未提供候选人ID'}), 401
    
    target_candidate_id = candidate.id if candidate else candidate_id
    
    result = interview_invitation_service.get_invitations_by_candidate(target_candidate_id)
    
    if result['success']:
        return jsonify({
            'success': True,
            'invitations': result['invitations']
        }), 200
    else:
        return jsonify({'success': False, 'error': result['message']}), 500


@candidate_interview_invitation_bp.route('/<int:invitation_id>', methods=['GET'])
def get_invitation_detail(invitation_id):
    """
    获取面试邀请详情（候选人视角）
    
    参数:
        candidate_id: 候选人ID（未登录时使用）
    
    响应:
        {
            "success": true,
            "invitation": {...}
        }
    """
    candidate = _get_current_candidate()
    candidate_id = request.args.get('candidate_id', type=int)
    
    if not candidate and not candidate_id:
        return jsonify({'success': False, 'error': '未登录且未提供候选人ID'}), 401
    
    target_candidate_id = candidate.id if candidate else candidate_id
    
    result = interview_invitation_service.get_invitation_for_candidate(target_candidate_id, invitation_id)
    
    if result['success']:
        return jsonify({
            'success': True,
            'invitation': result['invitation']
        }), 200
    else:
        return jsonify({'success': False, 'error': result['message']}), 404


@candidate_interview_invitation_bp.route('/<int:invitation_id>/accept', methods=['POST'])
def accept_invitation(invitation_id):
    """
    候选人接受面试邀请
    
    响应:
        {
            "success": true,
            "message": "已接受面试邀请"
        }
    """
    candidate = _get_current_candidate()
    if not candidate:
        return jsonify({'success': False, 'error': '未登录或无权限'}), 401

    result = interview_invitation_service.accept_invitation(candidate.id, invitation_id)

    if result['success']:
        return jsonify({
            'success': True,
            'message': result['message']
        }), 200
    else:
        return jsonify({'success': False, 'error': result['message']}), 400


@candidate_interview_invitation_bp.route('/<int:invitation_id>/reject', methods=['POST'])
def reject_invitation(invitation_id):
    """
    候选人拒绝面试邀请
    
    响应:
        {
            "success": true,
            "message": "已拒绝面试邀请"
        }
    """
    candidate = _get_current_candidate()
    if not candidate:
        return jsonify({'success': False, 'error': '未登录或无权限'}), 401

    result = interview_invitation_service.reject_invitation(candidate.id, invitation_id)

    if result['success']:
        return jsonify({
            'success': True,
            'message': result['message']
        }), 200
    else:
        return jsonify({'success': False, 'error': result['message']}), 400
