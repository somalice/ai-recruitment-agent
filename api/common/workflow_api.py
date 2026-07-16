#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工作流状态查询接口模块
"""

from flask import Blueprint, request, jsonify
from workflow.checkpoint import checkpoint_manager
from services.common.observability_service import observability_service

workflow_bp = Blueprint('workflow', __name__)

@workflow_bp.route('/status/<task_id>', methods=['GET'])
def get_workflow_status(task_id):
    """
    查询工作流状态
    """
    try:
        checkpoint = checkpoint_manager.load_checkpoint(task_id)
        
        if not checkpoint:
            return jsonify({
                'success': False,
                'error': '未找到任务状态'
            }), 404
        
        return jsonify({
            'success': True,
            'task_id': task_id,
            'state': checkpoint['state'].value,
            'data': checkpoint.get('data', {}),
            'timestamp': checkpoint.get('timestamp', 0)
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@workflow_bp.route('/resume/<task_id>', methods=['POST'])
def resume_workflow(task_id):
    """
    恢复工作流
    """
    try:
        from workflow.transitions import resume_workflow as resume_workflow_instance
        result = resume_workflow_instance.resume_workflow(task_id)
        
        if result.get('success'):
            return jsonify({
                'success': True,
                'task_id': task_id,
                'state': result.get('state', ''),
                'data': result.get('data', {})
            })
        else:
            return jsonify({
                'success': False,
                'error': result.get('error', '恢复失败')
            }), 500
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@workflow_bp.route('/logs', methods=['GET'])
def get_logs():
    """
    获取Agent调用日志
    """
    try:
        agent_name = request.args.get('agent_name')
        limit = int(request.args.get('limit', 100))
        
        logs = observability_service.get_recent_logs(limit)
        
        if agent_name:
            logs = [log for log in logs if log.get('agent_name') == agent_name]
        
        return jsonify({
            'success': True,
            'logs': logs,
            'count': len(logs)
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@workflow_bp.route('/logs/trace/<trace_id>', methods=['GET'])
def get_log_by_trace(trace_id):
    """
    根据追踪ID获取日志
    """
    try:
        log = observability_service.get_logs_by_trace(trace_id)
        
        if not log:
            return jsonify({
                'success': False,
                'error': '未找到日志'
            }), 404
        
        return jsonify({
            'success': True,
            'log': log
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@workflow_bp.route('/statistics', methods=['GET'])
def get_statistics():
    """
    获取Agent统计信息
    """
    try:
        agent_name = request.args.get('agent_name')
        stats = observability_service.get_agent_statistics(agent_name)
        
        return jsonify({
            'success': True,
            'statistics': stats
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@workflow_bp.route('/candidate/<int:candidate_id>', methods=['GET'])
def get_candidate_workflow(candidate_id):
    from services.workflow.candidate_workflow_service import candidate_workflow_service
    workflow = candidate_workflow_service.get_workflow_dict(candidate_id)
    if not workflow:
        return jsonify({'success': False, 'error': '未找到候选人工作流'}), 404
    return jsonify({'success': True, 'data': workflow})


@workflow_bp.route('/candidate/<int:candidate_id>/events', methods=['GET'])
def get_candidate_workflow_events(candidate_id):
    from services.workflow.candidate_workflow_service import candidate_workflow_service
    events = candidate_workflow_service.get_events_dict(candidate_id)
    return jsonify({'success': True, 'data': {'events': events, 'count': len(events)}})
