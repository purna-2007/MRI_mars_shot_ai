import json
from io import BytesIO
from urllib.error import HTTPError
from unittest.mock import patch

import app as application


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None

    def read(self):
        return json.dumps(self.payload).encode("utf-8")


def test_chat_uses_gemini_and_returns_reply(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test")
    response_payload = {
        "candidates": [
            {"content": {"parts": [{"text": "A glioma is a type of brain tumor."}]}}
        ]
    }

    with patch.object(
        application, "urlopen", return_value=FakeResponse(response_payload)
    ) as urlopen:
        response = application.app.test_client().post(
            "/chat",
            json={"messages": [{"role": "user", "content": "What is a glioma?"}]},
        )

    assert response.status_code == 200
    assert response.get_json()["reply"] == "A glioma is a type of brain tumor."
    request = urlopen.call_args.args[0]
    request_body = json.loads(request.data.decode("utf-8"))
    assert "generativelanguage.googleapis.com" in request.full_url
    assert request.get_header("X-goog-api-key") == "test-gemini-key"
    assert request_body["contents"][0]["role"] == "user"


def test_chat_uses_current_gemini_default_model(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    response_payload = {
        "candidates": [{"content": {"parts": [{"text": "Ready."}]}}]
    }

    with patch.object(
        application, "urlopen", return_value=FakeResponse(response_payload)
    ) as urlopen:
        response = application.app.test_client().post(
            "/chat",
            json={"messages": [{"role": "user", "content": "Hello"}]},
        )

    assert response.status_code == 200
    assert "/gemini-3.5-flash-lite:generateContent" in urlopen.call_args.args[0].full_url


def test_chat_returns_gemini_auth_error_for_assistant_bubble(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test")
    auth_error = HTTPError(
        "https://generativelanguage.googleapis.com/test",
        401,
        "Unauthorized",
        {},
        None,
    )

    with patch.object(application, "urlopen", side_effect=auth_error):
        response = application.app.test_client().post(
            "/chat",
            json={"messages": [{"role": "user", "content": "What is a glioma?"}]},
        )

    assert response.status_code == 502
    assert response.get_json()["code"] == "gemini_upstream_error"
    assert "HTTP 401" in response.get_json()["error"]


def test_chat_shows_safe_google_detail_for_model_not_found(monkeypatch):
    api_key = "test-gemini-key"
    monkeypatch.setenv("GEMINI_API_KEY", api_key)
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.8-flash")
    provider_body = {
        "error": {
            "message": (
                "models/gemini-3.8-flash is not available for generateContent "
                f"with key {api_key}"
            )
        }
    }
    not_found = HTTPError(
        "https://generativelanguage.googleapis.com/test",
        404,
        "Not Found",
        {},
        BytesIO(json.dumps(provider_body).encode("utf-8")),
    )

    with patch.object(application, "urlopen", side_effect=not_found):
        response = application.app.test_client().post(
            "/chat",
            json={"messages": [{"role": "user", "content": "Hello"}]},
        )

    error_message = response.get_json()["error"]
    assert response.status_code == 502
    assert "HTTP 404" in error_message
    assert "models/gemini-3.8-flash" in error_message
    assert api_key not in error_message
