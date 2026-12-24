from io import BytesIO

import numpy as np
import pytest
from PIL import Image

import app as application
from medical_knowledge import get_medical_module


@pytest.mark.parametrize(
    ("class_index", "category"),
    ((0, "Glioma"), (1, "Meningioma"), (2, "No Tumor"), (3, "Pituitary")),
)
def test_analyze_route_generates_class_specific_report_and_pdf(
    class_index, category, tmp_path, monkeypatch
):
    database_dir = tmp_path / "database"
    upload_dir = tmp_path / "uploads"
    monkeypatch.setattr(application, "DATABASE_DIR", database_dir)
    monkeypatch.setattr(application, "DATABASE_PATH", database_dir / "history.sqlite3")
    monkeypatch.setattr(application, "UPLOAD_DIR", upload_dir)
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("GOOGLE_API_KEY", "")
    application.initialize_database()

    scores = np.full(4, 0.05, dtype=np.float32)
    scores[class_index] = 0.85
    monkeypatch.setattr(
        application.model,
        "predict",
        lambda *_args, **_kwargs: np.array([scores]),
    )
    monkeypatch.setattr(application, "make_gradcam", lambda *_args: None)

    image_buffer = BytesIO()
    pixels = np.random.default_rng(class_index).integers(
        0, 256, size=(256, 256, 3), dtype=np.uint8
    )
    Image.fromarray(pixels).save(image_buffer, format="PNG")
    image_buffer.seek(0)

    with application.app.test_client() as client:
        response = client.post(
            "/analyze",
            data={"image": (image_buffer, f"{category}.png")},
            content_type="multipart/form-data",
        )

        assert response.status_code == 200
        report = response.get_json()
        assert report["scan_summary"]["predicted_category"] == category
        assert report["report_generation"]["status"] == "fallback"
        assert report["report_sections"] == get_medical_module(category)["sections"]
        assert report["image_quality"]["classification_allowed"] is True
        assert any(
            check["status"] == "not_verified"
            for check in report["image_quality"]["checks"]
        )
        assert "segmentation" not in report

        report_response = client.get(f"/report/{report['id']}")
        assert report_response.status_code == 200
        saved_report = report_response.get_json()
        assert saved_report["scan_summary"]["predicted_category"] == category
        assert "segmentation" not in saved_report
        page_response = client.get(f"/reports/{report['id']}")
        assert page_response.status_code == 200
        assert b'id="fullReport"' in page_response.data

        pdf_response = client.get(f"/report/{report['id']}/pdf")
        assert pdf_response.status_code == 200
        assert pdf_response.mimetype == "application/pdf"
        assert pdf_response.data.startswith(b"%PDF")


def test_low_quality_image_is_rejected_before_model_prediction(tmp_path, monkeypatch):
    database_dir = tmp_path / "database"
    monkeypatch.setattr(application, "DATABASE_DIR", database_dir)
    monkeypatch.setattr(application, "DATABASE_PATH", database_dir / "history.sqlite3")
    monkeypatch.setattr(application, "UPLOAD_DIR", tmp_path / "uploads")
    application.initialize_database()

    def prediction_must_not_run(*_args, **_kwargs):
        raise AssertionError("CNN must not run for a failed quality screen")

    monkeypatch.setattr(application.model, "predict", prediction_must_not_run)
    image_buffer = BytesIO()
    Image.new("RGB", (256, 256), color=(90, 90, 90)).save(image_buffer, format="PNG")
    image_buffer.seek(0)

    with application.app.test_client() as client:
        response = client.post(
            "/analyze",
            data={"image": (image_buffer, "blank.png")},
            content_type="multipart/form-data",
        )

    assert response.status_code == 422
    result = response.get_json()
    assert result["image_quality"]["classification_allowed"] is False
    checks = {
        check["label"]: check["status"]
        for check in result["image_quality"]["checks"]
    }
    assert checks["Contrast"] == "failed"
    assert checks["Sharpness"] == "failed"


def test_too_small_image_is_rejected_before_model_prediction(tmp_path, monkeypatch):
    database_dir = tmp_path / "database"
    monkeypatch.setattr(application, "DATABASE_DIR", database_dir)
    monkeypatch.setattr(application, "DATABASE_PATH", database_dir / "history.sqlite3")
    monkeypatch.setattr(application, "UPLOAD_DIR", tmp_path / "uploads")
    application.initialize_database()
    monkeypatch.setattr(
        application.model,
        "predict",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError("CNN must not run for an undersized image")
        ),
    )
    pixels = np.random.default_rng(42).integers(
        0, 256, size=(256, 64, 3), dtype=np.uint8
    )
    image_buffer = BytesIO()
    Image.fromarray(pixels).save(image_buffer, format="PNG")
    image_buffer.seek(0)

    with application.app.test_client() as client:
        response = client.post(
            "/analyze",
            data={"image": (image_buffer, "small.png")},
            content_type="multipart/form-data",
        )

    assert response.status_code == 422
    checks = {
        check["label"]: check["status"]
        for check in response.get_json()["image_quality"]["checks"]
    }
    assert checks["Dimensions"] == "failed"


