from openai import OpenAI

from app_logging import get_logger

logger = get_logger(__name__)


class DashScopeLLMClient:
    def __init__(self, api_key: str, base_url: str, model_name: str) -> None:
        self._client = OpenAI(api_key=api_key, base_url=base_url)
        self._model = model_name

    def chat(self, system_prompt: str, user_prompt: str) -> str:
        logger.info("LLM chat 调用 model=%s", self._model)
        logger.info("LLM 输入 [system]:\n%s", system_prompt)
        logger.info("LLM 输入 [user]:\n%s", user_prompt)
        try:
            response = self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
        except Exception:
            logger.exception("LLM chat 请求失败 model=%s", self._model)
            raise
        text = response.choices[0].message.content or ""
        logger.info("LLM 输出 [assistant]:\n%s", text)
        return text

    def chat_stream(self, system_prompt: str, user_prompt: str):
        logger.info("LLM chat_stream 调用 model=%s", self._model)
        logger.info("LLM 输入 [system]:\n%s", system_prompt)
        logger.info("LLM 输入 [user]:\n%s", user_prompt)
        try:
            stream = self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                stream=True,
            )
        except Exception:
            logger.exception("LLM chat_stream 建立连接失败 model=%s", self._model)
            raise
        parts: list[str] = []
        try:
            for chunk in stream:
                delta = chunk.choices[0].delta.content
                if delta:
                    parts.append(delta)
                    yield delta
        except Exception:
            logger.exception(
                "LLM chat_stream 读取中断 model=%s 已收集长度=%s",
                self._model,
                len("".join(parts)),
            )
            raise
        full = "".join(parts)
        logger.info("LLM 输出 [assistant]（流式拼接）:\n%s", full)
