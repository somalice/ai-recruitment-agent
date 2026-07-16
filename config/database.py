#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库配置
"""

import os

DATABASE_CONFIG = {
    'uri': os.environ.get(
        'DATABASE_URI',
        'sqlite:///f:/project_3/data/example_db.sqlite'
    ),
    'echo': False,
    'pool_recycle': 300,
    'pool_pre_ping': True
}