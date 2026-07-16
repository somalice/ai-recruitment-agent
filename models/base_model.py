#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SQLAlchemy基类和数据库连接管理
"""

import os
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class BaseModel(db.Model):
    """所有模型的基类"""
    
    __abstract__ = True
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now, nullable=False)
    
    def to_dict(self):
        """将模型转换为字典"""
        result = {}
        for column in self.__table__.columns:
            value = getattr(self, column.name)
            if isinstance(value, datetime):
                result[column.name] = value.isoformat()
            else:
                result[column.name] = value
        return result
    
    @classmethod
    def get_by_id(cls, id):
        """根据ID获取记录"""
        return cls.query.get(id)
    
    @classmethod
    def get_all(cls):
        """获取所有记录"""
        return cls.query.all()
    
    @classmethod
    def delete_by_id(cls, id):
        """根据ID删除记录"""
        record = cls.get_by_id(id)
        if record:
            db.session.delete(record)
            db.session.commit()
            return True
        return False
    
    def save(self):
        """保存记录"""
        db.session.add(self)
        db.session.commit()
        return self
    
    def update(self, **kwargs):
        """更新记录"""
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
        db.session.commit()
        return self