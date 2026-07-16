#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HR岗位匹配API
Sprint 4.4: HR岗位匹配与候选人排序

路径前缀: /api/hr/matching

权限:
  - HR角色: 允许
  - Candidate角色: 禁止（403，由auth中间件统一拦截）
  - 未登录: 禁止（401，由auth中间件统一拦截）

数据原则:
  - 直接读取人才库已存在的数据（Candidate + Resume）
  - 禁止重新解析简历、禁止重新OCR、禁止重新生成简历分析报告
  - 禁止调用ResumeService
  - 禁止使用Interview Evaluation作为匹配依据

接口列表:
  - POST /api/hr/matching/start      启动岗位匹配
  - GET /api/hr/matching/{job_id}    获取匹配结果列表
  - GET /api/hr/matching/{job_id}/{candidate_id} 查看匹配详情
"""

from flask import Blueprint, request, jsonify

from services.hr.matching_service import matching_service
from services.auth.auth_service import auth_service

hr_matching_bp = Blueprint('hr_matching', __name__)


def _get_current_hr_id():
    """获取当前登录HR的ID"""
    user = auth_service.get_current_hr()
    if user and user.is_hr():
        return user.id
    return None


def _require_hr():
    """
    校验HR登录状态
    返回 (hr_id, error_response)
    若 hr_id 为 None 且 error_response 不为 None，则直接返回错误
    """
    hr_id = _get_current_hr_id()
    if hr_id is None:
        return None, (jsonify({'success': False, 'error': '未登录或无权限'}), 401)
    return hr_id, None


# ====================================
# 启动岗位匹配
# ====================================
@hr_matching_bp.route('/start', methods=['POST'])
def start_matching():
    """
    启动岗位匹配

    请求体:
    {
        "job_id": 1
    }

    响应:
    {
        "success": true,
        "message": "匹配完成，共找到 5 位候选人",
        "job_id": 1,
        "job_title": "Python开发工程师",
        "matched_count": 5,
        "results": [...]
    }
    """
    try:
        hr_id, error = _require_hr()
        if error:
            return error

        data = request.get_json() or {}
        job_id = data.get('job_id')

        if job_id is None:
            return jsonify({'success': False, 'error': '缺少job_id参数'}), 400

        result = matching_service.start_matching(job_id, hr_id)

        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 400

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'启动匹配异常: {str(e)}'
        }), 500


# ====================================
# 获取岗位匹配结果列表
# ====================================
@hr_matching_bp.route('/<int:job_id>', methods=['GET'])
def get_matching_results(job_id):
    """
    获取岗位匹配结果列表

    响应:
    {
        "success": true,
        "job": {...},
        "results": [
            {
                "id": 1,
                "job_id": 1,
                "candidate_id": 1,
                "total_score": 85.5,
                "skill_score": 90.0,
                "project_score": 80.0,
                "experience_score": 85.0,
                "education_score": 70.0,
                "other_score": 90.0,
                "match_reason": "...",
                "weakness_analysis": "...",
                "candidate": {
                    "id": 1,
                    "name": "张三",
                    "phone": "13800138000",
                    "email": "zhangsan@example.com",
                    "education": "本科",
                    "work_years": 5,
                    "skills": ["Python", "Flask", "MySQL"]
                }
            }
        ],
        "total": 5
    }
    """
    try:
        hr_id, error = _require_hr()
        if error:
            return error

        result = matching_service.get_matching_results(job_id, hr_id)

        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 404

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'获取匹配结果异常: {str(e)}'
        }), 500


# ====================================
# 获取匹配详情
# ====================================
@hr_matching_bp.route('/<int:job_id>/<int:candidate_id>', methods=['GET'])
def get_matching_detail(job_id, candidate_id):
    """
    获取单个匹配详情

    响应:
    {
        "success": true,
        "result": {
            "id": 1,
            "job_id": 1,
            "candidate_id": 1,
            "total_score": 85.5,
            "skill_score": 90.0,
            "project_score": 80.0,
            "experience_score": 85.0,
            "education_score": 70.0,
            "other_score": 90.0,
            "match_reason": "...",
            "weakness_analysis": "...",
            "score_details": {...},
            "job": {...},
            "candidate": {...}
        }
    }
    """
    try:
        hr_id, error = _require_hr()
        if error:
            return error

        result = matching_service.get_matching_detail(job_id, candidate_id, hr_id)

        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 404

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'获取匹配详情异常: {str(e)}'
        }), 500
