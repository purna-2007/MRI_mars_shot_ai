import json
import hmac
import logging
import os
import re
import secrets
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

import numpy as np
import tensorflow as tf
from dotenv import load_dotenv
from flask import Flask, abort, jsonify, render_template, request, send_file
from PIL import Image, UnidentifiedImageError
from werkzeug.utils import secure_filename

from medical_knowledge import LIMITATIONS, get_medical_module, get_sources
from image_quality import assess_image_quality
from report_generation import (
    GEMINI_MODEL_DEFAULT,
    generate_report_sections,
    gemini_http_error_message,
    gemini_provider_error_detail,
)
from report_pdf import build_report_pdf

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "mars_shot_x.weights.h5"
CLASS_PATH = BASE_DIR / "class_names.json"
UPLOAD_DIR = BASE_DIR / "uploads"
DATABASE_DIR = BASE_DIR / "database"
DATABASE_PATH = DATABASE_DIR / "history.sqlite3"
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
MAX_IMAGE_PIXELS = 40_000_000
IMAGE_SIZE = (224, 224)
MODEL_CLASSES = ("glioma", "meningioma", "notumor", "pituitary")

load_dotenv(BASE_DIR / ".env")

logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"))
logger = logging.getLogger("mars_shot_x")

app = Flask(__name__)
app.config.update(
    MAX_CONTENT_LENGTH=13 * 1024 * 1024,
    SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
)


def create_model():
    """Recreate the original CNN so the existing weights load unchanged."""
    model = tf.keras.Sequential(
        [
            tf.keras.layers.Input(shape=(224, 224, 3)),
            tf.keras.layers.Conv2D(32, (3, 3), activation="relu"),
            tf.keras.layers.MaxPooling2D(2, 2),
            tf.keras.layers.Conv2D(64, (3, 3), activation="relu"),
            tf.keras.layers.MaxPooling2D(2, 2),
            tf.keras.layers.Conv2D(128, (3, 3), activation="relu"),
            tf.keras.layers.MaxPooling2D(2, 2),
            tf.keras.layers.Flatten(),
            tf.keras.layers.Dense(128, activation="relu"),
            tf.keras.layers.Dropout(0.5),
            tf.keras.layers.Dense(4, activation="softmax"),
        ]
    )
    if not MODEL_PATH.is_file():
        raise FileNotFoundError(
            "The trained weights are missing. Expected mars_shot_x.weights.h5 "
            "beside app.py."
        )
    model.load_weights(str(MODEL_PATH))
    return model


def load_class_names():
    if not CLASS_PATH.is_file():
        raise FileNotFoundError("class_names.json is missing beside app.py.")
    with CLASS_PATH.open("r", encoding="utf-8") as class_file:
        names = json.load(class_file)
    if not isinstance(names, list) or len(names) != 4:
        raise ValueError("class_names.json must contain exactly four class names.")
    return [str(name) for name in names]


model = create_model()
class_names = load_class_names()
if tuple(name.lower().replace(" ", "") for name in class_names) != MODEL_CLASSES:
    raise ValueError(
        "class_names.json does not match the output order of the existing model."
    )


@contextmanager
def get_db():
    DATABASE_DIR.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database():
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    DATABASE_DIR.mkdir(parents=True, exist_ok=True)
    with get_db() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS analyses (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                filename TEXT NOT NULL,
                image_filename TEXT NOT NULL,
                heatmap_filename TEXT,
                predicted_class TEXT NOT NULL,
                confidence REAL NOT NULL,
                report_json TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS reviewer_feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                analysis_id TEXT NOT NULL,
                verdict TEXT NOT NULL CHECK (
                    verdict IN ('correct', 'needs_correction')
                ),
                reviewer_label TEXT NOT NULL DEFAULT '',
                comment TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (analysis_id) REFERENCES analyses(id)
            )
            """
        )
        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_reviewer_feedback_analysis_id
            ON reviewer_feedback(analysis_id)
            """
        )


initialize_database()


def display_class(name):
    if name.lower().replace(" ", "") == "notumor":
        return "No Tumor"
    return name.replace("_", " ").title()


