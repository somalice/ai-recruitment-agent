#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI简历筛选接口模块
提供简历分析和AI评分功能
特点：
- 完善的错误处理
- 请求参数验证
- 响应格式稳定
- 日志记录
"""

import time
from flask import Blueprint, request, jsonify

from services.resume_service import ResumeService

resume_bp = Blueprint('resume', __name__)

resume_service = ResumeService()

# 简单的请求计数器（用于基本的速率限制）
request_count = 0
last_reset_time = time.time()

def _log_request(endpoint, status, duration_ms):
    """
    记录请求日志
    """
    print(f"📝 [{endpoint}] {status} - {duration_ms:.2f}ms")

def _validate_json_request():
    """
    验证JSON请求
    :return: (data, error_response)
    """
    # 检查请求内容类型
    if not request.is_json:
        return None, jsonify({
            'success': False,
            'error': '请求格式错误，需要JSON格式'
        }), 400
    
    try:
        data = request.get_json(force=True)
    except Exception as e:
        return None, jsonify({
            'success': False,
            'error': f'JSON解析失败: {str(e)}'
        }), 400
    
    if data is None:
        return None, jsonify({
            'success': False,
            'error': '请求体为空'
        }), 400
    
    return data, None, None

def _basic_rate_limit():
    """
    基础速率限制检查
    :return: True表示通过，False表示被限制
    """
    global request_count, last_reset_time
    
    current_time = time.time()
    
    # 每分钟重置计数器
    if current_time - last_reset_time > 60:
        request_count = 0
        last_reset_time = current_time
    
    # 限制每分钟最多100次请求
    if request_count >= 100:
        return False
    
    request_count += 1
    return True

@resume_bp.route('/resume/analyze', methods=['POST'])
def analyze_resume():
    """
    AI简历分析接口
    接收简历内容和目标岗位，返回AI评分和分析结果
    
    请求格式（JSON）：
    {
        "resume_content": "简历文本内容",
        "target_position": "目标岗位名称"
    }
    
    响应格式：
    {
        "success": true,
        "score": 85,
        "matched_skills": ["Python", "Flask", "SQL"],
        "advantages": ["技能匹配度高", "项目经验丰富"],
        "disadvantages": ["缺少云计算经验"],
        "recommendation": "推荐面试"
    }
    """
    start_time = time.time()
    
    try:
        # 速率限制检查
        if not _basic_rate_limit():
            _log_request('/resume/analyze', 'RATE_LIMITED', (time.time() - start_time) * 1000)
            return jsonify({
                'success': False,
                'error': '请求过于频繁，请稍后再试'
            }), 429
        
        # 验证JSON请求
        data, error_resp, status_code = _validate_json_request()
        if error_resp:
            _log_request('/resume/analyze', 'VALIDATION_ERROR', (time.time() - start_time) * 1000)
            return error_resp, status_code
        
        # 检查必要参数
        required_fields = ['resume_content', 'target_position']
        missing_fields = [f for f in required_fields if f not in data]
        
        if missing_fields:
            _log_request('/resume/analyze', 'MISSING_FIELDS', (time.time() - start_time) * 1000)
            return jsonify({
                'success': False,
                'error': f'缺少必要参数: {", ".join(missing_fields)}'
            }), 400
        
        # 获取参数值
        resume_content = str(data.get('resume_content', '')).strip()
        target_position = str(data.get('target_position', '')).strip()
        
        # 验证简历内容
        if not resume_content:
            _log_request('/resume/analyze', 'EMPTY_RESUME', (time.time() - start_time) * 1000)
            return jsonify({
                'success': False,
                'error': '简历内容不能为空'
            }), 400
        
        # 验证简历长度
        min_length = 50
        max_length = 5000
        if len(resume_content) < min_length:
            _log_request('/resume/analyze', 'RESUME_TOO_SHORT', (time.time() - start_time) * 1000)
            return jsonify({
                'success': False,
                'error': f'简历内容过短，至少需要{min_length}个字符'
            }), 400
        
        if len(resume_content) > max_length:
            _log_request('/resume/analyze', 'RESUME_TOO_LONG', (time.time() - start_time) * 1000)
            return jsonify({
                'success': False,
                'error': f'简历内容过长，最多允许{max_length}个字符'
            }), 400
        
        # 验证目标岗位
        if not target_position:
            _log_request('/resume/analyze', 'EMPTY_POSITION', (time.time() - start_time) * 1000)
            return jsonify({
                'success': False,
                'error': '目标岗位不能为空'
            }), 400
        
        if len(target_position) > 100:
            _log_request('/resume/analyze', 'POSITION_TOO_LONG', (time.time() - start_time) * 1000)
            return jsonify({
                'success': False,
                'error': '目标岗位名称过长，最多允许100个字符'
            }), 400
        
        # 调用简历服务分析
        result = resume_service.analyze_resume(resume_content, target_position)
        
        # 验证返回结果
        if not isinstance(result, dict):
            _log_request('/resume/analyze', 'INVALID_RESULT', (time.time() - start_time) * 1000)
            return jsonify({
                'success': False,
                'error': '服务返回结果格式异常'
            }), 500
        
        # 构建响应（确保格式稳定）
        response = {
            'success': True,
            'score': int(result.get('score', 0)),
            'matched_skills': list(result.get('matched_skills', [])),
            'advantages': list(result.get('advantages', [])),
            'disadvantages': list(result.get('disadvantages', [])),
            'recommendation': str(result.get('recommendation', ''))
        }
        
        # 确保评分在0-100范围内
        response['score'] = max(0, min(100, response['score']))
        
        # 确保列表不为None
        if response['matched_skills'] is None:
            response['matched_skills'] = []
        if response['advantages'] is None:
            response['advantages'] = []
        if response['disadvantages'] is None:
            response['disadvantages'] = []
        
        _log_request('/resume/analyze', 'SUCCESS', (time.time() - start_time) * 1000)
        return jsonify(response)
    
    except ValueError as e:
        error_msg = f'参数验证失败: {str(e)}'
        _log_request('/resume/analyze', 'VALUE_ERROR', (time.time() - start_time) * 1000)
        return jsonify({
            'success': False,
            'error': error_msg
        }), 400
    
    except Exception as e:
        error_msg = f'服务处理失败: {str(e)}'
        _log_request('/resume/analyze', 'INTERNAL_ERROR', (time.time() - start_time) * 1000)
        print(f"❌ 异常详情: {str(e)}")
        return jsonify({
            'success': False,
            'error': error_msg
        }), 500

@resume_bp.route('/resume/test', methods=['GET'])
def test_resume():
    """
    测试接口 - 返回简历分析服务信息
    """
    return jsonify({
        'success': True,
        'message': '欢迎使用AI简历分析服务！',
        'usage': 'POST /api/resume/analyze 传入简历内容和目标岗位获取分析结果',
        'request_example': {
            'resume_content': '张三\n3年Python开发经验\n熟悉Flask、Django框架\n项目经验：电商后台系统开发',
            'target_position': 'Python后端开发工程师'
        },
        'response_fields': {
            'success': '是否成功',
            'score': '0-100的评分',
            'matched_skills': '匹配的技能列表',
            'advantages': '候选人优势',
            'disadvantages': '候选人不足',
            'recommendation': '面试推荐建议'
        },
        'service_status': '正常运行'
    })

@resume_bp.route('/resume/batch', methods=['POST'])
def batch_analyze():
    """
    批量简历分析接口
    接收多个简历，批量返回分析结果
    
    请求格式（JSON）：
    {
        "target_position": "目标岗位名称",
        "resumes": [
            {"name": "候选人1", "content": "简历内容1"},
            {"name": "候选人2", "content": "简历内容2"}
        ]
    }
    
    响应格式：
    {
        "success": true,
        "results": [
            {
                "name": "候选人1",
                "score": 85,
                "matched_skills": [...],
                "advantages": [...],
                "disadvantages": [...],
                "recommendation": "推荐面试"
            },
            ...
        ],
        "total": 2
    }
    """
    start_time = time.time()
    
    try:
        # 验证JSON请求
        data, error_resp, status_code = _validate_json_request()
        if error_resp:
            return error_resp, status_code
        
        # 检查必要参数
        if 'target_position' not in data or 'resumes' not in data:
            return jsonify({
                'success': False,
                'error': '缺少必要参数: target_position 和 resumes'
            }), 400
        
        target_position = str(data.get('target_position', '')).strip()
        resumes = data.get('resumes', [])
        
        # 验证目标岗位
        if not target_position:
            return jsonify({
                'success': False,
                'error': '目标岗位不能为空'
            }), 400
        
        # 验证简历列表
        if not isinstance(resumes, list):
            return jsonify({
                'success': False,
                'error': 'resumes必须是数组格式'
            }), 400
        
        if len(resumes) == 0:
            return jsonify({
                'success': False,
                'error': 'resumes数组不能为空'
            }), 400
        
        # 限制批量处理数量（最多20份）
        if len(resumes) > 20:
            return jsonify({
                'success': False,
                'error': '单次批量处理最多支持20份简历'
            }), 400
        
        # 处理简历
        results = []
        success_count = 0
        fail_count = 0
        
        for idx, resume in enumerate(resumes):
            try:
                name = str(resume.get('name', f'候选人{idx+1}'))
                content = str(resume.get('content', '')).strip()
                
                if content and len(content) >= 50:
                    result = resume_service.analyze_resume(content, target_position)
                    results.append({
                        'name': name,
                        'score': int(result.get('score', 0)),
                        'matched_skills': list(result.get('matched_skills', [])),
                        'advantages': list(result.get('advantages', [])),
                        'disadvantages': list(result.get('disadvantages', [])),
                        'recommendation': str(result.get('recommendation', ''))
                    })
                    success_count += 1
                else:
                    results.append({
                        'name': name,
                        'score': 0,
                        'matched_skills': [],
                        'advantages': [],
                        'disadvantages': ['简历内容无效或过短'],
                        'recommendation': '不推荐面试',
                        'warning': '简历内容无效'
                    })
                    fail_count += 1
            
            except Exception as e:
                results.append({
                    'name': name,
                    'score': 0,
                    'matched_skills': [],
                    'advantages': [],
                    'disadvantages': ['处理失败'],
                    'recommendation': '不推荐面试',
                    'error': str(e)
                })
                fail_count += 1
        
        # 按评分排序（从高到低）
        results.sort(key=lambda x: x['score'], reverse=True)
        
        response = {
            'success': True,
            'results': results,
            'total': len(results),
            'success_count': success_count,
            'fail_count': fail_count,
            'processing_time_ms': int((time.time() - start_time) * 1000)
        }
        
        _log_request('/resume/batch', f'SUCCESS({success_count}/{len(results)})', (time.time() - start_time) * 1000)
        return jsonify(response)
    
    except Exception as e:
        error_msg = f'批量处理失败: {str(e)}'
        _log_request('/resume/batch', 'INTERNAL_ERROR', (time.time() - start_time) * 1000)
        print(f"❌ 批量处理异常: {str(e)}")
        return jsonify({
            'success': False,
            'error': error_msg
        }), 500
