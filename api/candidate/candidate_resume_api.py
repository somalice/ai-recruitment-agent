#!/usr/bin/env python3
# -*- coding: utf-8 -*-


import threading
from flask import Blueprint, request, jsonify, current_app

from services.resume.candidate_resume_service import candidate_resume_service
from services.auth.auth_service import auth_service
from models.candidate import Candidate


candidate_resume_bp = Blueprint('candidate_resume', __name__)


def _get_current_candidate_id():
    """
    从当前登录用户获取candidate_id
    如果用户未登录，返回None（游客模式不可上传简历）
    一个User只对应一个Candidate，避免重复创建
    """
    user = auth_service.get_current_candidate()
    if user is None:
        return None

    candidate = Candidate.get_or_create_by_user(user)
    return candidate.id if candidate else None


def _process_resume_async(app, resume_id):
    with app.app_context():
        try:
            print(f"[API] 异步处理简历开始: {resume_id}")
            result = candidate_resume_service.process_resume(resume_id)
            print(f"[API] 异步处理简历结束: {resume_id}, result={result.get('success')}")
        except Exception as e:
            print(f"[API] 异步处理简历异常: {resume_id}, error={str(e)}")
            import traceback
            traceback.print_exc()


@candidate_resume_bp.route('/upload', methods=['POST'])
def upload_resume():
    if 'resume_file' not in request.files:
        return jsonify({'success': False, 'error': '请上传简历文件'}), 400

    file = request.files['resume_file']
    if not file or file.filename == '':
        return jsonify({'success': False, 'error': '请选择文件'}), 400

    file_ext = file.filename.rsplit('.', 1)[-1].lower() if '.' in file.filename else ''
    if file_ext not in ['pdf', 'docx', 'doc']:
        return jsonify({'success': False, 'error': '不支持的文件格式，仅支持PDF和DOCX'}), 400

    candidate_id = _get_current_candidate_id()
    if candidate_id is None:
        return jsonify({'success': False, 'error': '请先登录后再上传简历'}), 401

    result = candidate_resume_service.upload_resume(file, file.filename, candidate_id)

    if result['success']:
        resume_id = result['resume_id']
        app = current_app._get_current_object()
        threading.Thread(target=_process_resume_async, args=(app, resume_id), daemon=True).start()

        return jsonify({
            'success': True,
            'message': result['message'],
            'resume_id': resume_id
        })
    else:
        return jsonify({'success': False, 'error': result['error']}), 500


@candidate_resume_bp.route('', methods=['GET'])
def get_resumes():
    candidate_id = _get_current_candidate_id()
    if candidate_id is None:
        return jsonify({'success': True, 'data': []})

    resumes = candidate_resume_service.get_resumes(candidate_id)

    return jsonify({
        'success': True,
        'data': resumes
    })


@candidate_resume_bp.route('/<int:resume_id>', methods=['GET'])
def get_resume(resume_id):
    candidate_id = _get_current_candidate_id()
    if candidate_id is None:
        return jsonify({'success': False, 'error': '请先登录'}), 401

    resume = candidate_resume_service.get_resume(resume_id, candidate_id)

    if resume:
        return jsonify({
            'success': True,
            'data': resume
        })
    else:
        return jsonify({'success': False, 'error': '简历不存在'}), 404


@candidate_resume_bp.route('/<int:resume_id>/status', methods=['GET'])
def get_resume_status(resume_id):
    candidate_id = _get_current_candidate_id()
    if candidate_id is None:
        return jsonify({'success': False, 'error': '请先登录'}), 401

    result = candidate_resume_service.get_resume_status(resume_id, candidate_id)

    if result['success']:
        return jsonify(result)
    else:
        return jsonify(result), 404


@candidate_resume_bp.route('/<int:resume_id>/report', methods=['GET'])
def get_resume_report(resume_id):
    candidate_id = _get_current_candidate_id()
    if candidate_id is None:
        return jsonify({'success': False, 'error': '请先登录'}), 401

    result = candidate_resume_service.get_resume_report(resume_id, candidate_id)

    if result['success']:
        return jsonify(result)
    else:
        return jsonify(result), 404


@candidate_resume_bp.route('/<int:resume_id>', methods=['DELETE'])
def delete_resume(resume_id):
    candidate_id = _get_current_candidate_id()
    if candidate_id is None:
        return jsonify({'success': False, 'error': '请先登录'}), 401

    result = candidate_resume_service.delete_resume(resume_id, candidate_id)

    if result['success']:
        return jsonify(result)
    else:
        return jsonify(result), 404