def preprocess_image(image):
    resized = image.convert("RGB").resize(IMAGE_SIZE)
    array = np.asarray(resized, dtype=np.float32) / 255.0
    return np.expand_dims(array, axis=0)


def make_gradcam(image_tensor, class_index, original_image, record_id):
    convolution_layer = next(
        layer
        for layer in reversed(model.layers)
        if isinstance(layer, tf.keras.layers.Conv2D)
    )
    grad_model = tf.keras.Model(
        inputs=model.inputs,
        outputs=[convolution_layer.output, model.outputs[0]],
    )
    with tf.GradientTape() as tape:
        convolution_output, predictions = grad_model([image_tensor], training=False)
        class_score = predictions[:, class_index]
    gradients = tape.gradient(class_score, convolution_output)
    if gradients is None:
        raise RuntimeError("Grad-CAM gradients were not available for this model.")

    channel_weights = tf.reduce_mean(gradients, axis=(0, 1, 2))
    heatmap = tf.reduce_sum(convolution_output[0] * channel_weights, axis=-1)
    heatmap = tf.maximum(heatmap, 0)
    maximum = tf.reduce_max(heatmap)
    heatmap = tf.where(maximum > 0, heatmap / maximum, tf.zeros_like(heatmap))
    heatmap_array = heatmap.numpy()

    color_map = np.zeros((*heatmap_array.shape, 3), dtype=np.uint8)
    color_map[..., 0] = np.clip(heatmap_array * 255 * 2, 0, 255)
    color_map[..., 1] = np.clip((heatmap_array - 0.35) * 255 * 1.5, 0, 255)
    color_map[..., 2] = np.clip((0.7 - heatmap_array) * 255, 0, 255)
    color_image = Image.fromarray(color_map).resize(
        original_image.size, Image.Resampling.BILINEAR
    )
    overlay = Image.blend(original_image.convert("RGB"), color_image, 0.42)
    heatmap_filename = f"{record_id}-gradcam.jpg"
    overlay.save(UPLOAD_DIR / heatmap_filename, format="JPEG", quality=88)
    return heatmap_filename


def build_report(
    record_id,
    filename,
    image_dimensions,
    predicted_class,
    confidence,
    probabilities,
    timestamp,
    gradcam_available,
    previous_analysis_context=None,
):
    module = get_medical_module(predicted_class)
    category_explanation = module["category_explanation"]
    previous_context = previous_analysis_context or {
        "available": False,
        "note": (
            "No previous analysis was explicitly linked. This report is not "
            "a longitudinal comparison."
        ),
    }

    return {
        "id": record_id,
        "scan_summary": {
            "body_part": "Brain",
            "scan_type": "Brain MRI image",
            "predicted_category": display_class(predicted_class),
            "model_confidence_percent": round(confidence * 100, 2),
            "confidence_note": "Classifier score only; not clinical confidence.",
            "analysis_timestamp": timestamp,
            "image_dimensions": image_dimensions,
            "filename": filename,
            "category_explanation": category_explanation,
            "what_model_assessed": (
                "The CNN analyzed global pixel patterns in one 224 x 224 RGB "
                "image and selected the highest-scoring one of its four trained "
                "categories. It did not interpret the complete MRI study."
            ),
            "previous_analysis_context": previous_context,
        },
        "ai_findings": {
            "summary": category_explanation,
            "model_prediction": (
                f"The model selected {display_class(predicted_class)} from its "
                "four trained categories."
            ),
            "not_assessed": (
                "Not assessed by this model: tissue damage, tumor size, exact "
                "location, grade, stage, segmentation, or other abnormalities."
            ),
        },
        "report_sections": module["sections"],
        "report_generation": {
            "provider": "Curated class-specific knowledge module",
            "status": "fallback",
            "label": "Curated class-specific fallback report",
            "message": "Gemini generation has not run yet.",
            "model": None,
        },
        "sources": get_sources(predicted_class),
        "limitations": LIMITATIONS,
        "class_probabilities": [
            {
                "category": display_class(name),
                "score_percent": round(float(score) * 100, 2),
            }
            for name, score in zip(class_names, probabilities)
        ],
        "gradcam": {
            "available": gradcam_available,
            "image_url": f"/image/{record_id}?kind=gradcam"
            if gradcam_available
            else None,
            "explanation": (
                "This heatmap highlights image regions that influenced the "
                "model score. It is not a tumor boundary, segmentation, or "
                "confirmed abnormality."
            ),
        },
        "image_quality": None,
        "image_url": f"/image/{record_id}",
        "disclaimer": (
            "Experimental educational prototype only. Not a medical diagnosis "
            "and not a substitute for review by a qualified radiologist or "
            "medical professional."
        ),
    }


