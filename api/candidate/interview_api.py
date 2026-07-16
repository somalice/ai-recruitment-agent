#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Candidate面试API接口模块
"""

from flask import Blueprint, request, jsonify

from services.auth.auth_service import auth_service
from services.candidate.interview_service import interview_service

interview_bp = Blueprint('interview', __name__)


def _get_current_candidate_id():
    user = auth_service.get_current_candidate()
    if not user:
        return None

    from models.candidate import Candidate
    candidate = Candidate.get_or_create_by_user(user)
    return candidate.id if candidate else None


def _require_candidate_login():
    user = auth_service.get_current_candidate()
    if not user:
        return jsonify({
            'success': False,
            'error': '请登录后使用',
            'code': 'UNAUTHORIZED'
        }), 401
    if user.is_hr():
        return jsonify({
            'success': False,
            'error': 'HR无权限访问Candidate接口',
            'code': 'FORBIDDEN'
        }), 403
    return None


@interview_bp.route('/check-active', methods=['GET'])
def check_active_interview():
    try:
        auth_result = _require_candidate_login()
        if auth_result:
            return auth_result

        candidate_id = _get_current_candidate_id()
        result = interview_service.check_active_interview(candidate_id)
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@interview_bp.route('/heartbeat', methods=['POST'])
def heartbeat():
    try:
        auth_result = _require_candidate_login()
        if auth_result:
            return auth_result

        data = request.get_json()
        
        if not data or not data.get('session_id'):
            return jsonify({
                'success': False,
                'error': '缺少必要参数：session_id'
            }), 400
        
        candidate_id = _get_current_candidate_id()
        result = interview_service.heartbeat(
            session_id=data['session_id'],
            candidate_id=candidate_id
        )
        
        if result['success']:
            return jsonify(result)
        else:
            return jsonify(result), 400
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@interview_bp.route('/resume/<int:session_id>', methods=['GET'])
def resume_interview(session_id):
    try:
        auth_result = _require_candidate_login()
        if auth_result:
            return auth_result

        candidate_id = _get_current_candidate_id()
        result = interview_service.resume_interview(candidate_id, session_id)
        
        if result['success']:
            return jsonify(result)
        else:
            return jsonify(result), 400
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@interview_bp.route('/check-resume', methods=['GET'])
def check_resume():
    try:
        auth_result = _require_candidate_login()
        if auth_result:
            return auth_result

        candidate_id = _get_current_candidate_id()
        result = interview_service.check_available_resume(candidate_id)
        
        return jsonify({
            'success': True,
            'has_resume': result['has_resume'],
            'resumes': result['resumes']
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@interview_bp.route('/start', methods=['POST'])
def start_interview():
    try:
        auth_result = _require_candidate_login()
        if auth_result:
            return auth_result

        candidate_id = _get_current_candidate_id()
        data = request.get_json() or {}
        resume_id = data.get('resume_id')
        invitation_id = data.get('invitation_id')

        # 如果传了invitation_id，从邀请中获取绑定的resume_id
        if invitation_id and not resume_id:
            from models.interview_invitation import InterviewInvitation
            invitation = InterviewInvitation.get_by_id(invitation_id)
            if invitation and invitation.candidate_id == candidate_id:
                resume_id = invitation.resume_id

        result = interview_service.start_interview(candidate_id, resume_id)
        
        if result['success']:
            return jsonify(result)
        else:
            return jsonify(result), 400
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@interview_bp.route('/answer', methods=['POST'])
def submit_answer():
    try:
        auth_result = _require_candidate_login()
        if auth_result:
            return auth_result

        data = request.get_json()
        
        if not data or not data.get('session_id') or 'question_no' not in data or not data.get('answer'):
            return jsonify({
                'success': False,
                'error': '缺少必要参数：session_id, question_no, answer'
            }), 400
        
        candidate_id = _get_current_candidate_id()
        result = interview_service.submit_answer(
            session_id=data['session_id'],
            candidate_id=candidate_id,
            question_no=data['question_no'],
            answer=data['answer']
        )
        
        if result['success']:
            return jsonify(result)
        else:
            return jsonify(result), 400
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@interview_bp.route('/end', methods=['POST'])
def end_interview():
    try:
        auth_result = _require_candidate_login()
        if auth_result:
            return auth_result

        data = request.get_json()
        
        if not data or not data.get('session_id'):
            return jsonify({
                'success': False,
                'error': '缺少必要参数：session_id'
            }), 400
        
        candidate_id = _get_current_candidate_id()
        result = interview_service.end_interview(
            session_id=data['session_id'],
            candidate_id=candidate_id
        )
        
        if result['success']:
            return jsonify(result)
        else:
            return jsonify(result), 400
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@interview_bp.route('/current', methods=['GET'])
def get_current_question():
    try:
        auth_result = _require_candidate_login()
        if auth_result:
            return auth_result

        session_id = request.args.get('session_id')
        
        if not session_id:
            return jsonify({
                'success': False,
                'error': '缺少必要参数：session_id'
            }), 400
        
        candidate_id = _get_current_candidate_id()
        result = interview_service.get_current_question(
            session_id=session_id,
            candidate_id=candidate_id
        )
        
        if result['success']:
            return jsonify(result)
        else:
            return jsonify(result), 400
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@interview_bp.route('/<int:session_id>', methods=['GET'])
def get_session_details(session_id):
    try:
        auth_result = _require_candidate_login()
        if auth_result:
            return auth_result

        candidate_id = _get_current_candidate_id()
        result = interview_service.get_session_details(
            session_id=session_id,
            candidate_id=candidate_id
        )
        
        if result['success']:
            return jsonify(result)
        else:
            return jsonify(result), 404
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@interview_bp.route('/history', methods=['GET'])
def get_interview_history():
    try:
        auth_result = _require_candidate_login()
        if auth_result:
            return auth_result

        candidate_id = _get_current_candidate_id()
        result = interview_service.get_candidate_interviews(candidate_id)
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@interview_bp.route('/history/<int:session_id>', methods=['GET'])
def get_history_details(session_id):
    try:
        auth_result = _require_candidate_login()
        if auth_result:
            return auth_result

        candidate_id = _get_current_candidate_id()
        result = interview_service.get_session_details(
            session_id=session_id,
            candidate_id=candidate_id
        )
        
        if result['success']:
            return jsonify(result)
        else:
            return jsonify(result), 404
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@interview_bp.route('/history/<int:session_id>', methods=['DELETE'])
def delete_interview_history(session_id):
    try:
        auth_result = _require_candidate_login()
        if auth_result:
            return auth_result

        candidate_id = _get_current_candidate_id()
        result = interview_service.delete_interview(
            session_id=session_id,
            candidate_id=candidate_id
        )
        
        if result['success']:
            return jsonify(result)
        else:
            return jsonify(result), 400
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@interview_bp.route('', methods=['GET'])
def get_interviews():
    return get_interview_history()
