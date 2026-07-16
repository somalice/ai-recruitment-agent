#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agent调用日志模型
"""

from .base_model import BaseModel, db


class AgentLog(BaseModel):
    """Agent调用日志模型"""
    
    __tablename__ = 'agent_logs'
    
    agent_name = db.Column(db.String(100), nullable=False, comment='Agent名称')
    input_data = db.Column(db.Text, nullable=True, comment='输入参数(JSON)')
    output_data = db.Column(db.Text, nullable=True, comment='输出结果(JSON)')
    tool_calls = db.Column(db.Text, nullable=True, comment='工具调用记录(JSON)')
    latency = db.Column(db.Float, nullable=True, comment='耗时(毫秒)')
    tokens_used = db.Column(db.Integer, default=0, comment='消耗token数')
    error = db.Column(db.Text, nullable=True, comment='错误信息')
    status = db.Column(db.String(50), nullable=False, default='success', comment='状态')
    trace_id = db.Column(db.String(64), nullable=True, comment='追踪ID')
    
    def to_dict(self):
        """转换为字典"""
        return super().to_dict()
    
    @classmethod
    def get_by_agent_name(cls, agent_name):
        """根据Agent名称查询"""
        return cls.query.filter_by(agent_name=agent_name).all()
    
    @classmethod
    def get_by_trace_id(cls, trace_id):
        """根据追踪ID查询"""
        return cls.query.filter_by(trace_id=trace_id).first()
    
    @classmethod
    def get_by_status(cls, status):
        """根据状态查询"""
        return cls.query.filter_by(status=status).all()
    
    @classmethod
    def get_recent_logs(cls, limit=100):
        """获取最近的日志"""
        return cls.query.order_by(cls.created_at.desc()).limit(limit).all()