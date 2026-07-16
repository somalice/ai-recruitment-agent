#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OCR工具
解析PDF和DOCX文件中的文本内容
"""

from io import BytesIO
from core.tool_registry import BaseTool, tool_registry


class OCRTool(BaseTool):
    """OCR工具 - 解析文件中的文本"""
    
    name = "ocr"
    description = "解析PDF或DOCX文件中的文本内容"
    
    input_schema = {
        'file_bytes': {'type': 'bytes', 'required': True, 'description': '文件字节内容'},
        'file_type': {'type': 'string', 'required': True, 'description': '文件类型(pdf/docx)'}
    }
    
    output_schema = {
        'text_content': {'type': 'string', 'description': '提取的文本内容'},
        'confidence': {'type': 'float', 'description': '置信度'}
    }
    
    def __init__(self):
        self._pdf_parser = None
        self._docx_parser = None
    
    def _get_pdf_parser(self):
        """延迟加载PDF解析器"""
        if self._pdf_parser is None:
            try:
                import pdfplumber
                self._pdf_parser = pdfplumber
            except ImportError:
                raise ImportError("请安装pdfplumber: pip install pdfplumber")
        return self._pdf_parser
    
    def _get_docx_parser(self):
        """延迟加载DOCX解析器"""
        if self._docx_parser is None:
            try:
                import docx
                self._docx_parser = docx
            except ImportError:
                raise ImportError("请安装python-docx: pip install python-docx")
        return self._docx_parser
    
    def _parse_pdf(self, file_bytes):
        """解析PDF文件"""
        pdf_parser = self._get_pdf_parser()
        text = ""
        with pdf_parser.open(BytesIO(file_bytes)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        return text.strip()
    
    def _parse_docx(self, file_bytes):
        """解析DOCX文件"""
        docx_parser = self._get_docx_parser()
        doc = docx_parser.Document(BytesIO(file_bytes))
        text = ""
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"
        return text.strip()
    
    def execute(self, **kwargs):
        """执行OCR解析"""
        file_bytes = kwargs.get('file_bytes')
        file_type = kwargs.get('file_type', '').lower()
        
        if not file_bytes:
            return {'success': False, 'error': '缺少file_bytes参数'}
        
        if file_type not in ['pdf', 'docx']:
            return {'success': False, 'error': f'不支持的文件类型: {file_type}，仅支持pdf和docx'}
        
        try:
            if file_type == 'pdf':
                text_content = self._parse_pdf(file_bytes)
            else:
                text_content = self._parse_docx(file_bytes)
            
            confidence = min(1.0, len(text_content) / 5000) if text_content else 0.0
            
            return {
                'success': True,
                'text_content': text_content,
                'confidence': confidence
            }
        
        except Exception as e:
            return {'success': False, 'error': str(e)}


tool_registry.register(OCRTool)