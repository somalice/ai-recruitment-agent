#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tool注册中心
管理所有Tool的注册、查询和调用
"""

import inspect
from typing import Dict, Type, Any, Optional
from abc import ABC, abstractmethod


class BaseTool(ABC):
    """Tool基类"""
    
    name: str = ""
    description: str = ""
    input_schema: Dict[str, Any] = {}
    output_schema: Dict[str, Any] = {}
    
    @abstractmethod
    def execute(self, **kwargs) -> Dict[str, Any]:
        """执行工具，返回结构化结果"""
        pass
    
    def validate_input(self, **kwargs) -> bool:
        """验证输入参数"""
        required = [k for k, v in self.input_schema.items() if v.get('required', False)]
        for field in required:
            if field not in kwargs:
                return False
        return True


class ToolRegistry:
    """Tool注册中心单例"""
    
    _instance = None
    _tools: Dict[str, Type[BaseTool]] = {}
    _tool_instances: Dict[str, BaseTool] = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def register(self, tool_class: Type[BaseTool]) -> None:
        """注册Tool类"""
        if not issubclass(tool_class, BaseTool):
            raise ValueError(f"工具类必须继承BaseTool: {tool_class.__name__}")
        
        tool_name = tool_class.name
        if not tool_name:
            raise ValueError(f"工具类必须定义name属性: {tool_class.__name__}")
        
        if tool_name in self._tools:
            raise ValueError(f"工具已注册: {tool_name}")
        
        self._tools[tool_name] = tool_class
        print(f"✅ 工具注册成功: {tool_name}")
    
    def get_tool(self, tool_name: str) -> Optional[BaseTool]:
        """获取Tool实例"""
        if tool_name not in self._tools:
            return None
        
        if tool_name not in self._tool_instances:
            self._tool_instances[tool_name] = self._tools[tool_name]()
        
        return self._tool_instances[tool_name]
    
    def call_tool(self, tool_name: str, **kwargs) -> Dict[str, Any]:
        """调用Tool并返回结果"""
        tool = self.get_tool(tool_name)
        if not tool:
            return {
                'success': False,
                'error': f"工具不存在: {tool_name}"
            }
        
        if not tool.validate_input(**kwargs):
            return {
                'success': False,
                'error': f"输入参数验证失败: {tool_name}, required: {[k for k, v in tool.input_schema.items() if v.get('required', False)]}, got: {list(kwargs.keys())}"
            }
        
        try:
            result = tool.execute(**kwargs)
            if isinstance(result, dict) and 'success' not in result:
                result['success'] = True
            return result
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def list_tools(self) -> Dict[str, Dict[str, Any]]:
        """列出所有已注册的工具"""
        tools_info = {}
        for name, tool_class in self._tools.items():
            tools_info[name] = {
                'name': tool_class.name,
                'description': tool_class.description,
                'input_schema': tool_class.input_schema,
                'output_schema': tool_class.output_schema
            }
        return tools_info
    
    def clear(self) -> None:
        """清空所有工具实例（用于测试）"""
        self._tool_instances.clear()


tool_registry = ToolRegistry()