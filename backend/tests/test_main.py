from types import SimpleNamespace
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from backend import main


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


def test_agent_reports_provider_failure(monkeypatch):
    create_completion = AsyncMock(side_effect=main.OpenAIError("private detail"))
    monkeypatch.setattr(main.client.chat.completions, "create", create_completion)

    with TestClient(main.app) as client:
        response = client.post("/api/agent", json={"message": "Hej"})

    assert response.status_code == 502
    assert response.json()["detail"] == "The AI service could not process the request."
    assert "private detail" not in response.text
