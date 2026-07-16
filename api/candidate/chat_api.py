#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI招聘咨询接口模块
主接口：/api/candidate/chat
兼容接口：/api/consult/chat（保持向后兼容）
内部统一调用ConsultationService
"""

from flask import Blueprint, request, jsonify

consult_bp = Blueprint('consult', __name__)
candidate_bp = Blueprint('candidate_chat', __name__)

_consultation_service = None


def get_consultation_service():
    global _consultation_service
    if _consultation_service is None:
        from services.candidate.consultation_service import consultation_service
        _consultation_service = consultation_service
    return _consultation_service


def _handle_chat_request():
    """
    统一处理聊天请求
    内部调用ConsultationService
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


@candidate_bp.route('/chat', methods=['POST'])
def candidate_chat():
    """
    AI招聘咨询主接口
    路径：POST /api/candidate/chat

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
    return _handle_chat_request()


@consult_bp.route('/chat', methods=['POST'])
def consult_chat():
    """
    AI招聘咨询兼容接口
    路径：POST /api/consult/chat
    保持向后兼容，内部调用相同的处理逻辑
    """
    return _handle_chat_request()


@consult_bp.route('/chat/hello', methods=['GET'])
def hello():
    """测试接口"""
    return jsonify({
        'success': True,
        'message': '欢迎使用AI招聘咨询服务！',
        'usage': 'POST /api/candidate/chat 发送问题获取AI回答',
        'compatibility': 'POST /api/consult/chat 仍然可用（兼容模式）',
        'features': [
            'Multi-Agent架构',
            'RAG知识库检索',
            '基于知识库的智能问答',
            '上下文记忆支持'
        ]
    })


@consult_bp.route('/chat/search', methods=['POST'])
def search_knowledge():
    """
    知识库检索接口（兼容层）
    """
    try:
        data = request.get_json()

        if not data or 'query' not in data:
            return jsonify({
                'success': False,
                'error': '缺少必要参数: query'
            }), 400

        query = data.get('query', '')

        if not query.strip():
            return jsonify({
                'success': False,
                'error': '查询内容不能为空'
            }), 400

        from core.tool_registry import tool_registry
        result = tool_registry.call_tool('vector_search', query=query)

        return jsonify({
            'success': True,
            'results': result.get('documents', []),
            'scores': result.get('scores', []),
            'count': len(result.get('documents', []))
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
