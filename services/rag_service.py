#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RAG知识库服务模块
提供知识库检索功能，支持基于LangChain的文档检索
"""

from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import CharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

class RAGService:
    def __init__(self, knowledge_path="knowledge/recruit_knowledge.txt"):
        self.knowledge_path = knowledge_path
        self.vector_db = None
        self._load_knowledge()
    
    def _load_knowledge(self):
        try:
            loader = TextLoader(self.knowledge_path, encoding='utf-8')
            documents = loader.load()
            
            text_splitter = CharacterTextSplitter(
                chunk_size=500,
                chunk_overlap=50,
                separator="\n"
            )
            split_docs = text_splitter.split_documents(documents)
            
            embeddings = HuggingFaceEmbeddings(
                model_name="all-MiniLM-L6-v2",
                model_kwargs={"device": "cpu"}
            )
            
            self.vector_db = FAISS.from_documents(split_docs, embeddings)
            print("✅ RAG知识库加载成功！")
            
        except Exception as e:
            print(f"❌ 加载知识库失败: {str(e)}")
            self.vector_db = None
    
    def search_knowledge(self, query, k=3):
        if not self.vector_db:
            return []
        
        try:
            docs = self.vector_db.similarity_search(query, k=k)
            results = [doc.page_content for doc in docs]
            return results
        
        except Exception as e:
            print(f"❌ 检索知识库失败: {str(e)}")
            return []
    
    def get_context(self, query):
        relevant_docs = self.search_knowledge(query)
        
        if not relevant_docs:
            return ""
        
        context = "\n\n".join(relevant_docs)
        return context
