#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DeepSeek AI服务模块
使用OpenAI SDK兼容方式调用DeepSeek API

DeepSeek API与OpenAI API格式兼容，只需要修改base_url即可
"""

import os
from openai import OpenAI

class DeepSeekService:
    """
    DeepSeek AI服务类
    使用OpenAI SDK调用DeepSeek API，支持RAG知识库增强
    """

    def __init__(self):
        """
        初始化AI服务
        从环境变量读取API密钥
        """
        self.api_key = os.getenv("DEEPSEEK_API_KEY", "")

        if self.api_key:
            self.is_configured = True
            # 使用OpenAI SDK初始化DeepSeek客户端
            # DeepSeek API与OpenAI格式兼容，只需修改base_url
            self.client = OpenAI(
                api_key=self.api_key,
                base_url="https://api.deepseek.com"  # DeepSeek API地址
            )
            print("✅ DeepSeek服务已配置")
        else:
            self.is_configured = False
            print("⚠️ 未配置DeepSeek API密钥，将使用演示模式")

        # 默认系统提示词
        self.default_system_prompt = """你是一个专业的AI招聘顾问，擅长回答关于招聘流程、面试技巧、简历撰写等方面的问题。请使用中文友好、专业地回答用户的问题。如果没有相关信息，请明确说明无法回答。"""

    def get_answer(self, question, context=""):
        """
        获取AI回答
        :param question: 用户提出的问题
        :param context: 可选的上下文信息（来自RAG知识库）
        :return: AI生成的回答内容
        """
        # 如果没有配置API，返回演示回答
        if not self.is_configured:
            return self._generate_demo_response(question)

        try:
            # 构建消息列表
            messages = []

            # 添加系统消息（设置AI角色）
            system_content = self.default_system_prompt

            # 如果有上下文，添加到系统提示中
            if context:
                system_content += f"\n\n参考信息：\n{context}\n\n请基于以上参考信息回答问题。"

            messages.append({"role": "system", "content": system_content})

            # 添加用户问题
            messages.append({"role": "user", "content": question})

            # 调用DeepSeek API获取回答
            # model参数使用DeepSeek的模型名称
            response = self.client.chat.completions.create(
                model="deepseek-chat",  # DeepSeek聊天模型
                messages=messages,
                temperature=0.7  # 控制回答的随机性，0.7为适中
            )

            # 提取回答内容
            answer = response.choices[0].message.content
            return answer

        except Exception as e:
            error_msg = f"调用DeepSeek API失败: {str(e)}"
            print(f"❌ {error_msg}")
            return error_msg

    def _generate_demo_response(self, question):
        """
        生成演示回答（用于未配置API时）
        :param question: 用户问题
        :return: 演示回答
        """
        question_lower = question.lower()

        if '招聘' in question_lower or '职位' in question_lower:
            return "关于招聘相关问题，建议您明确具体职位要求和候选人资质。一个好的招聘流程通常包括：职位分析、简历筛选、面试评估和录用决策等环节。如需获取更详细的信息，请配置DeepSeek API密钥。"

        elif '简历' in question_lower or 'cv' in question_lower:
            return "一份优秀的简历应该清晰展示个人信息、工作经历、专业技能和项目经验。建议突出与目标职位相关的核心竞争力。如需获取更详细的建议，请配置DeepSeek API密钥。"

        elif '面试' in question_lower:
            return "面试前建议充分准备：了解公司背景、熟悉职位要求、准备常见问题的回答。保持自信和真诚是成功的关键。如需获取更详细的面试技巧，请配置DeepSeek API密钥。"

        elif '薪资' in question_lower or '待遇' in question_lower:
            return "薪资待遇通常与职位级别、工作经验、所在城市和行业相关。建议在面试中了解公司的薪酬体系和福利待遇。如需获取更详细的信息，请配置DeepSeek API密钥。"

        else:
            return f"您的问题是：{question}\n\n这是一个演示回答。如需获取真实的AI回答，请配置DeepSeek API密钥。您可以通过设置环境变量 DEEPSEEK_API_KEY 来配置。"

    def configure_api(self, api_key):
        """
        动态配置DeepSeek API密钥
        :param api_key: DeepSeek API密钥
        :return: 配置是否成功
        """
        if api_key and len(api_key) > 0:
            self.api_key = api_key
            self.is_configured = True
            self.client = OpenAI(
                api_key=self.api_key,
                base_url="https://api.deepseek.com"
            )
            return True
        return False
