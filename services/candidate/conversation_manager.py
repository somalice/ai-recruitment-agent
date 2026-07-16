#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
会话管理器
负责生成session_id、管理上下文、维护聊天记录
"""

import uuid
from typing import Dict, List, Optional
from models.conversation import Conversation


class ConversationManager:
    """会话管理器"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._conversations = {}
        return cls._instance
    
    def generate_session_id(self) -> str:
        """生成新的会话ID"""
        return str(uuid.uuid4())
    
    def get_session_id(self, session_id: Optional[str] = None) -> str:
        """获取会话ID，如果不存在则生成新的"""
        if session_id and self._is_valid_session(session_id):
            return session_id
        return self.generate_session_id()
    
    def _is_valid_session(self, session_id: str) -> bool:
        """检查会话ID是否有效"""
        if not session_id:
            return False
        try:
            uuid.UUID(session_id)
            return True
        except ValueError:
            return False
    
    def get_recent_history(self, session_id: str, limit: int = 5) -> List[Dict]:
        """获取最近的聊天记录"""
        conversations = Conversation.get_recent_by_session(session_id, limit=limit)
        return [conv.to_dict() for conv in conversations]
    
    def save_conversation(self, session_id: str, question: str, answer: str, 
                         has_context: bool = False, trace_id: str = None, 
                         candidate_id: int = None) -> None:
        """保存会话记录"""
        Conversation.create_conversation(
            session_id=session_id,
            question=question,
            answer=answer,
            has_context=has_context,
            trace_id=trace_id,
            candidate_id=candidate_id
        )
    
    def get_session_history(self, session_id: str) -> List[Dict]:
        """获取完整会话历史"""
        return self.get_recent_history(session_id, limit=100)
    
    def build_context(self, session_id: str, limit: int = 5) -> str:
        """构建对话上下文"""
        history = self.get_recent_history(session_id, limit=limit)
        context_parts = []
        for conv in reversed(history):
            context_parts.append(f"用户: {conv['question']}")
            context_parts.append(f"AI: {conv['answer']}")
        return "\n".join(context_parts)


conversation_manager = ConversationManager()