def test_reviewer_feedback_requires_key_and_saves_without_retraining(
    tmp_path, monkeypatch
):
    database_dir = tmp_path / "database"
    monkeypatch.setattr(application, "DATABASE_DIR", database_dir)
    monkeypatch.setattr(application, "DATABASE_PATH", database_dir / "history.sqlite3")
    monkeypatch.setattr(application, "UPLOAD_DIR", tmp_path / "uploads")
    monkeypatch.setenv("REVIEWER_ACCESS_KEY", "reviewer-secret")

    def prediction_must_not_run(*_args, **_kwargs):
        raise AssertionError("Reviewer feedback must not run or retrain the CNN")

    monkeypatch.setattr(application.model, "predict", prediction_must_not_run)
    application.initialize_database()
    with application.get_db() as connection:
        connection.execute(
            """
            INSERT INTO analyses
                (id, created_at, filename, image_filename, predicted_class,
                 confidence, report_json)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "saved-analysis",
                "2026-01-01T00:00:00+00:00",
                "scan.png",
                "scan.png",
                "glioma",
                0.8,
                "{}",
            ),
        )

    with application.app.test_client() as client:
        unauthorized = client.post(
            "/feedback",
            json={
                "analysis_id": "saved-analysis",
                "verdict": "correct",
                "reviewer_key": "wrong-key",
            },
        )
        assert unauthorized.status_code == 401

        accepted = client.post(
            "/feedback",
            json={
                "analysis_id": "saved-analysis",
                "verdict": "needs_correction",
                "reviewer_label": "Reviewer",
                "comment": "Please review this category.",
                "reviewer_key": "reviewer-secret",
            },
        )

    assert accepted.status_code == 201
    with application.get_db() as connection:
        saved = connection.execute(
            "SELECT verdict, reviewer_label, comment FROM reviewer_feedback"
        ).fetchone()
    assert tuple(saved) == (
        "needs_correction",
        "Reviewer",
        "Please review this category.",
    )


def test_delete_history_removes_record_feedback_and_uploaded_images(tmp_path, monkeypatch):
    database_dir = tmp_path / "database"
    upload_dir = tmp_path / "uploads"
    monkeypatch.setattr(application, "DATABASE_DIR", database_dir)
    monkeypatch.setattr(application, "DATABASE_PATH", database_dir / "history.sqlite3")
    monkeypatch.setattr(application, "UPLOAD_DIR", upload_dir)
    application.initialize_database()

    upload_dir.mkdir(parents=True, exist_ok=True)
    (upload_dir / "saved.png").write_bytes(b"image")
    (upload_dir / "saved-gradcam.jpg").write_bytes(b"heatmap")

    with application.get_db() as connection:
        connection.execute(
            """
            INSERT INTO analyses
                (id, created_at, filename, image_filename, heatmap_filename,
                 predicted_class, confidence, report_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "saved-analysis",
                "2026-01-01T00:00:00+00:00",
                "scan.png",
                "saved.png",
                "saved-gradcam.jpg",
                "glioma",
                0.8,
                "{}",
            ),
        )
        connection.execute(
            """
            INSERT INTO reviewer_feedback
                (analysis_id, verdict, reviewer_label, comment, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            ("saved-analysis", "correct", "Reviewer", "Looks correct", "2026-01-01"),
        )

    with application.app.test_client() as client:
        response = client.delete("/history/saved-analysis")
        missing = client.delete("/history/saved-analysis")

    assert response.status_code == 200
    assert response.get_json()["deleted"] is True
    assert missing.status_code == 404
    with application.get_db() as connection:
        assert connection.execute(
            "SELECT COUNT(*) FROM analyses WHERE id = 'saved-analysis'"
        ).fetchone()[0] == 0
        assert connection.execute(
            "SELECT COUNT(*) FROM reviewer_feedback WHERE analysis_id = 'saved-analysis'"
        ).fetchone()[0] == 0
    assert not (upload_dir / "saved.png").exists()
    assert not (upload_dir / "saved-gradcam.jpg").exists()


def test_reviewer_feedback_explains_when_disabled(monkeypatch):
    monkeypatch.delenv("REVIEWER_ACCESS_KEY", raising=False)
    with application.app.test_client() as client:
        response = client.post("/feedback", json={})

    assert response.status_code == 503
    assert "Configure REVIEWER_ACCESS_KEY" in response.get_json()["error"]
