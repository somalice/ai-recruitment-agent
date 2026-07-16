#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
认证权限中间件 (Auth Middleware)
职责:
  - 统一拦截 API 请求，按角色进行权限校验
  - /api/hr/*        -> 需登录 + HR 角色 (未登录 401 / Candidate 403)
  - /api/candidate/interview/* -> 需登录 + Candidate 角色
  - /api/candidate/evaluation/* -> 需登录 + Candidate 角色
  - /api/candidate/chat/*      -> 公开（游客可用）
  - /api/candidate/dashboard   -> 公开（游客可用）
  - /api/consult/*             -> 公开（游客可用）
  - /api/resume/*              -> 公开（游客可用）
  - 页面路由、/api/auth/*、/health -> 公开

注意:
  - 中间件只做权限判定，不处理业务逻辑
  - 游客可访问：智能咨询、简历上传解析
  - 游客禁止：模拟面试、面试记录、评估报告
"""

from flask import request, jsonify

from services.auth.auth_service import auth_service
from core.logger import StructuredLogger

logger = StructuredLogger('auth-middleware')

# HR 专属 API 前缀（需登录 + HR 角色）
HR_API_PREFIXES = (
    '/api/hr/',
)

# Candidate 公开 API 前缀（未登录或 Candidate 可用，HR 禁止）
CANDIDATE_PUBLIC_API_PREFIXES = (
    '/api/candidate/chat',
    '/api/candidate/dashboard',
    '/api/candidate/resume/',
    '/api/consult/',
    '/api/resume/',
)

# Candidate 需登录 API 前缀（仅登录 Candidate 可用）
CANDIDATE_LOGIN_REQUIRED_PREFIXES = (
    '/api/candidate/interview/',
    '/api/candidate/evaluation/',
)

# 公开 API 前缀（无需登录）
PUBLIC_API_PREFIXES = (
    '/api/auth/',
    '/api/workflow',
    '/health',
)


def check_api_permission():
    """
    API 权限校验
    作为 before_request 钩子使用，返回 None 表示放行，返回 Response 表示拦截
    """
    path = request.path

    if not path.startswith('/api/'):
        return None

    if path.startswith(PUBLIC_API_PREFIXES):
        return None

    if path.startswith(HR_API_PREFIXES):
        return _check_hr_api(path)

    if path.startswith(CANDIDATE_LOGIN_REQUIRED_PREFIXES):
        print(f"[DEBUG] 拦截到需登录路径: {path}")
        return _check_candidate_login_required_api(path)

    if path.startswith(CANDIDATE_PUBLIC_API_PREFIXES):
        return _check_candidate_public_api(path)

    return None


def _check_hr_api(path):
    """HR API 权限校验（角色隔离）"""
    user = auth_service.get_current_hr()

    if user is None:
        logger.info('HR接口未登录访问被拒', extra={'path': path})
        return jsonify({
            'success': False,
            'error': '未登录，请先登录',
            'code': 'UNAUTHORIZED'
        }), 401

    if not user.is_hr():
        logger.info('非HR角色访问HR接口被拒', extra={
            'path': path,
            'username': user.username,
            'role': user.role
        })
        return jsonify({
            'success': False,
            'error': '无权限访问HR接口',
            'code': 'FORBIDDEN'
        }), 403

    return None


def _check_candidate_login_required_api(path):
    """
    Candidate 需登录 API 权限校验（面试、评估）（角色隔离）
    - 未登录 -> 401（请登录后使用）
    - Candidate 登录 -> 放行
    - HR 登录 -> 403
    """
    user = auth_service.get_current_candidate()

    if user is None:
        logger.info('Candidate需登录接口未登录访问被拒', extra={'path': path})
        return jsonify({
            'success': False,
            'error': '请登录后使用',
            'code': 'UNAUTHORIZED'
        }), 401

    if user.is_hr():
        logger.info('HR角色访问Candidate需登录接口被拒', extra={
            'path': path,
            'username': user.username
        })
        return jsonify({
            'success': False,
            'error': 'HR无权限访问Candidate接口',
            'code': 'FORBIDDEN'
        }), 403

    return None


def _check_candidate_public_api(path):
    """
    Candidate 公开 API 权限校验（咨询、简历）（角色隔离）
    - 未登录 -> 放行（游客可用）
    - Candidate 登录 -> 放行
    - HR 登录 -> 403
    """
    user = auth_service.get_current_candidate()

    if user is None:
        return None

    if user.is_hr():
        logger.info('HR角色访问Candidate公开接口被拒', extra={
            'path': path,
            'username': user.username
        })
        return jsonify({
            'success': False,
            'error': 'HR无权限访问Candidate接口',
            'code': 'FORBIDDEN'
        }), 403

    return None


def init_auth_middleware(app):
    """在 Flask app 上注册认证中间件"""
    app.before_request(check_api_permission)
    logger.info('认证中间件已注册')