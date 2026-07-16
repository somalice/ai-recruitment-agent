#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""启动服务器"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, init_app

try:
    init_app()
    app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)
except Exception as e:
    print(f"启动失败: {e}")
    import traceback
    traceback.print_exc()