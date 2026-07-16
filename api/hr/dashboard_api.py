#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HR Dashboard API (占位)
路径前缀: /api/hr

当前阶段(Phase 4.1):
  - 仅返回欢迎信息和后续模块入口占位
  - 不实现具体业务功能（岗位管理/人才库/匹配/面试管理等留待后续Phase）

后续阶段将扩展:
  - 岗位管理  /api/hr/jobs/*
  - 人才库    /api/hr/talent/*
  - 岗位匹配  /api/hr/matching/*
  - 面试管理  /api/hr/interviews/*
"""

from flask import Blueprint, jsonify

from services.auth.auth_service import auth_service

hr_dashboard_bp = Blueprint('hr_dashboard', __name__)


@hr_dashboard_bp.route('/dashboard', methods=['GET'])
def get_hr_dashboard():
    """
    获取 HR Dashboard 数据

    响应格式:
    {
        "success": true,
        "data": {
            "welcome": {
                "greeting": "欢迎HR登录，admin！",
                "subtitle": "这是您的招聘管理工作台"
            },
            "user": {
                "id": 1,
                "username": "admin",
                "role": "hr"
            },
            "modules": [
                {
                    "key": "jobs",
                    "title": "岗位管理",
                    "desc": "管理招聘岗位与JD",
                    "icon": "💼",
                    "available": false
                },
                ...
            ]
        }
    }
    """
    try:
        user = auth_service.get_current_hr()
        if user is None:
            return jsonify({
                'success': False,
                'error': '未登录'
            }), 401

        dashboard_data = {
            'welcome': {
                'greeting': f'欢迎HR登录，{user.username}！',
                'subtitle': '这是您的招聘管理工作台'
            },
            'user': user.to_public_dict(),
            'modules': _get_module_placeholders()
        }

        response = jsonify({
            'success': True,
            'data': dashboard_data
        })
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
        return response, 200

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'获取HR Dashboard数据异常: {str(e)}'
        }), 500


def _get_module_placeholders():
    """返回后续模块占位列表"""
    return [
        {
            'key': 'jobs',
            'title': '岗位管理',
            'desc': '管理招聘岗位、JD与岗位需求',
            'icon': '💼',
            'available': True,
            'route': '/hr/jobs'
        },
        {
            'key': 'talent',
            'title': '人才库',
            'desc': '查看候选人简历与人才储备',
            'icon': '👥',
            'available': True,
            'route': '/hr/talent'
        },
        {
            'key': 'matching',
            'title': '岗位匹配',
            'desc': '岗位-候选人智能匹配与排序',
            'icon': '🎯',
            'available': True,
            'route': '/hr/matching'
        },
        {
            'key': 'interviews',
            'title': '面试管理',
            'desc': '管理面试邀请与面试流程',
            'icon': '📅',
            'available': True,
            'route': '/hr/interview'
        }
    ]
