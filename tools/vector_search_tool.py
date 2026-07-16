#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
向量检索工具
基于FAISS的知识库检索
"""

import os
import hashlib
import warnings
warnings.filterwarnings('ignore')

from core.tool_registry import BaseTool, tool_registry


class SimpleHashEmbedding:
    """简单的哈希嵌入模型（Fallback方案）"""
    def __init__(self, embedding_dim=384):
        self.embedding_dim = embedding_dim
    
    def embed_query(self, text):
        hash_obj = hashlib.md5(text.encode())
        hash_bytes = hash_obj.digest()
        seed = int.from_bytes(hash_bytes[:4], 'big')
        
        import random
        random.seed(seed)
        return [random.uniform(-1.0, 1.0) for _ in range(self.embedding_dim)]
    
    def embed_documents(self, texts):
        return [self.embed_query(text) for text in texts]


class VectorSearchTool(BaseTool):
    """向量检索工具 - 检索知识库"""
    
    name = "vector_search"
    description = "在知识库中检索与查询相关的文档"
    
    input_schema = {
        'query': {'type': 'string', 'required': True, 'description': '查询文本'},
        'top_k': {'type': 'integer', 'required': False, 'default': 3, 'description': '返回数量'},
        'collection': {'type': 'string', 'required': False, 'default': 'knowledge', 'description': '知识库名称'}
    }
    
    output_schema = {
        'documents': {'type': 'array', 'description': '匹配的文档列表'},
        'scores': {'type': 'array', 'description': '相似度分数列表'}
    }
    
    def __init__(self):
        self.vector_db = None
        self.embeddings = None
        self.model_loaded = False
        self._load_knowledge()
    
    def initialize(self):
        """初始化向量数据库（兼容app.py调用）"""
        if not self.model_loaded:
            self._load_knowledge()
    
    def _load_knowledge(self):
        """加载知识库"""
        knowledge_path = "knowledge/recruit_knowledge.txt"
        
        if not os.path.exists(knowledge_path):
            return
        
        try:
            from langchain_community.document_loaders import TextLoader
            from langchain_text_splitters import CharacterTextSplitter
            from langchain_community.vectorstores import FAISS
            
            loader = TextLoader(knowledge_path, encoding='utf-8')
            documents = loader.load()
            
            text_splitter = CharacterTextSplitter(
                chunk_size=500,
                chunk_overlap=50,
                separator="\n"
            )
            split_docs = text_splitter.split_documents(documents)
            
            embeddings = self._load_embeddings()
            if embeddings is None:
                return
            
            self.embeddings = embeddings
            self.vector_db = FAISS.from_documents(split_docs, embeddings)
            self.model_loaded = True
        
        except ImportError:
            pass
        except Exception:
            pass
    
    def _load_embeddings(self):
        """加载嵌入模型"""
        try:
            from langchain_community.embeddings import HuggingFaceEmbeddings
            
            try:
                embeddings = HuggingFaceEmbeddings(
                    model_name="all-MiniLM-L6-v2",
                    model_kwargs={"device": "cpu"},
                    cache_folder="./models"
                )
                
                test_text = "test"
                test_embedding = embeddings.embed_query(test_text)
                if test_embedding and len(test_embedding) > 0:
                    return embeddings
                    
            except Exception:
                pass
        
        except ImportError:
            pass
        
        return SimpleHashEmbedding()
    
    def execute(self, **kwargs):
        """执行向量检索"""
        query = kwargs.get('query', '')
        top_k = kwargs.get('top_k', 3)
        
        if not query:
            return {'success': False, 'error': '缺少query参数'}
        
        if not self.vector_db:
            return {'success': True, 'documents': [], 'scores': []}
        
        try:
            docs_and_scores = self.vector_db.similarity_search_with_score(query, k=top_k)
            
            documents = [doc.page_content for doc, score in docs_and_scores]
            scores = [round(score, 4) for doc, score in docs_and_scores]
            
            return {
                'success': True,
                'documents': documents,
                'scores': scores
            }
        
        except Exception as e:
            return {'success': False, 'error': str(e)}


tool_registry.register(VectorSearchTool)