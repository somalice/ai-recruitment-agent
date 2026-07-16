#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HR API 模块 (HR API)
路径前缀: /api/hr
当前阶段(Phase 4.1): 仅提供 Dashboard 占位接口，后续阶段扩展业务功能
"""

from .dashboard_api import hr_dashboard_bp

__all__ = ['hr_dashboard_bp']
