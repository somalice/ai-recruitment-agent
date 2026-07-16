#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
可观测性服务
提供日志记录和监控功能
"""

import json
from typing import Dict, Any, List, Optional
from models.agent_log import AgentLog
from core.logger import agent_logger, structured_logger


class ObservabilityService:
    """可观测性服务"""
    
    def log_agent_call(self, agent_name: str, input_data: Dict[str, Any],
                       output_data: Dict[str, Any], tool_calls: List[Dict[str, Any]],
                       latency: float, tokens_used: int = 0, error: str = "",
                       status: str = "success", trace_id: str = "") -> None:
        """记录Agent调用日志"""
        try:
            log_entry = AgentLog(
                agent_name=agent_name,
                input_data=json.dumps(input_data, ensure_ascii=False),
                output_data=json.dumps(output_data, ensure_ascii=False),
                tool_calls=json.dumps(tool_calls, ensure_ascii=False),
                latency=latency,
                tokens_used=tokens_used,
                error=error,
                status=status,
                trace_id=trace_id
            )
            log_entry.save()
            
            agent_logger.log_agent_call(
                agent_name=agent_name,
                input_data=input_data,
                output_data=output_data,
                tool_calls=tool_calls,
                latency=latency,
                tokens_used=tokens_used,
                error=error,
                status=status,
                trace_id=trace_id
            )
        
        except Exception as e:
            structured_logger.error(f"保存Agent日志失败: {str(e)}")
    
    def get_logs_by_agent(self, agent_name: str, limit: int = 100) -> List[Dict[str, Any]]:
        """获取指定Agent的日志"""
        logs = AgentLog.get_by_agent_name(agent_name)[:limit]
        return [log.to_dict() for log in logs]
    
    def get_logs_by_trace(self, trace_id: str) -> Optional[Dict[str, Any]]:
        """根据追踪ID获取日志"""
        log = AgentLog.get_by_trace_id(trace_id)
        return log.to_dict() if log else None
    
    def get_recent_logs(self, limit: int = 100) -> List[Dict[str, Any]]:
        """获取最近的日志"""
        logs = AgentLog.get_recent_logs(limit)
        return [log.to_dict() for log in logs]
    
    def get_error_logs(self, limit: int = 100) -> List[Dict[str, Any]]:
        """获取错误日志"""
        logs = AgentLog.get_by_status('failed')[:limit]
        return [log.to_dict() for log in logs]
    
    def get_agent_statistics(self, agent_name: str = None) -> Dict[str, Any]:
        """获取Agent统计信息"""
        try:
            if agent_name:
                logs = AgentLog.get_by_agent_name(agent_name)
            else:
                logs = AgentLog.get_all()
            
            total = len(logs)
            success = sum(1 for log in logs if log.status == 'success')
            failed = sum(1 for log in logs if log.status == 'failed')
            avg_latency = sum(log.latency or 0 for log in logs) / total if total > 0 else 0
            total_tokens = sum(log.tokens_used or 0 for log in logs)
            
            return {
                'total_calls': total,
                'success_rate': round(success / total * 100, 2) if total > 0 else 0,
                'success_count': success,
                'failed_count': failed,
                'avg_latency_ms': round(avg_latency, 2),
                'total_tokens': total_tokens,
                'avg_tokens': round(total_tokens / total, 2) if total > 0 else 0
            }
        
        except Exception as e:
            return {'error': str(e)}


observability_service = ObservabilityService()