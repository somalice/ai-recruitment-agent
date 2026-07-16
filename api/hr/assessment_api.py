#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HR评估报告API
路径前缀: /api/hr/assessment

接口列表:
  - GET /api/hr/assessment/{candidate_id}      获取HR评估报告
  - GET /api/hr/assessment/{candidate_id}/detail  获取详细评估报告（含job_id）
"""

from flask import Blueprint, jsonify, request

from services.hr.assessment_service import assessment_service
from services.auth.auth_service import auth_service

hr_assessment_bp = Blueprint('hr_assessment', __name__)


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
    """
    hr_id = _get_current_hr_id()
    if hr_id is None:
        return None, (jsonify({'success': False, 'error': '未登录或无权限'}), 403)
    return hr_id, None


# ====================================
# 获取HR评估报告
# ====================================
@hr_assessment_bp.route('/<int:candidate_id>', methods=['GET'])
def get_assessment(candidate_id):
    """
    获取HR评估报告

    查询参数:
      - job_id: 岗位ID（可选，用于获取岗位匹配结果）

    响应:
    {
        "success": true,
        "assessment": {
            "candidate_id": 1,
            "job_id": 5,
            "overall_score": 85.5,
            "overall_level": "良好",
            "basic_info": {...},
            "matching": {...},
            "skill_analysis": {...},
            "interview": {...},
            "risk_analysis": {...},
            "hiring_suggestion": {...}
        }
    }
    """
    try:
        hr_id, error = _require_hr()
        if error:
            return error

        job_id = request.args.get('job_id', type=int)

        result = assessment_service.get_assessment(candidate_id, job_id)

        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 400

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'获取HR评估报告异常: {str(e)}'
        }), 500


# ====================================
# 获取详细评估报告（含岗位匹配）
# ====================================
@hr_assessment_bp.route('/<int:candidate_id>/detail', methods=['GET'])
def get_assessment_detail(candidate_id):
    """
    获取详细HR评估报告

    查询参数:
      - job_id: 岗位ID（必选，用于获取岗位匹配结果）

    响应:
    {
        "success": true,
        "assessment": {...}
    }
    """
    try:
        hr_id, error = _require_hr()
        if error:
            return error

        job_id = request.args.get('job_id', type=int)
        if not job_id:
            return jsonify({
                'success': False,
                'error': '请提供岗位ID (job_id)'
            }), 400

        result = assessment_service.get_assessment(candidate_id, job_id)

        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 400

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'获取HR评估报告异常: {str(e)}'
        }), 500