def generate_medical_report(report):
    sections, status, message = generate_report_sections(report)
    model_name = os.environ.get("GEMINI_MODEL", GEMINI_MODEL_DEFAULT)
    report["report_sections"] = sections
    report["report_generation"] = {
        "provider": "Gemini" if status == "generated" else "Curated knowledge module",
        "status": status,
        "label": (
            f"Gemini-generated educational content ({model_name})"
            if status == "generated"
            else "Curated class-specific fallback report"
        ),
        "message": message,
        "model": model_name if status == "generated" else None,
    }
    return report


def record_by_id(record_id):
    with get_db() as connection:
        return connection.execute(
            "SELECT * FROM analyses WHERE id = ?", (record_id,)
        ).fetchone()


def report_from_row(row):
    report = json.loads(row["report_json"])
    report.pop("segmentation", None)
    if "report_sections" not in report:
        old_summary = report.get("scan_overview", {})
        try:
            scores = [
                next(
                    (
                        float(item["score_percent"]) / 100
                        for item in report.get("class_probabilities", [])
                        if item.get("category", "").lower().replace(" ", "")
                        == name.lower().replace(" ", "")
                    ),
                    0.0,
                )
                for name in class_names
            ]
        except (TypeError, ValueError):
            scores = [0.0] * len(class_names)
        if not any(scores):
            scores[class_names.index(row["predicted_class"])] = row["confidence"]
        report = build_report(
            row["id"],
            row["filename"],
            old_summary.get("image_dimensions", "Not retained"),
            row["predicted_class"],
            row["confidence"],
            scores,
            row["created_at"],
            bool(row["heatmap_filename"]),
        )
        report["report_generation"] = {
            "provider": "Curated knowledge module",
            "status": "fallback",
            "label": "Updated using the curated class-specific fallback report",
            "message": (
                "This older saved record has been upgraded with the current "
                "educational report format."
            ),
            "model": None,
        }
    report["id"] = row["id"]
    report.setdefault("image_quality", None)
    return report


@app.get("/")
def dashboard():
    with get_db() as connection:
        recent = connection.execute(
            "SELECT id, created_at, predicted_class, confidence FROM analyses "
            "ORDER BY created_at DESC LIMIT 5"
        ).fetchall()
        total = connection.execute("SELECT COUNT(*) FROM analyses").fetchone()[0]
    return render_template(
        "index.html",
        active_page="dashboard",
        recent=recent,
        total_analyses=total,
        llm_configured=bool(
            os.environ.get("GEMINI_API_KEY", "").strip()
            or os.environ.get("OPENAI_API_KEY", "").strip()
        ),
    )


@app.get("/analysis")
def analysis_page():
    return render_template("analysis.html", active_page="analysis")


@app.get("/assistant")
def assistant_page():
    return render_template(
        "assistant.html",
        active_page="assistant",
        llm_configured=bool(
            os.environ.get("GEMINI_API_KEY", "").strip()
            or os.environ.get("OPENAI_API_KEY", "").strip()
        ),
    )


@app.get("/history-page")
def history_page():
    return render_template("history.html", active_page="history")


@app.get("/about")
def about_page():
    return render_template("about.html", active_page="about")


@app.get("/reports/<record_id>")
def report_page(record_id):
    if record_by_id(record_id) is None:
        abort(404)
    return render_template(
        "report.html", active_page="", record_id=record_id
    )


