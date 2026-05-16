#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI智能招聘系统 - Flask主程序
功能：AI招聘咨询 + AI简历筛选
技术栈：Flask + LangChain + DeepSeek API + RAG
"""

import os
import datetime
from dotenv import load_dotenv
load_dotenv()

from flask import Flask, render_template, jsonify
from api.chat_api import chat_bp
from api.resume_api import resume_bp

app = Flask(__name__)

app.config['JSON_AS_ASCII'] = False
app.config['JSON_SORT_KEYS'] = False

app.register_blueprint(chat_bp, url_prefix='/api')
app.register_blueprint(resume_bp, url_prefix='/api')

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/health')
def health():
    return jsonify({
        'status': 'healthy',
        'service': 'AI智能招聘系统',
        'version': '1.0.0',
        'timestamp': datetime.datetime.now().isoformat()
    })

@app.errorhandler(404)
def not_found(error):
    return jsonify({
        'success': False,
        'error': '请求的资源不存在'
    }), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        'success': False,
        'error': '服务器内部错误'
    }), 500

@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify({
        'success': False,
        'error': '请求方法不允许'
    }), 405

@app.before_request
def log_request():
    pass

@app.after_request
def after_request(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    return response

if __name__ == '__main__':
    print("=" * 50)
    print("🤖 AI智能招聘系统启动中...")
    print("=" * 50)
    print(f"📅 启动时间: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🌐 访问地址: http://localhost:5000")
    print(f"📚 健康检查: http://localhost:5000/health")
    print("=" * 50)

    debug_mode = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'

    app.run(
        host='0.0.0.0',
        port=5000,
        debug=debug_mode
    )
