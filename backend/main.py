import logging
import os
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from openai import AsyncOpenAI, OpenAIError
from pydantic import BaseModel, Field, field_validator
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

logger = logging.getLogger(__name__)

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1")
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]

app = FastAPI(title="AI Agent Backend")
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

client = AsyncOpenAI(
    base_url=OLLAMA_BASE_URL,
    api_key="ollama",
    timeout=30.0,
)


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=10_000)

    @field_validator("content")
    @classmethod
    def content_must_not_be_blank(cls, value: str) -> str:
        content = value.strip()
        if not content:
            raise ValueError("Message must not be blank")
        return content


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=10_000)
    history: list[ChatMessage] = Field(default_factory=list, max_length=20)

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, value: str) -> str:
        message = value.strip()
        if not message:
            raise ValueError("Message must not be blank")
        return message


@app.post("/api/agent")
@limiter.limit("10/minute")
async def ask_agent(request: Request, chat_request: ChatRequest) -> dict[str, str]:
    messages = [
        {"role": "system", "content": "Du är en hjälpsam AI-agent som svarar precis som ChatGPT."},
        *[
            {"role": message.role, "content": message.content}
            for message in chat_request.history
        ],
        {"role": "user", "content": chat_request.message},
    ]
    try:
        response = await client.chat.completions.create(
            model=OLLAMA_MODEL,
            messages=messages,
        )
    except OpenAIError:
        logger.exception("Chat completion request failed")
        raise HTTPException(
            status_code=502,
            detail="The AI service could not process the request.",
        ) from None

    if not response.choices or response.choices[0].message.content is None:
        raise HTTPException(
            status_code=502,
            detail="The AI service returned an empty response.",
        )
    answer = response.choices[0].message.content
    return {"response": answer}
