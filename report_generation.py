"""Gemini-backed medical education report generation with curated fallback."""

import json
import logging
import os
import re
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from medical_knowledge import FIELD_LABELS, get_medical_module


logger = logging.getLogger("mars_shot_x.reports")
GEMINI_MODEL_DEFAULT = "gemini-3.5-flash-lite"
GEMINI_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models"


def gemini_http_error_message(status_code, model_name=None, provider_detail=None):
    if status_code in {401, 403}:
        message = (
            f"Gemini rejected authentication or access (HTTP {status_code}). "
            "Use a valid Google AI Studio Gemini API key and check that its "
            "Generative Language API restrictions allow this request."
        )
    elif status_code == 429:
        message = (
            "Gemini rate limit or quota reached (HTTP 429). Check the "
            "project's Gemini API quota and try again later."
        )
    elif status_code == 400:
        message = (
            "Gemini rejected the request (HTTP 400). Check the configured "
            "Gemini model and API request settings."
        )
    elif status_code == 404:
        model = f" `{model_name}`" if model_name else " configured"
        message = (
            f"Gemini could not find the{model} model (HTTP 404). Set GEMINI_MODEL "
            "to a model available to your Google AI Studio project."
        )
    else:
        message = f"Gemini returned HTTP {status_code}."
    if provider_detail:
        message += f" Google detail: {provider_detail}"
    return message


