#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Candidate Dashboard API接口模块
包含咨询相关接口
"""

from flask import Blueprint, jsonify, request

from services.auth.auth_service import auth_service

dashboard_bp = Blueprint('dashboard', __name__)

_candidate_service = None
_consultation_service = None


def get_candidate_service():
    global _candidate_service
    if _candidate_service is None:
        from services.candidate.candidate_service import candidate_service
        _candidate_service = candidate_service
    return _candidate_service


def get_consultation_service():
    global _consultation_service
    if _consultation_service is None:
        from services.candidate.consultation_service import consultation_service
        _consultation_service = consultation_service
    return _consultation_service


def _get_current_candidate_id():
    user = auth_service.get_current_candidate()
    if not user:
        return None
    from models.candidate import Candidate
    candidate = Candidate.get_or_create_by_user(user)
    return candidate.id if candidate else None


@dashboard_bp.route('/api/candidate/dashboard', methods=['GET'])
def get_dashboard():
    """
    获取Candidate Dashboard数据
    
    响应格式：
    {
        "success": true,
        "data": {
            "welcome": {
                "greeting": "欢迎回来，XXX！",
                "subtitle": "这是您的招聘工作台..."
            },
            "recent_resumes": [...],
            "recent_interviews": [...],
            "recent_evaluations": [...],
            "quick_actions": [...],
            "profile": {...}
        }
    }
    """
    try:
        service = get_candidate_service()
        candidate_id = _get_current_candidate_id()
        dashboard_data = service.get_dashboard_data(candidate_id)
        
        return jsonify({
            'success': True,
            'data': dashboard_data
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@dashboard_bp.route('/api/candidate/chat', methods=['POST'])
def candidate_chat():
    """
    Candidate智能咨询接口
    
    请求格式：
    {
        "question": "你的问题",
        "session_id": "可选的会话ID"
    }
    
    响应格式：
    {
        "success": true,
        "answer": "AI的回答内容",
        "has_context": true/false,
        "session_id": "会话ID",
        "trace_id": "追踪ID",
        "latency": 0,
        "tokens_used": 0
    }
    """
    try:
        service = get_consultation_service()
        data = request.get_json()
        
        validation = service.validate_request(data)
        if not validation['valid']:
            return jsonify({
                'success': False,
                'error': '; '.join(validation['errors'])
            }), 400
        
        question = validation['question']
        session_id = data.get('session_id')
        
        result = service.chat(question, session_id)
        
        if result['success']:
            return jsonify(result)
        else:
            return jsonify(result), 500
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@dashboard_bp.route('/api/candidate/chat/history', methods=['GET'])
def get_chat_history():
    """
    获取会话历史
    
    请求参数：
    ?session_id=xxx
    
    响应格式：
    {
        "success": true,
        "session_id": "会话ID",
        "history": [...],
        "count": 0
    }
    """
    try:
        service = get_consultation_service()
        session_id = request.args.get('session_id')
        
        if not session_id:
            return jsonify({
                'success': False,
                'error': '缺少session_id参数'
            }), 400
        
        result = service.get_session_history(session_id)
        return jsonify(result)
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@dashboard_bp.route('/api/candidate/chat/session', methods=['POST'])
def create_new_session():
    """
    创建新会话
    
    响应格式：
    {
        "success": true,
        "session_id": "新会话ID",
        "message": "新会话已创建"
    }
    """
    try:
        service = get_consultation_service()
        result = service.create_new_session()
        return jsonify(result)
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
