# NEUROVANTA AI

*See Beyond the Scan. Understand the Brain.*

An experimental, educational brain MRI image-classification review application. NEUROVANTA AI keeps and loads the repository's existing four-class TensorFlow/Keras CNN and its original weights; it does not retrain or replace the model.

> **Medical safety:** This is not a medical device and does not provide a diagnosis. A model score is not a calibrated measure of clinical certainty. A qualified radiologist must review the original scan. The model does not assess tumor size, exact location, grade, stage, tissue damage, segmentation, or other abnormalities.

## What is included

- Flask web dashboard with responsive HTML, CSS, and JavaScript.
- Existing model weights: `mars_shot_x.weights.h5`.
- Original class order from `class_names.json`: glioma, meningioma, notumor, pituitary.
- Exact original 224 × 224 RGB preprocessing, scaled to `[0, 1]`.
- Local SQLite analysis history and image files outside the public static directory.
- Optional Grad-CAM visualization, labeled as model influence only (not a tumor boundary).
- Conservative image-quality screen for minimum dimensions, extremely low contrast, and strong blur. It cannot verify that an image is a brain MRI; that uncertainty is shown rather than guessed.
- Expert review feedback is stored separately in local SQLite and requires a shared `REVIEWER_ACCESS_KEY`. Feedback is for evaluation only and never retrains the CNN.
- Class-specific medical education remains available to chat; the visible report focuses on the scan summary, model scores, limitations, and references.
- Optional Gemini report enrichment using structured prompts. MRI pixels are not sent to Gemini; if Gemini is unavailable, the curated report is shown and labeled as fallback.
- Gemini-powered chat when `GEMINI_API_KEY` is configured, with optional OpenAI-compatible chat as a fallback provider.

The original model assets remain at the repository root, and the original training dataset is untouched.

## Run locally (Windows PowerShell)

Python 3.13 is the version used to validate this workspace:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000). The server binds to localhost by default.

TensorFlow runs on CPU for native Windows; native Windows GPU support is not provided by recent TensorFlow releases. If dependency installation is unavailable for your Python/Windows combination, use a Python version supported by the TensorFlow release available to you, or run the application in WSL2. The CNN architecture and weights are unchanged.

## Configure report generation and the optional chat assistant

Gemini report generation is optional. Add a Google AI Studio Gemini key to your local `.env` file to request dynamically formatted report text. The application continues to produce a detailed, class-specific curated report when the key is absent or the Gemini request fails.
Restart Flask after changing `.env`. The report status and safe HTTP failure reason appear in the analysis result and detailed report; curated fallback content remains available if Gemini cannot be used.

```dotenv
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL=gemini-3.5-flash-lite
```

The conversational assistant uses Gemini when `GEMINI_API_KEY` is configured, so the same key can power reports and chat. If no Gemini key is set, it can use an OpenAI-compatible chat API instead. Set `OPENAI_API_KEY` to enable that alternative:

```dotenv
OPENAI_API_KEY=your-provider-key
OPENAI_MODEL=gpt-4o-mini
OPENAI_BASE_URL=https://api.openai.com/v1
```

To enable reviewer feedback, set a private shared access key in `.env` and restart Flask:

```dotenv
REVIEWER_ACCESS_KEY=your-private-reviewer-key
```

Authorized reviewers can submit a decision and optional note from a saved report. The key is compared on the server and is not saved with the feedback. Keep this local-only prototype off untrusted networks.

Keep keys only in the ignored local `.env` file; neither key is sent to the browser. Gemini receives the prediction, class-specific medical education, limitations, and optional explicitly linked prior classifier context for reports, but not MRI pixels. Chat sends the conversation and current report context, but not uploaded MRI images. Gemini HTTP errors are returned in the assistant chat bubble; OpenAI-compatible errors are also shown there. Avoid entering personally identifying information. You are responsible for the provider and endpoint you configure.

Without a Gemini key, reports use the clearly labeled curated fallback. Without an OpenAI-compatible key, `/chat` returns an explicit configuration error rather than simulating an AI response.

## Application routes

| Route | Purpose |
| --- | --- |
| `GET /` | Dashboard |
| `GET /analysis` | MRI upload and review interface |
| `POST /analyze` | Validate, classify, and save an MRI analysis |
| `POST /feedback` | Save authorized reviewer feedback for a saved analysis |
| `GET /assistant` | Conversational assistant interface |
| `POST /chat` | Optional configured LLM chat API |
| `GET /history` | Local analysis records as JSON |
| `GET /history-page` | Analysis history interface |
| `GET /report/<id>` | Saved report as JSON |
| `GET /report/<id>/pdf` | Download the saved report as PDF |
| `GET /reports/<id>` | Saved report interface |
| `GET /image/<id>` | Serve an image associated with a saved record |
| `GET /about` | Project and safety information |

Uploaded images are limited to JPG/JPEG/PNG and 12 MB, stored under `uploads/`, and only retrievable through the application using a saved analysis ID. SQLite records are stored under `database/`. These are local-device controls, not user authentication; do not expose this prototype to an untrusted network.
