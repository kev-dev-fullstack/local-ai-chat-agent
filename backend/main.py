import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from openai import AsyncOpenAI, OpenAIError
from pydantic import BaseModel, Field, field_validator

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

client = AsyncOpenAI(
    base_url=OLLAMA_BASE_URL,
    api_key="ollama",
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=10_000)

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, value: str) -> str:
        message = value.strip()
        if not message:
            raise ValueError("Message must not be blank")
        return message


@app.post("/api/agent")
async def ask_agent(request: ChatRequest) -> dict[str, str]:
    try:
        response = await client.chat.completions.create(
            model=OLLAMA_MODEL,
            messages=[
                {"role": "system", "content": "Du är en hjälpsam AI-agent som svarar precis som ChatGPT."},
                {"role": "user", "content": request.message}
            ],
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