@app.post("/analyze")
def analyze():
    uploaded = request.files.get("image")
    if uploaded is None or not uploaded.filename:
        return jsonify(error="Choose a JPG, JPEG, or PNG brain MRI image first."), 400

    original_filename = secure_filename(uploaded.filename)
    extension = Path(original_filename).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        return jsonify(error="Unsupported file type. Use JPG, JPEG, or PNG."), 400

    previous_analysis_context = None
    previous_id = request.form.get("previous_analysis_id", "").strip()
    if previous_id:
        previous_row = record_by_id(previous_id)
        if previous_row is None:
            return jsonify(error="The selected previous report was not found."), 400
        previous_report = report_from_row(previous_row)
        previous_summary = previous_report["scan_summary"]
        previous_analysis_context = {
            "available": True,
            "predicted_category": previous_summary["predicted_category"],
            "model_score_percent": previous_summary["model_confidence_percent"],
            "analysis_timestamp": previous_summary["analysis_timestamp"],
            "note": (
                "The user explicitly linked this earlier model output as the "
                "same-case context. It is not a validated comparison and must "
                "not be used to infer growth, progression, or clinical change."
            ),
        }

    try:
        uploaded.stream.seek(0)
        with Image.open(uploaded.stream) as check_image:
            expected_format = "PNG" if extension == ".png" else "JPEG"
            if check_image.format != expected_format:
                return jsonify(error="The file content is not a supported image."), 400
            width, height = check_image.size
            if width < 1 or height < 1 or width * height > MAX_IMAGE_PIXELS:
                return jsonify(error="The image dimensions are not supported."), 400
            check_image.verify()
        uploaded.stream.seek(0)
        with Image.open(uploaded.stream) as source_image:
            source_image.load()
            image = source_image.convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        return jsonify(error="The uploaded file is not a valid, readable image."), 400

    image_quality = assess_image_quality(image)
    if not image_quality["classification_allowed"]:
        return (
            jsonify(
                error="Image quality checks failed. Correct the image issues before analysis.",
                image_quality=image_quality,
            ),
            422,
        )

    record_id = str(uuid.uuid4())
    image_filename = f"{record_id}{extension}"
    image_path = UPLOAD_DIR / image_filename
    heatmap_filename = None

    try:
        image_tensor = preprocess_image(image)
        predictions = model.predict(image_tensor, verbose=0)[0]
        if len(predictions) != len(class_names) or not np.isfinite(predictions).all():
            raise RuntimeError("The classifier returned invalid prediction scores.")
        predicted_index = int(np.argmax(predictions))
        predicted_class = class_names[predicted_index]
        confidence = float(predictions[predicted_index])
        timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")

        uploaded.stream.seek(0)
        uploaded.save(str(image_path))
        try:
            heatmap_filename = make_gradcam(
                image_tensor, predicted_index, image, record_id
            )
        except Exception:
            logger.exception("Grad-CAM generation failed for analysis %s", record_id)
            (UPLOAD_DIR / f"{record_id}-gradcam.jpg").unlink(missing_ok=True)

        report = build_report(
            record_id,
            original_filename or f"brain-mri{extension}",
            f"{image.width} x {image.height} pixels",
            predicted_class,
            confidence,
            predictions,
            timestamp,
            heatmap_filename is not None,
            previous_analysis_context,
        )
        report = generate_medical_report(report)
        report["image_quality"] = image_quality
        with get_db() as connection:
            connection.execute(
                """
                INSERT INTO analyses
                    (id, created_at, filename, image_filename, heatmap_filename,
                     predicted_class, confidence, report_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record_id,
                    timestamp,
                    report["scan_summary"]["filename"],
                    image_filename,
                    heatmap_filename,
                    predicted_class,
                    confidence,
                    json.dumps(report),
                ),
            )
        return jsonify(report), 200
    except Exception:
        logger.exception("MRI analysis failed")
        for saved_path in (image_path, UPLOAD_DIR / heatmap_filename if heatmap_filename else None):
            if saved_path is not None:
                saved_path.unlink(missing_ok=True)
        return jsonify(error="Analysis failed. Check the server log and try again."), 500


@app.post("/feedback")
def submit_reviewer_feedback():
    configured_key = os.environ.get("REVIEWER_ACCESS_KEY", "").strip()
    if not configured_key:
        return (
            jsonify(
                error=(
                    "Reviewer feedback is disabled. Configure REVIEWER_ACCESS_KEY "
                    "in the local .env file and restart Flask."
                )
            ),
            503,
        )

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="Send reviewer feedback as a JSON object."), 400

    provided_key = payload.get("reviewer_key")
    if (
        not isinstance(provided_key, str)
        or len(provided_key) > 256
        or not hmac.compare_digest(provided_key, configured_key)
    ):
        return jsonify(error="Reviewer access key is invalid."), 401

    analysis_id = payload.get("analysis_id")
    verdict = payload.get("verdict")
    reviewer_label = payload.get("reviewer_label", "")
    comment = payload.get("comment", "")
    if not isinstance(analysis_id, str) or not analysis_id.strip():
        return jsonify(error="A saved analysis ID is required."), 400
    if not isinstance(verdict, str) or verdict not in {
        "correct",
        "needs_correction",
    }:
        return jsonify(error="Choose a valid review decision."), 400
    if not isinstance(reviewer_label, str) or len(reviewer_label.strip()) > 80:
        return jsonify(error="Reviewer label must be 80 characters or fewer."), 400
    if not isinstance(comment, str) or len(comment.strip()) > 2000:
        return jsonify(error="Review comments must be 2,000 characters or fewer."), 400

    if record_by_id(analysis_id.strip()) is None:
        return jsonify(error="The analysis to review was not found."), 404

    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with get_db() as connection:
        cursor = connection.execute(
            """
            INSERT INTO reviewer_feedback
                (analysis_id, verdict, reviewer_label, comment, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                analysis_id.strip(),
                verdict,
                reviewer_label.strip(),
                comment.strip(),
                created_at,
            ),
        )
        feedback_id = cursor.lastrowid
    return jsonify(id=feedback_id, created_at=created_at), 201


