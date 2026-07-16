#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HR人才库API
Phase 4.3: HR人才库

路径前缀: /api/hr/talent

权限:
  - HR角色: 允许（只读）
  - Candidate角色: 禁止（403，由auth中间件统一拦截）
  - 未登录: 禁止（401，由auth中间件统一拦截）

数据原则:
  - 全部只读，不修改 Candidate 任何数据
  - 不重新 OCR / 解析 / Embedding / 生成分析报告
  - 直接读取 Candidate 已有数据

接口列表:
  - GET /api/hr/talent            获取候选人列表（支持搜索+筛选）
  - GET /api/hr/talent/stats      获取人才库统计
  - GET /api/hr/talent/<id>       获取候选人详情
  - GET /api/hr/talent/<id>/resume/<resume_id>/download  下载简历文件

为 Sprint 4.4（岗位匹配）预留扩展能力。
"""

import os
from flask import Blueprint, request, jsonify, send_file

from services.hr.talent_service import talent_service, CandidateStatus
from services.auth.auth_service import auth_service

hr_talent_bp = Blueprint('hr_talent', __name__)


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
# 候选人列表（支持搜索+筛选）
# ====================================
@hr_talent_bp.route('', methods=['GET'])
def get_talent_list():
    """
    获取人才库候选人列表

    查询参数:
      - keyword: 搜索关键词（姓名/手机号/邮箱/技能）
      - education: 学历筛选
      - experience: 工作年限筛选（如 "3" 或 "3-5"）
      - interview_status: 面试状态 (none/ongoing/completed)
      - has_evaluation: 是否有评估 (yes/no)
      - status: 候选人统一状态 (uploaded/parsed/interviewing/interview_finished/evaluated)

    响应:
    {
        "success": true,
        "talents": [...],
        "total": 10
    }
    """
    try:
        hr_id, error = _require_hr()
        if error:
            return error

        keyword = request.args.get('keyword')
        education = request.args.get('education')
        experience = request.args.get('experience')
        interview_status = request.args.get('interview_status')
        has_evaluation = request.args.get('has_evaluation')
        status = request.args.get('status')

        result = talent_service.get_talent_list(
            keyword=keyword,
            education=education,
            experience=experience,
            interview_status=interview_status,
            has_evaluation=has_evaluation,
            status=status
        )

        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 400

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'获取人才库列表异常: {str(e)}'
        }), 500


# ====================================
# 人才库统计
# ====================================
@hr_talent_bp.route('/stats', methods=['GET'])
def get_talent_stats():
    """
    获取人才库统计数据

    响应:
    {
        "success": true,
        "stats": {
            "total": 10,
            "uploaded": 2,
            "parsed": 3,
            "interviewing": 1,
            "interview_finished": 2,
            "evaluated": 2
        }
    }
    """
    try:
        hr_id, error = _require_hr()
        if error:
            return error

        result = talent_service.get_stats()
        return jsonify(result), 200

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'获取人才库统计异常: {str(e)}'
        }), 500


# ====================================
# 候选人状态选项（供前端筛选下拉使用）
# ====================================
@hr_talent_bp.route('/status-options', methods=['GET'])
def get_status_options():
    """
    获取候选人状态选项列表

    响应:
    {
        "success": true,
        "options": [
            {"value": "uploaded", "label": "已上传简历"},
            ...
        ]
    }
    """
    try:
        hr_id, error = _require_hr()
        if error:
            return error

        options = [
            {'value': CandidateStatus.UPLOADED, 'label': CandidateStatus.get_label(CandidateStatus.UPLOADED)},
            {'value': CandidateStatus.PARSED, 'label': CandidateStatus.get_label(CandidateStatus.PARSED)},
            {'value': CandidateStatus.INTERVIEWING, 'label': CandidateStatus.get_label(CandidateStatus.INTERVIEWING)},
            {'value': CandidateStatus.INTERVIEW_FINISHED, 'label': CandidateStatus.get_label(CandidateStatus.INTERVIEW_FINISHED)},
            {'value': CandidateStatus.EVALUATED, 'label': CandidateStatus.get_label(CandidateStatus.EVALUATED)},
        ]

        return jsonify({'success': True, 'options': options}), 200

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'获取状态选项异常: {str(e)}'
        }), 500


# ====================================
# 候选人详情
# ====================================
@hr_talent_bp.route('/<int:candidate_id>', methods=['GET'])
def get_talent_detail(candidate_id):
    """
    查看候选人完整详情

    聚合数据（全部只读）:
      - 基础信息（姓名/手机号/邮箱/学历/工作年限）
      - 技能 / 项目经历 / 工作经历（来自 Resume Report）
      - 简历文件信息
      - 简历分析报告
      - 最近面试记录
      - 评估报告

    响应:
    {
        "success": true,
        "talent": {...}
    }
    """
    try:
        hr_id, error = _require_hr()
        if error:
            return error

        result = talent_service.get_talent_detail(candidate_id)

        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 404

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'获取候选人详情异常: {str(e)}'
        }), 500


# ====================================
# 简历文件下载（只读）
# ====================================
@hr_talent_bp.route('/<int:candidate_id>/resume/<int:resume_id>/download', methods=['GET'])
def download_resume(candidate_id, resume_id):
    """
    下载候选人简历文件（只读，不修改任何数据）

    响应: 文件流
    """
    try:
        hr_id, error = _require_hr()
        if error:
            return error

        file_path = talent_service.get_resume_file_path(candidate_id, resume_id)
        if file_path is None:
            return jsonify({'success': False, 'error': '简历文件不存在'}), 404

        # 从路径推导下载文件名
        resume = None
        from models.resume import Resume
        resume = Resume.get_by_id(resume_id)
        download_name = resume.file_name if resume else os.path.basename(file_path)

        return send_file(
            file_path,
            as_attachment=True,
            download_name=download_name
        )

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'下载简历异常: {str(e)}'
        }), 500
