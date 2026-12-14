from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from backend import main


@pytest.fixture(autouse=True)
def reset_rate_limits():
    main.limiter.reset()


def test_agent_returns_model_response(monkeypatch):
    create_completion = AsyncMock(
        return_value=SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content="Hej!")
                )
            ]
        )
    )
    monkeypatch.setattr(main.client.chat.completions, "create", create_completion)

    with TestClient(main.app) as client:
        response = client.post("/api/agent", json={"message": "  Hej  "})

    assert response.status_code == 200
    assert response.json() == {"response": "Hej!"}
    assert create_completion.await_args.kwargs["messages"][-1]["content"] == "Hej"


def test_agent_rejects_blank_message():
    with TestClient(main.app) as client:
        response = client.post("/api/agent", json={"message": "   "})

    assert response.status_code == 422


def test_agent_rejects_history_over_20_messages():
    history = [
        {"role": "user" if index % 2 == 0 else "assistant", "content": f"Message {index}"}
        for index in range(21)
    ]

    with TestClient(main.app) as client:
        response = client.post(
            "/api/agent",
            json={"message": "Hej", "history": history},
        )

    assert response.status_code == 422


def test_agent_includes_conversation_history(monkeypatch):
    create_completion = AsyncMock(
        return_value=SimpleNamespace(
            choices=[
                SimpleNamespace(message=SimpleNamespace(content="Svar"))
            ]
        )
    )
    monkeypatch.setattr(main.client.chat.completions, "create", create_completion)

    with TestClient(main.app) as client:
        response = client.post(
            "/api/agent",
            json={
                "message": "Ny fråga",
                "history": [
                    {"role": "user", "content": "Tidigare fråga"},
                    {"role": "assistant", "content": "Tidigare svar"},
                ],
            },
        )

    assert response.status_code == 200
    assert create_completion.await_args.kwargs["messages"] == [
        {
            "role": "system",
            "content": "Du är en hjälpsam AI-agent som svarar precis som ChatGPT.",
        },
        {"role": "user", "content": "Tidigare fråga"},
        {"role": "assistant", "content": "Tidigare svar"},
        {"role": "user", "content": "Ny fråga"},
    ]


def test_agent_rate_limits_per_minute(monkeypatch):
    create_completion = AsyncMock(
        return_value=SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="Svar"))]
        )
    )
    monkeypatch.setattr(main.client.chat.completions, "create", create_completion)

    main.limiter.reset()
    with TestClient(main.app) as client:
        for _ in range(10):
            response = client.post(
                "/api/agent",
                json={"message": "Hej"},
                headers={"X-Forwarded-For": "192.0.2.10"},
            )
            assert response.status_code == 200

        response = client.post(
            "/api/agent",
            json={"message": "Hej igen"},
            headers={"X-Forwarded-For": "192.0.2.10"},
        )

    assert response.status_code == 429


def test_agent_reports_provider_failure(monkeypatch):
    create_completion = AsyncMock(side_effect=main.OpenAIError("private detail"))
    monkeypatch.setattr(main.client.chat.completions, "create", create_completion)

    with TestClient(main.app) as client:
        response = client.post("/api/agent", json={"message": "Hej"})

    assert response.status_code == 502
    assert response.json()["detail"] == "The AI service could not process the request."
    assert "private detail" not in response.text
