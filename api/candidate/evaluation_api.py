#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Candidate评估报告API接口模块
"""

from flask import Blueprint, request, jsonify

from services.auth.auth_service import auth_service
from services.candidate.evaluation_service import evaluation_service

evaluation_bp = Blueprint('evaluation', __name__)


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


@evaluation_bp.route('/generate/<int:interview_id>', methods=['POST'])
def generate_evaluation(interview_id):
    try:
        auth_result = _require_candidate_login()
        if auth_result:
            return auth_result

        candidate_id = _get_current_candidate_id()
        result = evaluation_service.generate_evaluation(candidate_id, interview_id)
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 400
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@evaluation_bp.route('/<int:interview_id>', methods=['GET'])
def get_evaluation(interview_id):
    try:
        auth_result = _require_candidate_login()
        if auth_result:
            return auth_result

        candidate_id = _get_current_candidate_id()
        result = evaluation_service.get_evaluation(candidate_id, interview_id)
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 404
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@evaluation_bp.route('/list', methods=['GET'])
def get_evaluation_list():
    try:
        auth_result = _require_candidate_login()
        if auth_result:
            return auth_result

        candidate_id = _get_current_candidate_id()
        result = evaluation_service.get_candidate_evaluations(candidate_id)
        
        return jsonify(result), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
