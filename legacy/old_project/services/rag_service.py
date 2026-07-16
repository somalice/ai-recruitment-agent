#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RAG知识库服务模块
提供知识库检索功能，支持基于LangChain的文档检索
"""

import os
import hashlib
import warnings

warnings.filterwarnings('ignore')

class SimpleHashEmbedding:
    """简单的哈希嵌入模型（Fallback方案）"""
    def __init__(self, embedding_dim=384):
        self.embedding_dim = embedding_dim
        print("✅ 已加载 SimpleHashEmbedding Fallback 模式")
    
    def embed_query(self, text):
        """嵌入查询文本"""
        hash_obj = hashlib.md5(text.encode())
        hash_bytes = hash_obj.digest()
        seed = int.from_bytes(hash_bytes[:4], 'big')
        
        import random
        random.seed(seed)
        return [random.uniform(-1.0, 1.0) for _ in range(self.embedding_dim)]
    
    def embed_documents(self, texts):
        """嵌入文档列表"""
        return [self.embed_query(text) for text in texts]


class RAGService:
    def __init__(self, knowledge_path="knowledge/recruit_knowledge.txt"):
        self.knowledge_path = knowledge_path
        self.vector_db = None
        self.embeddings = None
        self.model_loaded = False
        self._load_knowledge()
    
    def _load_knowledge(self):
        """加载知识库"""
        try:
            # 检查文件是否存在
            if not os.path.exists(self.knowledge_path):
                print(f"⚠️ 知识库文件不存在: {self.knowledge_path}")
                print("ℹ️ 将使用无知识库模式运行")
                return
            
            # 尝试加载模型和文档
            try:
                from langchain_community.document_loaders import TextLoader
                from langchain_text_splitters import CharacterTextSplitter
                from langchain_community.vectorstores import FAISS
                
                loader = TextLoader(self.knowledge_path, encoding='utf-8')
                documents = loader.load()
                
                text_splitter = CharacterTextSplitter(
                    chunk_size=500,
                    chunk_overlap=50,
                    separator="\n"
                )
                split_docs = text_splitter.split_documents(documents)
                
                embeddings = self._load_embeddings()
                if embeddings is None:
                    print("⚠️ 嵌入模型加载失败，无法构建向量数据库")
                    return
                
                self.embeddings = embeddings
                self.vector_db = FAISS.from_documents(split_docs, embeddings)
                self.model_loaded = True
                print("✅ RAG知识库加载成功！")
                
            except ImportError as e:
                print(f"⚠️ LangChain 相关模块导入失败: {e}")
                print("ℹ️ 将使用无知识库模式运行")
            except Exception as e:
                print(f"⚠️ 加载知识库失败: {e}")
                print("ℹ️ 将使用无知识库模式运行")
                
        except Exception as e:
            print(f"⚠️ RAG 服务初始化失败: {e}")
            self.vector_db = None
    
    def _load_embeddings(self):
        """加载嵌入模型（带完整Fallback）"""
        try:
            from langchain_community.embeddings import HuggingFaceEmbeddings
            
            print("📥 尝试加载 HuggingFace 嵌入模型...")
            
            try:
                # 首先尝试加载 HuggingFace 模型
                embeddings = HuggingFaceEmbeddings(
                    model_name="all-MiniLM-L6-v2",
                    model_kwargs={"device": "cpu"},
                    cache_folder="./models"
                )
                
                # 测试是否正常工作
                test_text = "test"
                test_embedding = embeddings.embed_query(test_text)
                if test_embedding and len(test_embedding) > 0:
                    print("✅ HuggingFace 嵌入模型加载成功")
                    return embeddings
                    
            except Exception as e:
                print(f"⚠️ HuggingFace 模型加载失败: {e}")
                print("ℹ️ 切换到 SimpleHashEmbedding Fallback")
        
        except ImportError:
            print("⚠️ 未安装 langchain-community，使用 SimpleHashEmbedding Fallback")
        
        # Fallback 到简单哈希嵌入
        return SimpleHashEmbedding()
    
    def search_knowledge(self, query, k=3):
        if not self.vector_db:
            return []
        
        try:
            docs = self.vector_db.similarity_search(query, k=k)
            results = [doc.page_content for doc in docs]
            return results
        
        except Exception as e:
            print(f"❌ 检索知识库失败: {e}")
            return []
    
    def get_context(self, query):
        relevant_docs = self.search_knowledge(query)
        
        if not relevant_docs:
            return ""
        
        context = "\n\n".join(relevant_docs)
        return context
