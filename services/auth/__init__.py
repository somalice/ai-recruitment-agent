#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
认证服务模块 (Auth Service)
负责: 用户登录校验、密码哈希、会话管理、测试账号初始化
"""

from .auth_service import authService, auth_service

__all__ = ['authService', 'auth_service']
