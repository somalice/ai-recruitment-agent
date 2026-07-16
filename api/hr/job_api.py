#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HR岗位管理API
Phase 4.2: HR岗位管理中心

路径前缀: /api/hr/jobs

权限:
  - HR角色: 允许
  - Candidate角色: 禁止（403）
  - 未登录: 禁止（401）
"""

from flask import Blueprint, request, jsonify

from services.hr.job_service import job_service
from services.auth.auth_service import auth_service

hr_job_bp = Blueprint('hr_job', __name__)


def _get_current_hr_id():
    """获取当前登录HR的ID"""
    user = auth_service.get_current_hr()
    if user and user.is_hr():
        return user.id
    return None


@hr_job_bp.route('', methods=['POST'])
def create_job():
    """
    创建岗位

    请求体:
    {
        "title": "Python开发工程师",
        "department": "技术部",
        "description": "负责后端开发...",
        "required_skills": ["Python", "Flask", "MySQL"],
        "experience": "3-5年",
        "education": "本科"
    }

    响应:
    {
        "success": true,
        "message": "岗位创建成功",
        "job": {...}
    }
    """
    try:
        hr_id = _get_current_hr_id()
        if hr_id is None:
            return jsonify({'success': False, 'error': '未登录或无权限'}), 401

        data = request.get_json() or {}
        result = job_service.create_job(hr_id, data)

        if result['success']:
            return jsonify(result), 201
        else:
            return jsonify(result), 400

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'创建岗位异常: {str(e)}'
        }), 500


@hr_job_bp.route('', methods=['GET'])
def get_jobs():
    """
    获取岗位列表

    查询参数:
      - status: 筛选状态 (draft/published/closed)
      - keyword: 搜索关键词

    响应:
    {
        "success": true,
        "jobs": [...]
    }
    """
    try:
        hr_id = _get_current_hr_id()
        if hr_id is None:
            return jsonify({'success': False, 'error': '未登录或无权限'}), 401

        status = request.args.get('status')
        keyword = request.args.get('keyword')

        result = job_service.get_job_list(hr_id, status=status, keyword=keyword)

        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 400

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'获取岗位列表异常: {str(e)}'
        }), 500


@hr_job_bp.route('/stats', methods=['GET'])
def get_job_stats():
    """
    获取岗位统计数据

    响应:
    {
        "success": true,
        "stats": {
            "total": 10,
            "draft": 3,
            "published": 5,
            "closed": 2
        }
    }
    """
    try:
        hr_id = _get_current_hr_id()
        if hr_id is None:
            return jsonify({'success': False, 'error': '未登录或无权限'}), 401

        result = job_service.get_stats(hr_id)
        return jsonify(result), 200

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'获取统计数据异常: {str(e)}'
        }), 500


@hr_job_bp.route('/<int:job_id>', methods=['GET'])
def get_job_detail(job_id):
    """
    查看岗位详情

    响应:
    {
        "success": true,
        "job": {...}
    }
    """
    try:
        hr_id = _get_current_hr_id()
        if hr_id is None:
            return jsonify({'success': False, 'error': '未登录或无权限'}), 401

        result = job_service.get_job_detail(hr_id, job_id)

        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 404

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'获取岗位详情异常: {str(e)}'
        }), 500


@hr_job_bp.route('/<int:job_id>', methods=['PUT'])
def update_job(job_id):
    """
    修改岗位

    请求体:
    {
        "title": "...",
        "department": "...",
        "description": "...",
        "required_skills": [...],
        "experience": "...",
        "education": "..."
    }

    响应:
    {
        "success": true,
        "message": "岗位更新成功",
        "job": {...}
    }
    """
    try:
        hr_id = _get_current_hr_id()
        if hr_id is None:
            return jsonify({'success': False, 'error': '未登录或无权限'}), 401

        data = request.get_json() or {}
        result = job_service.update_job(hr_id, job_id, data)

        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 400

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'更新岗位异常: {str(e)}'
        }), 500


@hr_job_bp.route('/<int:job_id>', methods=['DELETE'])
def delete_job(job_id):
    """
    删除岗位

    响应:
    {
        "success": true,
        "message": "岗位删除成功"
    }
    """
    try:
        hr_id = _get_current_hr_id()
        if hr_id is None:
            return jsonify({'success': False, 'error': '未登录或无权限'}), 401

        result = job_service.delete_job(hr_id, job_id)

        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 400

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'删除岗位异常: {str(e)}'
        }), 500


@hr_job_bp.route('/<int:job_id>/publish', methods=['POST'])
def publish_job(job_id):
    """
    发布岗位

    响应:
    {
        "success": true,
        "message": "岗位发布成功",
        "job": {...}
    }
    """
    try:
        hr_id = _get_current_hr_id()
        if hr_id is None:
            return jsonify({'success': False, 'error': '未登录或无权限'}), 401

        result = job_service.publish_job(hr_id, job_id)

        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 400

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'发布岗位异常: {str(e)}'
        }), 500


@hr_job_bp.route('/<int:job_id>/close', methods=['POST'])
def close_job(job_id):
    """
    关闭岗位

    响应:
    {
        "success": true,
        "message": "岗位关闭成功",
        "job": {...}
    }
    """
    try:
        hr_id = _get_current_hr_id()
        if hr_id is None:
            return jsonify({'success': False, 'error': '未登录或无权限'}), 401

        result = job_service.close_job(hr_id, job_id)

        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 400

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'关闭岗位异常: {str(e)}'
        }), 500
