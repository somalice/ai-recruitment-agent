#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
认证 API 接口 (Auth API)
路径前缀: /api/auth

接口列表:
  - POST /api/auth/login              用户登录（兼容旧版）
  - POST /api/auth/logout             用户登出（清除所有会话）
  - POST /api/auth/candidate/login    Candidate登录（角色隔离）
  - POST /api/auth/candidate/logout   Candidate登出（角色隔离）
  - POST /api/auth/hr/login           HR登录（角色隔离）
  - POST /api/auth/hr/logout          HR登出（角色隔离）
  - GET  /api/auth/current_user       获取当前登录用户
"""

from flask import Blueprint, request, jsonify

from services.auth.auth_service import auth_service

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['POST'])
def login():
    """
    用户登录接口（兼容旧版，根据角色自动路由）

    请求格式:
    {
        "username": "admin",
        "password": "123456"
    }

    响应格式（成功）:
    {
        "success": true,
        "message": "登录成功",
        "token": "xxx",
        "role": "hr",
        "user": {
            "id": 1,
            "username": "admin",
            "role": "hr",
            "created_at": "..."
        }
    }
    """
    try:
        data = request.get_json(silent=True) or {}

        username = data.get('username', '').strip()
        password = data.get('password', '')

        if not username or not password:
            return jsonify({
                'success': False,
                'message': '用户名和密码不能为空',
                'token': '',
                'role': ''
            }), 400

        result = auth_service.login(username, password)

        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 401

    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'登录接口异常: {str(e)}',
            'token': '',
            'role': ''
        }), 500


@auth_bp.route('/logout', methods=['POST'])
def logout():
    """
    用户登出接口（清除所有会话）
    """
    try:
        result = auth_service.logout()
        return jsonify(result), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'登出接口异常: {str(e)}'
        }), 500


@auth_bp.route('/candidate/login', methods=['POST'])
def candidate_login():
    """
    Candidate登录接口（角色隔离）
    """
    print("[DEBUG] candidate_login route accessed!")
    try:
        data = request.get_json(silent=True) or {}

        username = data.get('username', '').strip()
        password = data.get('password', '')

        if not username or not password:
            return jsonify({
                'success': False,
                'message': '用户名和密码不能为空',
                'token': '',
                'role': ''
            }), 400

        result = auth_service.candidate_login(username, password)

        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 401

    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'登录接口异常: {str(e)}',
            'token': '',
            'role': ''
        }), 500


@auth_bp.route('/candidate/logout', methods=['POST'])
def candidate_logout():
    """
    Candidate登出接口（仅清除Candidate会话，不影响HR会话）
    
    响应格式:
    {
        "success": true,
        "message": "已登出"
    }
    """
    try:
        result = auth_service.candidate_logout()
        return jsonify(result), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'登出接口异常: {str(e)}'
        }), 500


@auth_bp.route('/hr/login', methods=['POST'])
def hr_login():
    """
    HR登录接口（角色隔离）
    
    请求格式:
    {
        "username": "admin",
        "password": "123456"
    }

    响应格式（成功）:
    {
        "success": true,
        "message": "登录成功",
        "token": "xxx",
        "role": "hr",
        "user": {...}
    }

    响应格式（失败）:
    {
        "success": false,
        "message": "该账号不是HR账号",
        "token": "",
        "role": ""
    }
    """
    try:
        data = request.get_json(silent=True) or {}

        username = data.get('username', '').strip()
        password = data.get('password', '')

        if not username or not password:
            return jsonify({
                'success': False,
                'message': '用户名和密码不能为空',
                'token': '',
                'role': ''
            }), 400

        result = auth_service.hr_login(username, password)

        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 401

    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'登录接口异常: {str(e)}',
            'token': '',
            'role': ''
        }), 500


@auth_bp.route('/hr/logout', methods=['POST'])
def hr_logout():
    """
    HR登出接口（仅清除HR会话，不影响Candidate会话）
    
    响应格式:
    {
        "success": true,
        "message": "已登出"
    }
    """
    try:
        result = auth_service.hr_logout()
        return jsonify(result), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'登出接口异常: {str(e)}'
        }), 500


@auth_bp.route('/register', methods=['POST'])
def register():
    """
    用户注册接口（Candidate角色）

    请求格式:
    {
        "username": "user123",
        "password": "123456",
        "email": "user@example.com"  // 可选
    }

    响应格式（成功）:
    {
        "success": true,
        "message": "注册成功",
        "user": {
            "id": 2,
            "username": "user123",
            "role": "candidate",
            "created_at": "..."
        }
    }

    响应格式（失败）:
    {
        "success": false,
        "message": "用户名已存在"
    }
    """
    try:
        data = request.get_json(silent=True) or {}

        username = data.get('username', '').strip()
        password = data.get('password', '')
        email = data.get('email', '').strip()

        if not username:
            return jsonify({
                'success': False,
                'message': '用户名不能为空'
            }), 400

        if not password:
            return jsonify({
                'success': False,
                'message': '密码不能为空'
            }), 400

        if len(password) < 6:
            return jsonify({
                'success': False,
                'message': '密码至少需要6位'
            }), 400

        result = auth_service.create_user(username, password, role='candidate')

        if result['success']:
            if email:
                from models.candidate import Candidate
                from models.db import db
                user = result['user']
                candidate = Candidate(
                    name=username,
                    email=email,
                    user_id=user['id']
                )
                candidate.save()

                try:
                    from services.workflow.candidate_workflow_service import candidate_workflow_service
                    candidate_workflow_service.get_or_create_workflow(candidate.id)
                    print(f"[Auth] Workflow已创建: candidate_id={candidate.id}")
                except Exception as e:
                    print(f"[Auth] Workflow创建失败: {str(e)}")

            return jsonify(result), 200
        else:
            return jsonify(result), 400

    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'注册接口异常: {str(e)}'
        }), 500


@auth_bp.route('/current_user', methods=['GET'])
def current_user():
    """
    获取当前登录用户信息

    响应格式（已登录）:
    {
        "success": true,
        "logged_in": true,
        "user": {
            "id": 1,
            "username": "admin",
            "role": "hr",
            "created_at": "..."
        }
    }

    响应格式（未登录）:
    {
        "success": true,
        "logged_in": false
    }
    """
    try:
        info = auth_service.get_current_user_info()
        return jsonify({
            'success': True,
            **info
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取用户信息异常: {str(e)}'
        }), 500
