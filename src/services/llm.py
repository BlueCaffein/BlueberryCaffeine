from typing import AsyncIterator, Optional, Union

from openai import AsyncOpenAI
from loguru import logger

from src.core.config import config
from src.services.base import BaseLLMService, Message, ChatResponse


class OpenAILLMService(BaseLLMService):
    def __init__(self):
        self.client = AsyncOpenAI(
            api_key=config.llm.api_key,
            base_url=config.llm.base_url,
        )
        self.model = config.llm.model
        self.max_tokens = config.llm.max_tokens
        self.temperature = config.llm.temperature
        self.system_prompt = config.llm.system_prompt
        self.context: list[Message] = []
        self.max_context_length = 20

    def _build_messages(self, user_input: str) -> list[dict]:
        messages = [{"role": "system", "content": self.system_prompt}]
        
        for msg in self.context:
            messages.append({"role": msg.role, "content": msg.content})
        
        messages.append({"role": "user", "content": user_input})
        
        return messages

    def _update_context(self, user_input: str, assistant_response: str):
        self.context.append(Message(role="user", content=user_input))
        self.context.append(Message(role="assistant", content=assistant_response))
        
        if len(self.context) > self.max_context_length:
            self.context = self.context[-self.max_context_length:]

    async def chat(
        self,
        messages: list[Message],
        stream: bool = False,
    ) -> Union[ChatResponse, AsyncIterator[str]]:
        formatted_messages = [{"role": msg.role, "content": msg.content} for msg in messages]
        
        if stream:
            return self._stream_chat(formatted_messages)
        
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=formatted_messages,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
        )
        
        content = response.choices[0].message.content or ""
        return ChatResponse(content=content, finish_reason=response.choices[0].finish_reason or "stop")

    async def _stream_chat(self, messages: list[dict]) -> AsyncIterator[str]:
        stream = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            stream=True,
        )
        
        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    async def chat_with_context(
        self,
        user_input: str,
        context: Optional[list[Message]] = None,
        stream: bool = False,
    ) -> Union[ChatResponse, AsyncIterator[str]]:
        if context:
            self.context = context
        
        messages = self._build_messages(user_input)
        
        if stream:
            return self._stream_chat_with_context(user_input, messages)
        else:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
            )
            
            content = response.choices[0].message.content or ""
            self._update_context(user_input, content)
            return ChatResponse(content=content, finish_reason=response.choices[0].finish_reason or "stop")

    async def _stream_chat_with_context(self, user_input: str, messages: list[dict]) -> AsyncIterator[str]:
        full_response = ""
        async for chunk in self._stream_chat(messages):
            full_response += chunk
            yield chunk
        self._update_context(user_input, full_response)

    def clear_context(self):
        self.context = []
        logger.info("对话上下文已清除")


class MockLLMService(BaseLLMService):
    def __init__(self):
        self.context: list[Message] = []
        self.responses = [
            "大家好呀~很高兴见到你们！",
            "这个问题很有趣呢，让我想想...",
            "哈哈，你们太可爱了！",
            "感谢大家的支持！我会继续努力的~",
            "今天心情很好呢，想和大家多聊聊天~",
        ]
        self.response_index = 0

    async def chat(
        self,
        messages: list[Message],
        stream: bool = False,
    ) -> Union[ChatResponse, AsyncIterator[str]]:
        response = self.responses[self.response_index % len(self.responses)]
        self.response_index += 1
        
        if stream:
            return self._mock_stream(response)
        
        return ChatResponse(content=response)

    async def _mock_stream(self, response: str) -> AsyncIterator[str]:
        for char in response:
            yield char

    async def chat_with_context(
        self,
        user_input: str,
        context: Optional[list[Message]] = None,
        stream: bool = False,
    ) -> Union[ChatResponse, AsyncIterator[str]]:
        if context:
            self.context = context
        
        self.context.append(Message(role="user", content=user_input))
        
        response = self.responses[self.response_index % len(self.responses)]
        self.response_index += 1
        
        self.context.append(Message(role="assistant", content=response))
        
        if stream:
            return self._mock_stream(response)
        
        return ChatResponse(content=response)

    def clear_context(self):
        self.context = []


def get_llm_service() -> BaseLLMService:
    provider = config.llm.provider.lower()
    
    if provider == "openai":
        if not config.llm.api_key:
            logger.warning("未配置OpenAI API Key，使用Mock服务")
            return MockLLMService()
        return OpenAILLMService()
    else:
        logger.warning(f"未知的LLM提供商: {provider}，使用Mock服务")
        return MockLLMService()


llm_service = get_llm_service()
