#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI简历筛选接口模块
提供简历分析和AI评分功能
统一使用 resume_bp Blueprint
"""

import time
from flask import Blueprint, request, jsonify

# 统一使用 resume_bp
resume_bp = Blueprint('resume', __name__)

# 延迟初始化服务（避免在debug reloader时重复初始化）
_resume_parser = None
_resume_analysis_service = None

def get_resume_parser():
    """延迟获取简历解析器实例"""
    global _resume_parser
    if _resume_parser is None:
        from services.resume_parser import ResumeParser
        _resume_parser = ResumeParser()
    return _resume_parser

def get_resume_analysis_service():
    """延迟获取简历分析服务实例"""
    global _resume_analysis_service
    if _resume_analysis_service is None:
        from services.resume_analysis_service import ResumeAnalysisService
        _resume_analysis_service = ResumeAnalysisService()
    return _resume_analysis_service

# 简单的请求计数器
request_count = 0
last_reset_time = time.time()

def _log_request(endpoint, status, duration_ms):
    print(f"📝 [{endpoint}] {status} - {duration_ms:.2f}ms")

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
    AI简历分析接口（支持文件上传）
    
    URL: /api/resume/analyze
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
        resume_parser = get_resume_parser()
        resume_text = resume_parser.parse_resume(file, file_ext)
        if not resume_text or len(resume_text.strip()) < 50:
            return jsonify({'success': False, 'error': '简历内容过短'}), 400
        
        resume_info = resume_parser.extract_resume_info(resume_text)
        analysis_service = get_resume_analysis_service()
        result = analysis_service.analyze_resume_full(resume_info, target_position)
        
        return jsonify({
            'success': True,
            'candidate': result.get('candidate', {}),
            'analysis': result.get('analysis', {}),
            'file_name': file.filename
        })
    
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
        resume_parser = get_resume_parser()
        resume_info = resume_parser.extract_resume_info(resume_content)
        analysis_service = get_resume_analysis_service()
        result = analysis_service.analyze_resume_full(resume_info, target_position)
        
        return jsonify({
            'success': True,
            'candidate': result.get('candidate', {}),
            'analysis': result.get('analysis', {})
        })
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@resume_bp.route('/test', methods=['GET'])
def test_resume():
    """
    测试接口
    URL: /api/resume/test
    """
    return jsonify({
        'success': True,
        'message': '欢迎使用AI简历智能筛选系统！',
        'version': '2.0',
        'service_status': '正常运行'
    })

@resume_bp.route('/batch', methods=['POST'])
def batch_analyze():
    """
    批量简历分析接口
    URL: /api/resume/batch
    """
    try:
        data = request.get_json()
        
        if not data or 'target_position' not in data or 'resumes' not in data:
            return jsonify({'success': False, 'error': '缺少必要参数'}), 400
        
        target_position = data.get('target_position', '').strip()
        resumes = data.get('resumes', [])
        
        if not target_position:
            return jsonify({'success': False, 'error': '目标岗位不能为空'}), 400
        
        results = []
        resume_parser = get_resume_parser()
        analysis_service = get_resume_analysis_service()
        
        for idx, resume in enumerate(resumes):
            try:
                name = resume.get('name', f'候选人{idx+1}')
                content = resume.get('content', '').strip()
                
                if content and len(content) >= 50:
                    resume_info = resume_parser.extract_resume_info(content)
                    result = analysis_service.analyze_resume_full(resume_info, target_position)
                    results.append({
                        'name': name,
                        'score': result['analysis'].get('score', 0),
                        'recommendation': result['analysis'].get('recommendation', '')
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
