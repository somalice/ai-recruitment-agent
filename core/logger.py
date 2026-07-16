#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一日志模块
提供结构化日志记录功能
"""

import logging
import json
import uuid
from typing import Dict, Any, Optional, List
from datetime import datetime


class StructuredLogger:
    """结构化日志记录器"""
    
    def __init__(self, name: str = "ai-recruitment"):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)
        
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
    
    def _format_message(self, message: str, extra: Optional[Dict[str, Any]] = None) -> str:
        """格式化日志消息"""
        if extra:
            try:
                extra_str = json.dumps(extra, ensure_ascii=False)
                return f"{message} | {extra_str}"
            except:
                return message
        return message
    
    def debug(self, message: str, extra: Optional[Dict[str, Any]] = None) -> None:
        """调试日志"""
        self.logger.debug(self._format_message(message, extra))
    
    def info(self, message: str, extra: Optional[Dict[str, Any]] = None) -> None:
        """信息日志"""
        self.logger.info(self._format_message(message, extra))
    
    def warning(self, message: str, extra: Optional[Dict[str, Any]] = None) -> None:
        """警告日志"""
        self.logger.warning(self._format_message(message, extra))
    
    def error(self, message: str, extra: Optional[Dict[str, Any]] = None) -> None:
        """错误日志"""
        self.logger.error(self._format_message(message, extra))
    
    def critical(self, message: str, extra: Optional[Dict[str, Any]] = None) -> None:
        """严重错误日志"""
        self.logger.critical(self._format_message(message, extra))


class AgentLogger:
    """Agent调用日志记录器"""
    
    def __init__(self):
        self.structured_logger = StructuredLogger("agent")
    
    def log_agent_call(self, agent_name: str, input_data: Dict[str, Any], 
                      output_data: Dict[str, Any], tool_calls: List[Dict[str, Any]],
                      latency: float, tokens_used: int = 0, error: str = "",
                      status: str = "success", trace_id: Optional[str] = None) -> Dict[str, Any]:
        """记录Agent调用日志"""
        if not trace_id:
            trace_id = str(uuid.uuid4())
        
        log_entry = {
            'agent_name': agent_name,
            'input': input_data,
            'output': output_data,
            'tool_calls': tool_calls,
            'latency': latency,
            'tokens_used': tokens_used,
            'error': error,
            'status': status,
            'trace_id': trace_id,
            'timestamp': datetime.now().isoformat()
        }
        
        self.structured_logger.info(
            f"Agent调用: {agent_name}",
            {
                'trace_id': trace_id,
                'status': status,
                'latency': latency,
                'tokens': tokens_used
            }
        )
        
        if error:
            self.structured_logger.error(
                f"Agent调用失败: {agent_name}",
                {
                    'trace_id': trace_id,
                    'error': error
                }
            )
        
        return log_entry
    
    def log_tool_call(self, tool_name: str, input_data: Dict[str, Any],
                     output_data: Dict[str, Any], latency: float) -> None:
        """记录Tool调用日志"""
        self.structured_logger.debug(
            f"Tool调用: {tool_name}",
            {
                'latency': latency,
                'success': output_data.get('success', False)
            }
        )


structured_logger = StructuredLogger()
agent_logger = AgentLogger()