@app.post("/chat")
def chat():
    gemini_api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    openai_api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not gemini_api_key and not openai_api_key:
        return (
            jsonify(
                error=(
                    "AI assistant is not configured. Add GEMINI_API_KEY or "
                    "OPENAI_API_KEY to your local .env file and restart Flask."
                ),
                code="assistant_not_configured",
            ),
            503,
        )

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="Send a valid JSON chat request."), 400
    messages = payload.get("messages")
    if not isinstance(messages, list) or not messages:
        return jsonify(error="Enter a question before sending."), 400

    conversation = []
    for item in messages[-20:]:
        if (
            not isinstance(item, dict)
            or item.get("role") not in {"user", "assistant"}
            or not isinstance(item.get("content"), str)
        ):
            return jsonify(error="The conversation contains an invalid message."), 400
        content = item["content"].strip()
        if not content or len(content) > 4000:
            return jsonify(error="Each message must be 1–4,000 characters."), 400
        conversation.append({"role": item["role"], "content": content})

    analysis_context = "No MRI analysis is attached to this conversation."
    record_id = payload.get("analysis_id")
    if record_id:
        row = record_by_id(str(record_id))
        if row is not None:
            report = report_from_row(row)
            summary = report["scan_summary"]
            report_context = json.dumps(
                {
                    "scan_summary": summary,
                    "report_generation": report["report_generation"],
                    "general_medical_education": report["report_sections"],
                    "limitations": report["limitations"],
                    "references": report["sources"],
                },
                ensure_ascii=True,
            )[:14000]
            analysis_context = (
                f"Latest model category: {summary['predicted_category']}; "
                f"model score: {summary['model_confidence_percent']}% "
                "(not calibrated clinical confidence). The model is a four-class "
                "image classifier. Do not infer tumor size, location, grade, "
                "stage, tissue damage, or other findings. The prediction is not "
                "a diagnosis. Current report context (general education, not "
                "scan findings): "
                + report_context
            )

    system_message = (
        "You are a careful, beginner-friendly medical information assistant for "
        "an experimental educational brain-MRI classifier. You are not a doctor "
        "and must not diagnose, prescribe medicines or dosages, promise a cure, "
        "or claim a model prediction is a confirmed finding. Explain general "
        "medical information in plain language, distinguish uncertainty, and "
        "encourage review of the original scan by a qualified radiologist and "
        "discussion with a healthcare professional. For sudden severe headache, "
        "new seizure, fainting, sudden weakness, vision or speech loss, or other "
        "acute neurological symptoms, advise urgent medical care. Never invent "
        "scan findings or infer severity. The classifier cannot assess tumor "
        "dimensions, exact location, grade, stage, tissue damage, or other "
        "abnormalities. Use this latest-analysis context only as a model output: "
        + analysis_context
    )
    if gemini_api_key:
        model_name = os.environ.get("GEMINI_MODEL", GEMINI_MODEL_DEFAULT).strip()
        if not re.fullmatch(r"gemini-[A-Za-z0-9._-]{1,80}", model_name):
            return (
                jsonify(
                    error="GEMINI_MODEL is invalid. Use a valid Gemini model name.",
                    code="invalid_gemini_model",
                ),
                503,
            )
        gemini_request = Request(
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model_name}:generateContent",
            data=json.dumps(
                {
                    "systemInstruction": {
                        "parts": [{"text": system_message}]
                    },
                    "contents": [
                        {
                            "role": "model" if item["role"] == "assistant" else "user",
                            "parts": [{"text": item["content"]}],
                        }
                        for item in conversation
                    ],
                    "generationConfig": {
                        "temperature": 0.3,
                        "maxOutputTokens": 700,
                    },
                }
            ).encode("utf-8"),
            headers={
                "x-goog-api-key": gemini_api_key,
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(gemini_request, timeout=30) as response:
                result = json.loads(response.read().decode("utf-8"))
            parts = result["candidates"][0]["content"]["parts"]
            answer = "".join(
                part["text"]
                for part in parts
                if isinstance(part.get("text"), str)
            ).strip()
            if not answer:
                raise ValueError("Gemini returned an empty answer.")
            return jsonify(reply=answer, provider="Gemini")
        except HTTPError as error:
            logger.warning("Gemini chat request returned HTTP %s.", error.code)
            response_status = 503 if error.code == 429 else 502
            return (
                jsonify(
                    error=gemini_http_error_message(
                        error.code,
                        model_name,
                        gemini_provider_error_detail(error, gemini_api_key),
                    ),
                    code="gemini_upstream_error",
                ),
                response_status,
            )
        except (URLError, TimeoutError, OSError):
            logger.exception("Could not reach Gemini chat service.")
            return (
                jsonify(
                    error="Could not reach Gemini. Check the server connection and try again.",
                    code="gemini_unavailable",
                ),
                502,
            )
        except (KeyError, IndexError, TypeError, json.JSONDecodeError, ValueError):
            logger.exception("Gemini returned an invalid chat response.")
            return (
                jsonify(
                    error="Gemini returned an invalid response. Try again.",
                    code="gemini_invalid_response",
                ),
                502,
            )

    api_key = openai_api_key
    api_base = os.environ.get(
        "OPENAI_BASE_URL", "https://api.openai.com/v1"
    ).rstrip("/")
    parsed_base = urlparse(api_base)
    if (
        not parsed_base.hostname
        or parsed_base.username
        or parsed_base.password
        or (
            parsed_base.scheme != "https"
            and not (
                parsed_base.scheme == "http"
                and parsed_base.hostname in {"localhost", "127.0.0.1", "::1"}
            )
        )
    ):
        return (
            jsonify(
                error=(
                    "OPENAI_BASE_URL must use HTTPS. HTTP is allowed only for "
                    "a local development endpoint."
                )
            ),
            503,
        )
    api_url = api_base + "/chat/completions"
    model_name = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    body = json.dumps(
        {
            "model": model_name,
            "messages": [{"role": "system", "content": system_message}]
            + conversation,
            "temperature": 0.3,
            "max_tokens": 700,
        }
    ).encode("utf-8")
    api_request = Request(
        api_url,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(api_request, timeout=30) as response:
            result = json.loads(response.read().decode("utf-8"))
        answer = result["choices"][0]["message"]["content"].strip()
        if not answer:
            raise ValueError("The configured AI service returned an empty answer.")
        return jsonify(reply=answer)
    except HTTPError as error:
        logger.error("Configured AI service returned HTTP %s", error.code)
        if error.code in {401, 403}:
            return jsonify(error="The configured AI service rejected the API key."), 502
        if error.code == 429:
            return jsonify(error="The configured AI service is rate-limited. Try later."), 503
        return jsonify(error="The configured AI service could not complete the request."), 502
    except (URLError, TimeoutError):
        logger.exception("Could not reach the configured AI service")
        return jsonify(error="Could not reach the configured AI service. Try again."), 502
    except (KeyError, IndexError, TypeError, json.JSONDecodeError, ValueError):
        logger.exception("Invalid response from the configured AI service")
        return jsonify(error="The configured AI service returned an invalid response."), 502


@app.get("/history")
def history():
    try:
        limit = min(max(int(request.args.get("limit", "50")), 1), 100)
    except ValueError:
        return jsonify(error="The history limit must be a number."), 400
    with get_db() as connection:
        rows = connection.execute(
            """
            SELECT id, created_at, filename, predicted_class, confidence
            FROM analyses ORDER BY created_at DESC LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return jsonify(
        records=[
            {
                "id": row["id"],
                "created_at": row["created_at"],
                "filename": row["filename"],
                "predicted_category": display_class(row["predicted_class"]),
                "confidence_percent": round(row["confidence"] * 100, 2),
                "image_url": f"/image/{row['id']}",
                "report_url": f"/report/{row['id']}",
                "page_url": f"/reports/{row['id']}",
            }
            for row in rows
        ]
    )


@app.delete("/history/<record_id>")
def delete_history_record(record_id):
    row = record_by_id(record_id)
    if row is None:
        return jsonify(error="Analysis report not found."), 404

    filenames = {
        row["image_filename"],
        row["heatmap_filename"],
    }
    with get_db() as connection:
        connection.execute(
            "DELETE FROM reviewer_feedback WHERE analysis_id = ?",
            (record_id,),
        )
        connection.execute(
            "DELETE FROM analyses WHERE id = ?",
            (record_id,),
        )

    for filename in filenames:
        if filename:
            file_path = UPLOAD_DIR / filename
            if file_path.parent == UPLOAD_DIR:
                file_path.unlink(missing_ok=True)

    return jsonify(deleted=True, id=record_id), 200


@app.get("/report/<record_id>")
def get_report(record_id):
    row = record_by_id(record_id)
    if row is None:
        return jsonify(error="Analysis report not found."), 404
    return jsonify(report_from_row(row))


@app.get("/report/<record_id>/pdf")
def download_report_pdf(record_id):
    row = record_by_id(record_id)
    if row is None:
        return jsonify(error="Analysis report not found."), 404
    report = report_from_row(row)
    pdf_buffer = build_report_pdf(report)
    return send_file(
        pdf_buffer,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"mars-shot-x-report-{record_id[:8]}.pdf",
        max_age=0,
    )


@app.get("/image/<record_id>")
def get_image(record_id):
    row = record_by_id(record_id)
    if row is None:
        abort(404)
    requested_kind = request.args.get("kind", "original")
    if requested_kind == "original":
        filename = row["image_filename"]
    elif requested_kind == "gradcam":
        filename = row["heatmap_filename"]
        if not filename:
            abort(404)
    else:
        abort(400)
    file_path = UPLOAD_DIR / filename
    if not file_path.is_file():
        abort(404)
    return send_file(
        file_path,
        mimetype="image/jpeg" if file_path.suffix.lower() in {".jpg", ".jpeg"} else "image/png",
        conditional=True,
        max_age=0,
    )


@app.after_request
def prevent_private_data_caching(response):
    if request.path.startswith(
        ("/image/", "/report/", "/reports/", "/history", "/feedback")
    ):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.errorhandler(413)
def request_entity_too_large(error):
    logger.info("Rejected oversized request: %s", error)
    return jsonify(error="Image is too large. The maximum upload size is 12 MB."), 413


if __name__ == "__main__":
    app.run(
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "5000")),
        debug=False,
    )