def gemini_provider_error_detail(error, api_key):
    try:
        payload = json.loads(error.read().decode("utf-8"))
    except (AttributeError, OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None

    error_body = payload.get("error") if isinstance(payload, dict) else None
    detail = error_body.get("message") if isinstance(error_body, dict) else None
    if not isinstance(detail, str) or not detail.strip():
        return None

    detail = detail.strip()
    if api_key:
        detail = detail.replace(api_key, "[redacted]")
    detail = re.sub(
        r"(?i)(api[_ -]?key)\s*[:=]\s*[^,\s]+",
        r"\1=[redacted]",
        detail,
    )
    return detail[:400]


def gemini_is_configured():
    return bool(
        os.environ.get("GEMINI_API_KEY", "").strip()
        or os.environ.get("GOOGLE_API_KEY", "").strip()
    )


def _response_schema():
    properties = {}
    for section_key, field_labels in FIELD_LABELS.items():
        properties[section_key] = {
            "type": "OBJECT",
            "properties": {
                field_key: {"type": "STRING"} for field_key in field_labels
            },
            "required": list(field_labels),
        }
    return {
        "type": "OBJECT",
        "properties": properties,
        "required": list(FIELD_LABELS),
    }


def _validate_sections(value):
    if not isinstance(value, dict):
        raise ValueError("Gemini report must be a JSON object.")

    validated = {}
    for section_key, field_labels in FIELD_LABELS.items():
        section = value.get(section_key)
        if not isinstance(section, dict):
            raise ValueError(f"Gemini report is missing {section_key}.")
        validated_section = {}
        for field_key in field_labels:
            text = section.get(field_key)
            if not isinstance(text, str):
                raise ValueError(f"Gemini report is missing {field_key}.")
            text = text.strip()
            if len(text) < 40 or len(text) > 6000:
                raise ValueError(f"Gemini report field {field_key} is incomplete.")
            validated_section[field_key] = text
        validated[section_key] = validated_section
    return validated


def generate_report_sections(report):
    """Return sections, status and user-facing message; never invent a fallback."""
    api_key = (
        os.environ.get("GEMINI_API_KEY", "").strip()
        or os.environ.get("GOOGLE_API_KEY", "").strip()
    )
    if not api_key:
        return (
            report["report_sections"],
            "fallback",
            "Gemini is not configured; curated class-specific content is shown.",
        )

    model_name = os.environ.get("GEMINI_MODEL", GEMINI_MODEL_DEFAULT).strip()
    if not re.fullmatch(r"gemini-[A-Za-z0-9._-]{1,80}", model_name):
        logger.error("GEMINI_MODEL must be a Gemini model identifier.")
        return (
            report["report_sections"],
            "fallback",
            "Gemini configuration is invalid; curated class-specific content is shown.",
        )

    category = report["scan_summary"]["predicted_category"]
    module = get_medical_module(category)
    prompt_context = {
        "cnn_output": {
            "predicted_category": category,
            "model_score_percent": report["scan_summary"][
                "model_confidence_percent"
            ],
            "score_interpretation": (
                "Uncalibrated classifier score; not clinical confidence or a "
                "probability of disease."
            ),
            "what_model_assessed": report["scan_summary"]["what_model_assessed"],
            "limitations": report["limitations"],
        },
        "previous_analysis_context": report["scan_summary"][
            "previous_analysis_context"
        ],
        "class_specific_curated_knowledge": module["sections"],
        "verified_references": report["sources"],
        "required_sections_and_fields": FIELD_LABELS,
    }
    system_instruction = (
        "You write careful, accessible general medical education for an "
        "experimental brain-MRI image-classification prototype. Produce only "
        "the JSON object matching the supplied response schema. Use the "
        "class-specific curated knowledge as the factual boundary: clarify "
        "and organize it, but do not add unsourced medical claims, references, "
        "statistics, treatments, causes, or risk factors. Do not diagnose, "
        "prescribe a medicine or dose, predict an outcome, or say that a "
        "disease, symptom, complication, anatomical location, tissue damage, "
        "tumor size, grade, stage, or segmentation was found in the uploaded "
        "image. The CNN only returns one of four image categories and a "
        "classifier score. All symptoms, causes, complications, and treatments "
        "must be explicitly general information for a confirmed condition, "
        "not observations from this scan. Explain uncertainty and recommend "
        "review of the original scan by a qualified radiologist. Do not alter "
        "the model output or imply that earlier analysis scores establish "
        "disease progression."
    )
    user_prompt = (
        module["report_prompt"]
        + "\n\nCreate detailed, readable paragraphs for every field in the "
        "schema. Use beginner-friendly explanations for medical terms. "
        "Typically write two or three complete sentences per field. For the "
        "No Tumor class, do not claim the brain is healthy or that other "
        "abnormalities are absent. Return only the structured JSON.\n\n"
        + json.dumps(prompt_context, ensure_ascii=True)
    )
    request_body = json.dumps(
        {
            "systemInstruction": {"parts": [{"text": system_instruction}]},
            "contents": [
                {"role": "user", "parts": [{"text": user_prompt}]}
            ],
            "generationConfig": {
                "temperature": 0.2,
                "maxOutputTokens": 6500,
                "responseMimeType": "application/json",
                "responseSchema": _response_schema(),
            },
        }
    ).encode("utf-8")
    api_request = Request(
        f"{GEMINI_ENDPOINT}/{model_name}:generateContent",
        data=request_body,
        headers={
            "x-goog-api-key": api_key,
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urlopen(api_request, timeout=40) as response:
            result = json.loads(response.read().decode("utf-8"))
        parts = result["candidates"][0]["content"]["parts"]
        generated_text = "".join(
            part["text"] for part in parts if isinstance(part.get("text"), str)
        ).strip()
        if not generated_text:
            raise ValueError("Gemini returned no report text.")
        sections = _validate_sections(json.loads(generated_text))
        return sections, "generated", "Detailed educational content generated by Gemini."
    except HTTPError as error:
        logger.warning("Gemini report request returned HTTP %s.", error.code)
        message = gemini_http_error_message(
            error.code,
            model_name,
            gemini_provider_error_detail(error, api_key),
        )
    except (URLError, TimeoutError, OSError, HTTPException, UnicodeDecodeError):
        logger.warning("Gemini report request could not reach the service.")
        message = (
            "Gemini could not be reached. Check the server's network connection "
            "and try again."
        )
    except (KeyError, IndexError, TypeError, json.JSONDecodeError, ValueError):
        logger.exception("Gemini returned an incomplete or invalid report.")
        message = (
            "Gemini returned an incomplete report; curated class-specific "
            "content is shown."
        )

    return (
        report["report_sections"],
        "fallback",
        message + " Curated class-specific content is shown instead.",
    )
