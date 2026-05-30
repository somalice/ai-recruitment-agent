#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI智能招聘系统 - Flask主程序
"""

import os
import datetime
from dotenv import load_dotenv

# 加载环境变量（这是配置，必须在任何初始化之前执行）
load_dotenv()

from flask import Flask, render_template, jsonify

app = Flask(__name__)

app.config['JSON_AS_ASCII'] = False
app.config['JSON_SORT_KEYS'] = False

# 导入并注册 Blueprint（统一使用 url_prefix）
# 注意：Blueprint 导入时不会触发服务初始化（已改为延迟初始化）
from api.chat_api import consult_bp
from api.resume_api import resume_bp

# 注册 Blueprint 并打印日志
app.register_blueprint(consult_bp, url_prefix='/api/consult')
print("✅ consult_bp 已注册到 /api/consult")

app.register_blueprint(resume_bp, url_prefix='/api/resume')
print("✅ resume_bp 已注册到 /api/resume")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/consult')
def consult_page():
    return render_template('consult.html')

@app.route('/resume')
def resume_page():
    return render_template('resume.html')

@app.route('/health')
def health():
    return jsonify({
        'status': 'healthy',
        'service': 'AI智能招聘系统',
        'version': '2.0.0',
        'endpoints': {
            '/api/consult/chat': 'AI招聘咨询',
            '/api/resume/analyze': '简历分析',
            '/api/resume/test': '测试接口',
            '/api/resume/batch': '批量分析'
        },
        'pages': {
            '/': '首页',
            '/consult': '招聘咨询',
            '/resume': '简历筛选'
        },
        'timestamp': datetime.datetime.now().isoformat()
    })

@app.errorhandler(404)
def not_found(error):
    return jsonify({'success': False, 'error': '请求的资源不存在'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'success': False, 'error': '服务器内部错误'}), 500

if __name__ == '__main__':
    # 判断是否是debug reloader的子进程
    # 在debug模式下，WERKZEUG_RUN_MAIN环境变量会被设置为"true"
    is_reloader_process = os.environ.get("WERKZEUG_RUN_MAIN") == "true"
    
    # 只有在子进程（实际运行应用的进程）中才打印启动日志
    # 在debug模式下，首次启动时主进程会fork出子进程并设置WERKZEUG_RUN_MAIN=true
    if is_reloader_process:
        print("=" * 60)
        print("🤖 AI智能招聘系统 v2.0 启动中...")
        print("=" * 60)
        print(f"🌐 首页: http://localhost:5000")
        print(f"💬 招聘咨询: http://localhost:5000/consult")
        print(f"📄 简历筛选: http://localhost:5000/resume")
        print(f"📚 健康检查: http://localhost:5000/health")
        print("=" * 60)
        print("⌛ 服务将在首次请求时初始化...")
    
    debug_mode = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'
    
    app.run(host='0.0.0.0', port=5000, debug=debug_mode)
