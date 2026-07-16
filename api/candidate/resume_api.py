#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI简历筛选接口模块（重构版）
使用工作流引擎处理简历
"""

import time
from flask import Blueprint, request, jsonify

resume_bp = Blueprint('resume', __name__)

_workflow_service = None

def get_workflow_service():
    global _workflow_service
    if _workflow_service is None:
        from services.workflow.workflow_service import workflow_service
        _workflow_service = workflow_service
    return _workflow_service

request_count = 0
last_reset_time = time.time()

def _basic_rate_limit():
    global request_count, last_reset_time
    current_time = time.time()
    
    if current_time - last_reset_time > 60:
        request_count = 0
        last_reset_time = current_time
    
    if request_count >= 100:
        return False
    
    request_count += 1
    return True

@resume_bp.route('/analyze', methods=['POST'])
def analyze_resume():
    """
    AI简历分析接口（支持文件上传和JSON输入）
    使用工作流引擎处理简历完整流程
    """
    start_time = time.time()
    
    try:
        if not _basic_rate_limit():
            return jsonify({'success': False, 'error': '请求过于频繁'}), 429
        
        if request.content_type and 'multipart/form-data' in request.content_type:
            return _handle_file_upload(request, start_time)
        else:
            return _handle_json_request(request, start_time)
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

def _handle_file_upload(request, start_time):
    if 'resume_file' not in request.files:
        return jsonify({'success': False, 'error': '请上传简历文件'}), 400
    
    file = request.files['resume_file']
    target_position = request.form.get('target_position', '').strip()
    
    if not target_position:
        return jsonify({'success': False, 'error': '请输入目标岗位'}), 400
    
    file_ext = file.filename.rsplit('.', 1)[-1].lower() if '.' in file.filename else ''
    if file_ext not in ['pdf', 'docx', 'doc']:
        return jsonify({'success': False, 'error': '不支持的文件格式'}), 400
    
    try:
        file_bytes = file.read()
        
        workflow_service = get_workflow_service()
        result = workflow_service.process_resume(
            file_bytes=file_bytes,
            file_type=file_ext,
            target_position=target_position
        )
        
        if result.get('success'):
            candidate = result.get('candidate', {})
            if 'success' in candidate:
                candidate.pop('success')
            analysis = result.get('analysis', {})
            if 'success' in analysis:
                analysis.pop('success')
            
            return jsonify({
                'success': True,
                'candidate': candidate,
                'analysis': analysis,
                'interview_questions': result.get('interview_questions', []),
                'task_id': result.get('task_id', ''),
                'file_name': file.filename,
                'duration_ms': round((time.time() - start_time) * 1000, 2)
            })
        else:
            return jsonify({
                'success': False,
                'error': result.get('error', '处理失败'),
                'task_id': result.get('task_id', '')
            }), 500
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

def _handle_json_request(request, start_time):
    try:
        data = request.get_json()
    except:
        return jsonify({'success': False, 'error': 'JSON格式错误'}), 400
    
    if not data:
        return jsonify({'success': False, 'error': '请求体为空'}), 400
    
    resume_content = data.get('resume_content', '').strip()
    target_position = data.get('target_position', '').strip()
    
    if not resume_content:
        return jsonify({'success': False, 'error': '简历内容不能为空'}), 400
    
    if not target_position:
        return jsonify({'success': False, 'error': '目标岗位不能为空'}), 400
    
    try:
        workflow_service = get_workflow_service()
        result = workflow_service.process_resume(
            resume_text=resume_content,
            target_position=target_position
        )
        
        if result.get('success'):
            candidate = result.get('candidate', {})
            if 'success' in candidate:
                candidate.pop('success')
            analysis = result.get('analysis', {})
            if 'success' in analysis:
                analysis.pop('success')
            
            return jsonify({
                'success': True,
                'candidate': candidate,
                'analysis': analysis,
                'interview_questions': result.get('interview_questions', []),
                'task_id': result.get('task_id', ''),
                'duration_ms': round((time.time() - start_time) * 1000, 2)
            })
        else:
            return jsonify({
                'success': False,
                'error': result.get('error', '处理失败'),
                'task_id': result.get('task_id', '')
            }), 500
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@resume_bp.route('/test', methods=['GET'])
def test_resume():
    """测试接口"""
    return jsonify({
        'success': True,
        'message': '欢迎使用AI简历智能筛选系统！',
        'version': '3.0',
        'service_status': '正常运行',
        'architecture': 'Multi-Agent + Workflow Engine'
    })

@resume_bp.route('/batch', methods=['POST'])
def batch_analyze():
    """批量简历分析接口"""
    try:
        data = request.get_json()
        
        if not data or 'target_position' not in data or 'resumes' not in data:
            return jsonify({'success': False, 'error': '缺少必要参数'}), 400
        
        target_position = data.get('target_position', '').strip()
        resumes = data.get('resumes', [])
        
        if not target_position:
            return jsonify({'success': False, 'error': '目标岗位不能为空'}), 400
        
        results = []
        workflow_service = get_workflow_service()
        
        for idx, resume in enumerate(resumes):
            try:
                name = resume.get('name', f'候选人{idx+1}')
                content = resume.get('content', '').strip()
                
                if content and len(content) >= 50:
                    result = workflow_service.process_resume(
                        resume_text=content,
                        target_position=target_position
                    )
                    
                    if result.get('success'):
                        analysis = result.get('analysis', {})
                        results.append({
                            'name': name,
                            'score': analysis.get('score', 0),
                            'recommendation': analysis.get('recommendation', ''),
                            'task_id': result.get('task_id', '')
                        })
                    else:
                        results.append({
                            'name': name,
                            'score': 0,
                            'recommendation': '不推荐面试',
                            'error': result.get('error', '处理失败')
                        })
                else:
                    results.append({
                        'name': name,
                        'score': 0,
                        'recommendation': '不推荐面试',
                        'error': '简历内容无效'
                    })
            except Exception as e:
                results.append({
                    'name': name,
                    'score': 0,
                    'recommendation': '不推荐面试',
                    'error': str(e)
                })
        
        results.sort(key=lambda x: x['score'], reverse=True)
        
        return jsonify({
            'success': True,
            'results': results,
            'total': len(results)
        })
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
