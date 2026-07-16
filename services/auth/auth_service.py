#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
认证服务 (AuthService)
职责:
  - 密码哈希与校验 (使用 werkzeug.security，禁止明文存储)
  - 用户登录校验
  - 会话管理 (基于 Flask session)
  - 测试账号初始化

注意:
  - 本服务仅负责认证与角色判定，不涉及业务逻辑
  - 不调用 LLM，不调用 Matching/Scoring 等业务服务
"""

import uuid
from flask import session

from werkzeug.security import generate_password_hash, check_password_hash

from models.user import User
from core.logger import StructuredLogger

logger = StructuredLogger('auth-service')


class AuthService:
    """认证服务"""

    # Session Key 常量 - 角色隔离
    SESSION_CANDIDATE_USER_ID_KEY = 'candidate_user_id'
    SESSION_CANDIDATE_USERNAME_KEY = 'candidate_username'
    SESSION_CANDIDATE_ROLE_KEY = 'candidate_role'
    SESSION_CANDIDATE_TOKEN_KEY = 'candidate_auth_token'

    SESSION_HR_USER_ID_KEY = 'hr_user_id'
    SESSION_HR_USERNAME_KEY = 'hr_username'
    SESSION_HR_ROLE_KEY = 'hr_role'
    SESSION_HR_TOKEN_KEY = 'hr_auth_token'

    # 兼容旧版Key（逐步淘汰）
    SESSION_USER_ID_KEY = 'user_id'
    SESSION_USERNAME_KEY = 'username'
    SESSION_ROLE_KEY = 'role'
    SESSION_TOKEN_KEY = 'auth_token'

    def __init__(self):
        pass

    # ------------------------------
    # 密码处理
    # ------------------------------
    def hash_password(self, plain_password: str) -> str:
        """生成密码哈希"""
        if not plain_password:
            raise ValueError('密码不能为空')
        return generate_password_hash(plain_password, method='pbkdf2:sha256', salt_length=16)

    def verify_password(self, plain_password: str, password_hash: str) -> bool:
        """校验密码"""
        if not plain_password or not password_hash:
            return False
        return check_password_hash(password_hash, plain_password)

    # ------------------------------
    # 登录 / 登出
    # ------------------------------
    def login(self, username: str, password: str) -> dict:
        """
        用户登录校验

        返回:
            {
                'success': bool,
                'message': str,
                'token': str,
                'role': str,
                'user': dict  # 登录成功时返回
            }
        """
        try:
            if not username or not password:
                return {
                    'success': False,
                    'message': '用户名和密码不能为空',
                    'token': '',
                    'role': ''
                }

            user = User.get_by_username(username.strip())
            if user is None:
                logger.info('登录失败：用户不存在', extra={'username': username})
                return {
                    'success': False,
                    'message': '用户名或密码错误',
                    'token': '',
                    'role': ''
                }

            if not self.verify_password(password, user.password_hash):
                logger.info('登录失败：密码错误', extra={'username': username})
                return {
                    'success': False,
                    'message': '用户名或密码错误',
                    'token': '',
                    'role': ''
                }

            # 登录成功，写入 session
            token = self._generate_token()
            self._set_session(user, token)

            logger.info('登录成功', extra={
                'username': user.username,
                'role': user.role
            })

            return {
                'success': True,
                'message': '登录成功',
                'token': token,
                'role': user.role,
                'user': user.to_public_dict()
            }

        except Exception as e:
            logger.error('登录异常', extra={'username': username, 'error': str(e)})
            return {
                'success': False,
                'message': f'登录异常: {str(e)}',
                'token': '',
                'role': ''
            }

    def logout(self) -> dict:
        """用户登出（兼容旧版，清除所有会话）"""
        try:
            username = session.get(self.SESSION_USERNAME_KEY)
            session.clear()
            logger.info('用户登出', extra={'username': username})
            return {'success': True, 'message': '已登出'}
        except Exception as e:
            logger.error('登出异常', extra={'error': str(e)})
            return {'success': False, 'message': f'登出异常: {str(e)}'}

    def candidate_login(self, username: str, password: str) -> dict:
        """
        Candidate角色登录（角色隔离）
        
        返回:
            {'success': bool, 'message': str, 'token': str, 'role': str, 'user': dict}
        """
        try:
            user = User.get_by_username(username.strip())
            if not user or not self.verify_password(password, user.password_hash):
                return {'success': False, 'message': '用户名或密码错误', 'token': '', 'role': ''}
            
            if user.role != User.ROLE_CANDIDATE:
                return {'success': False, 'message': '该账号不是候选人账号', 'token': '', 'role': ''}

            token = self._generate_token()
            self._set_candidate_session(user, token)

            logger.info('Candidate登录成功', extra={'username': user.username})
            print(f"[AUTH] type=candidate user_id={user.id} token={token}")

            return {
                'success': True,
                'message': '登录成功',
                'token': token,
                'role': user.role,
                'user': user.to_public_dict()
            }
        except Exception as e:
            logger.error('Candidate登录异常', extra={'username': username, 'error': str(e)})
            return {'success': False, 'message': f'登录异常: {str(e)}', 'token': '', 'role': ''}

    def hr_login(self, username: str, password: str) -> dict:
        """
        HR角色登录（角色隔离）
        
        返回:
            {'success': bool, 'message': str, 'token': str, 'role': str, 'user': dict}
        """
        try:
            user = User.get_by_username(username.strip())
            if not user or not self.verify_password(password, user.password_hash):
                return {'success': False, 'message': '用户名或密码错误', 'token': '', 'role': ''}
            
            if user.role != User.ROLE_HR:
                return {'success': False, 'message': '该账号不是HR账号', 'token': '', 'role': ''}

            token = self._generate_token()
            self._set_hr_session(user, token)

            logger.info('HR登录成功', extra={'username': user.username})

            return {
                'success': True,
                'message': '登录成功',
                'token': token,
                'role': user.role,
                'user': user.to_public_dict()
            }
        except Exception as e:
            logger.error('HR登录异常', extra={'username': username, 'error': str(e)})
            return {'success': False, 'message': f'登录异常: {str(e)}', 'token': '', 'role': ''}

    def candidate_logout(self) -> dict:
        """Candidate登出（仅清除Candidate会话）"""
        try:
            username = session.get(self.SESSION_CANDIDATE_USERNAME_KEY)
            self._clear_candidate_session()
            logger.info('Candidate登出', extra={'username': username})
            return {'success': True, 'message': '已登出'}
        except Exception as e:
            logger.error('Candidate登出异常', extra={'error': str(e)})
            return {'success': False, 'message': f'登出异常: {str(e)}'}

    def hr_logout(self) -> dict:
        """HR登出（仅清除HR会话）"""
        try:
            username = session.get(self.SESSION_HR_USERNAME_KEY)
            self._clear_hr_session()
            logger.info('HR登出', extra={'username': username})
            return {'success': True, 'message': '已登出'}
        except Exception as e:
            logger.error('HR登出异常', extra={'error': str(e)})
            return {'success': False, 'message': f'登出异常: {str(e)}'}

    # ------------------------------
    # 会话查询（角色隔离）
    # ------------------------------
    def get_current_user(self):
        """
        获取当前登录用户对象（兼容旧版）
        优先检查角色隔离的会话
        """
        candidate_user_id = session.get(self.SESSION_CANDIDATE_USER_ID_KEY)
        if candidate_user_id:
            return User.get_by_id(candidate_user_id)
        
        hr_user_id = session.get(self.SESSION_HR_USER_ID_KEY)
        if hr_user_id:
            return User.get_by_id(hr_user_id)
        
        user_id = session.get(self.SESSION_USER_ID_KEY)
        if user_id:
            return User.get_by_id(user_id)
        
        return None

    def get_current_candidate(self):
        """获取当前登录的Candidate用户"""
        user_id = session.get(self.SESSION_CANDIDATE_USER_ID_KEY)
        if not user_id:
            return None
        return User.get_by_id(user_id)

    def get_current_hr(self):
        """获取当前登录的HR用户"""
        user_id = session.get(self.SESSION_HR_USER_ID_KEY)
        if not user_id:
            return None
        return User.get_by_id(user_id)

    def is_candidate_logged_in(self) -> bool:
        """Candidate是否已登录"""
        return session.get(self.SESSION_CANDIDATE_USER_ID_KEY) is not None

    def is_hr_logged_in(self) -> bool:
        """HR是否已登录"""
        return session.get(self.SESSION_HR_USER_ID_KEY) is not None
        """
        获取当前登录用户对象
        未登录返回 None
        """
        user_id = session.get(self.SESSION_USER_ID_KEY)
        if not user_id:
            return None
        return User.get_by_id(user_id)

    def get_current_user_info(self) -> dict:
        """获取当前登录用户信息（dict）- 角色隔离版本"""
        candidate_user = self.get_current_candidate()
        hr_user = self.get_current_hr()
        
        if candidate_user and hr_user:
            return {
                'logged_in': True,
                'candidate_logged_in': True,
                'hr_logged_in': True,
                'user': candidate_user.to_public_dict(),
                'candidate_user': candidate_user.to_public_dict(),
                'hr_user': hr_user.to_public_dict()
            }
        elif candidate_user:
            return {
                'logged_in': True,
                'candidate_logged_in': True,
                'hr_logged_in': False,
                'user': candidate_user.to_public_dict(),
                'candidate_user': candidate_user.to_public_dict()
            }
        elif hr_user:
            return {
                'logged_in': True,
                'candidate_logged_in': False,
                'hr_logged_in': True,
                'user': hr_user.to_public_dict(),
                'hr_user': hr_user.to_public_dict()
            }
        return {'logged_in': False}

    def is_logged_in(self) -> bool:
        """是否已登录"""
        return session.get(self.SESSION_USER_ID_KEY) is not None

    def current_role(self) -> str:
        """当前用户角色，未登录返回空字符串"""
        return session.get(self.SESSION_ROLE_KEY, '')

    # ------------------------------
    # 用户管理
    # ------------------------------
    def create_user(self, username: str, password: str, role: str = 'candidate') -> dict:
        """
        创建用户

        返回:
            {'success': bool, 'message': str, 'user': dict}
        """
        try:
            if role not in (User.ROLE_CANDIDATE, User.ROLE_HR):
                return {'success': False, 'message': f'非法角色: {role}'}

            existing = User.get_by_username(username)
            if existing is not None:
                return {'success': False, 'message': f'用户名已存在: {username}'}

            user = User(
                username=username,
                password_hash=self.hash_password(password),
                role=role
            )
            user.save()

            logger.info('用户创建成功', extra={'username': username, 'role': role})

            return {
                'success': True,
                'message': '用户创建成功',
                'user': user.to_public_dict()
            }
        except Exception as e:
            logger.error('用户创建异常', extra={'username': username, 'error': str(e)})
            return {'success': False, 'message': f'用户创建异常: {str(e)}'}

    # ------------------------------
    # 测试账号初始化
    # ------------------------------
    def init_default_users(self) -> dict:
        """
        初始化默认测试账号
        - admin / 123456 (HR 角色)
        在数据库初始化后调用，幂等执行
        """
        result = {'created': [], 'skipped': []}

        default_accounts = [
            {'username': 'admin', 'password': '123456', 'role': User.ROLE_HR},
        ]

        for acc in default_accounts:
            existing = User.get_by_username(acc['username'])
            if existing is not None:
                result['skipped'].append(acc['username'])
                continue

            create_result = self.create_user(
                username=acc['username'],
                password=acc['password'],
                role=acc['role']
            )
            if create_result['success']:
                result['created'].append(acc['username'])
            else:
                logger.error('默认账号创建失败', extra={
                    'username': acc['username'],
                    'error': create_result.get('message')
                })

        logger.info('默认账号初始化完成', extra=result)
        return result

    # ------------------------------
    # 内部工具
    # ------------------------------
    def _set_session(self, user: User, token: str):
        """写入会话（兼容旧版）"""
        session[self.SESSION_USER_ID_KEY] = user.id
        session[self.SESSION_USERNAME_KEY] = user.username
        session[self.SESSION_ROLE_KEY] = user.role
        session[self.SESSION_TOKEN_KEY] = token

    def _set_candidate_session(self, user: User, token: str):
        """写入Candidate会话（角色隔离）"""
        session[self.SESSION_CANDIDATE_USER_ID_KEY] = user.id
        session[self.SESSION_CANDIDATE_USERNAME_KEY] = user.username
        session[self.SESSION_CANDIDATE_ROLE_KEY] = user.role
        session[self.SESSION_CANDIDATE_TOKEN_KEY] = token

    def _set_hr_session(self, user: User, token: str):
        """写入HR会话（角色隔离）"""
        session[self.SESSION_HR_USER_ID_KEY] = user.id
        session[self.SESSION_HR_USERNAME_KEY] = user.username
        session[self.SESSION_HR_ROLE_KEY] = user.role
        session[self.SESSION_HR_TOKEN_KEY] = token

    def _clear_candidate_session(self):
        """清除Candidate会话"""
        keys = [
            self.SESSION_CANDIDATE_USER_ID_KEY,
            self.SESSION_CANDIDATE_USERNAME_KEY,
            self.SESSION_CANDIDATE_ROLE_KEY,
            self.SESSION_CANDIDATE_TOKEN_KEY,
        ]
        for key in keys:
            session.pop(key, None)

    def _clear_hr_session(self):
        """清除HR会话"""
        keys = [
            self.SESSION_HR_USER_ID_KEY,
            self.SESSION_HR_USERNAME_KEY,
            self.SESSION_HR_ROLE_KEY,
            self.SESSION_HR_TOKEN_KEY,
        ]
        for key in keys:
            session.pop(key, None)

    def _generate_token(self) -> str:
        """生成会话令牌"""
        return uuid.uuid4().hex


# 单例
auth_service = AuthService()
authService = auth_service
