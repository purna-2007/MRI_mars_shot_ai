import json
from urllib.error import HTTPError, URLError
from unittest.mock import patch

import pytest

import report_generation
from medical_knowledge import FIELD_LABELS, LIMITATIONS, get_medical_module


CLASSES = ("glioma", "meningioma", "notumor", "pituitary")


def report_for(category):
    module = get_medical_module(category)
    return {
        "scan_summary": {
            "predicted_category": category,
            "model_confidence_percent": 87.5,
            "what_model_assessed": (
                "The four-class CNN assessed image-level pixel patterns only."
            ),
            "previous_analysis_context": {
                "available": False,
                "note": "No previous analysis was linked.",
            },
        },
        "report_sections": module["sections"],
        "limitations": LIMITATIONS,
        "sources": [],
    }


def generated_sections(category):
    return {
        section_key: {
            field_key: (
                f"Generated educational information for {category}, "
                f"{section_key}, and {field_key}; not a finding from this scan."
            )
            for field_key in field_labels
        }
        for section_key, field_labels in FIELD_LABELS.items()
    }


@pytest.mark.parametrize("category", CLASSES)
def test_each_class_has_complete_disease_specific_fallback(category, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)

    module = get_medical_module(category)
    sections, status, message = report_generation.generate_report_sections(
        report_for(category)
    )

    assert status == "fallback"
    assert "curated" in message
    assert sections == module["sections"]
    assert set(sections) == set(FIELD_LABELS)
    assert all(
        isinstance(value, str) and len(value) >= 40
        for fields in sections.values()
        for value in fields.values()
    )
    assert module["category_explanation"]
    assert module["report_prompt"]


def test_no_tumor_content_does_not_claim_a_healthy_brain():
    module = get_medical_module("notumor")

    assert "does not establish a healthy brain" in module["category_explanation"]
    assert any("other abnormalities" in item for item in LIMITATIONS)


def test_gemini_receives_class_and_context_and_returns_validated_sections(monkeypatch):
    category = "pituitary"
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    content = json.dumps(generated_sections(category))
    payload = {"candidates": [{"content": {"parts": [{"text": content}]}}]}
    response = type(
        "Response",
        (),
        {
            "__enter__": lambda self: self,
            "__exit__": lambda self, *args: None,
            "read": lambda self: json.dumps(payload).encode("utf-8"),
        },
    )()

    with patch.object(report_generation, "urlopen", return_value=response) as request:
        sections, status, _message = report_generation.generate_report_sections(
            report_for(category)
        )

    sent_request = request.call_args.args[0]
    sent_body = json.loads(sent_request.data.decode("utf-8"))
    prompt = sent_body["contents"][0]["parts"][0]["text"]
    assert status == "generated"
    assert sections == generated_sections(category)
    assert category in prompt
    assert "previous_analysis_context" in prompt


def test_gemini_failure_uses_curated_report(monkeypatch):
    category = "meningioma"
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)

    with patch.object(
        report_generation, "urlopen", side_effect=URLError("unavailable")
    ):
        sections, status, message = report_generation.generate_report_sections(
            report_for(category)
        )

    assert status == "fallback"
    assert "curated class-specific content" in message.lower()
    assert sections == get_medical_module(category)["sections"]


def test_gemini_auth_failure_explains_rejection_without_exposing_key(monkeypatch):
    category = "glioma"
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    auth_error = HTTPError(
        "https://generativelanguage.googleapis.com/test",
        401,
        "Unauthorized",
        {},
        None,
    )

    with patch.object(report_generation, "urlopen", side_effect=auth_error):
        sections, status, message = report_generation.generate_report_sections(
            report_for(category)
        )

    assert status == "fallback"
    assert "HTTP 401" in message
    assert "Google AI Studio Gemini API key" in message
    assert "test-key" not in message
    assert sections == get_medical_module(category)["sections"]


def test_gemini_model_404_explains_how_to_fix_model_configuration(monkeypatch):
    category = "pituitary"
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-retired-model")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    not_found = HTTPError(
        "https://generativelanguage.googleapis.com/test",
        404,
        "Not Found",
        {},
        None,
    )

    with patch.object(report_generation, "urlopen", side_effect=not_found):
        sections, status, message = report_generation.generate_report_sections(
            report_for(category)
        )

    assert status == "fallback"
    assert "HTTP 404" in message
    assert "GEMINI_MODEL" in message
    assert sections == get_medical_module(category)["sections"]
