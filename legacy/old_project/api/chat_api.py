#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI招聘咨询接口模块
提供招聘相关的AI问答功能，支持RAG知识库检索
"""

# 导入Flask蓝图和请求处理模块
from flask import Blueprint, request, jsonify

# 创建蓝图对象，用于组织路由
consult_bp = Blueprint('consult', __name__)

# 延迟初始化服务（避免在debug reloader时重复初始化）
_ai_service = None
_rag_service = None

def get_ai_service():
    """延迟获取AI服务实例"""
    global _ai_service
    if _ai_service is None:
        from services.deepseek_service import DeepSeekService
        _ai_service = DeepSeekService()
    return _ai_service

def get_rag_service():
    """延迟获取RAG服务实例"""
    global _rag_service
    if _rag_service is None:
        from services.rag_service import RAGService
        _rag_service = RAGService()
    return _rag_service

# ==================== 招聘咨询接口 ====================

@consult_bp.route('/chat', methods=['POST'])
def chat():
    """
    AI招聘咨询接口
    接收用户问题，先检索知识库，再调用DeepSeek生成回答
    
    请求格式：
    {
        "question": "你的问题"
    }
    
    响应格式：
    {
        "success": true,
        "answer": "AI的回答内容",
        "has_context": true/false  // 是否使用了知识库内容
    }
    """
    try:
        # 获取请求中的JSON数据
        data = request.get_json()
        
        # 检查是否包含question字段
        if not data or 'question' not in data:
            return jsonify({
                'success': False,
                'error': '缺少必要参数: question'
            }), 400
        
        # 获取用户问题
        question = data.get('question', '')
        
        # 检查问题是否为空
        if not question.strip():
            return jsonify({
                'success': False,
                'error': '问题不能为空'
            }), 400
        
        # 第一步：从RAG知识库检索相关内容
        rag_service = get_rag_service()
        context = rag_service.get_context(question)
        has_context = bool(context)
        
        # 打印检索结果（调试用）
        if has_context:
            print(f"📚 从知识库检索到相关内容")
        else:
            print(f"📭 知识库中未找到相关内容")
        
        # 第二步：调用AI服务获取回答（传入上下文）
        ai_service = get_ai_service()
        answer = ai_service.get_answer(question, context)
        
        # 返回成功响应
        return jsonify({
            'success': True,
            'answer': answer,
            'has_context': has_context
        })
    
    except Exception as e:
        # 捕获异常并返回错误信息
        error_msg = f"服务处理失败: {str(e)}"
        print(f"❌ {error_msg}")
        return jsonify({
            'success': False,
            'error': error_msg
        }), 500

@consult_bp.route('/chat/hello', methods=['GET'])
def hello():
    """
    测试接口 - 返回欢迎信息
    """
    return jsonify({
        'success': True,
        'message': '欢迎使用AI招聘咨询服务！',
        'usage': 'POST /api/consult/chat 发送问题获取AI回答',
        'features': [
            'RAG知识库检索',
            'DeepSeek AI回答',
            '基于知识库的智能问答'
        ]
    })

@consult_bp.route('/chat/search', methods=['POST'])
def search_knowledge():
    """
    知识库检索接口（用于调试）
    直接返回知识库中与问题相关的内容
    
    请求格式：
    {
        "query": "搜索关键词"
    }
    
    响应格式：
    {
        "success": true,
        "results": ["相关文档内容1", "相关文档内容2", ...]
    }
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
        
        # 检索知识库
        rag_service = get_rag_service()
        results = rag_service.search_knowledge(query)
        
        return jsonify({
            'success': True,
            'results': results,
            'count': len(results)
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
