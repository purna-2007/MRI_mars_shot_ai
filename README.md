# NEUROVANTA AI
### See Beyond the Scan. Understand the Brain.

**An AI-Powered Brain MRI Review Assistant**

## 1. Project Overview

NeuroVanta AI is an experimental, educational web application designed to support the review of brain MRI images using Artificial Intelligence and Deep Learning.

The application uses an existing four-class Convolutional Neural Network (CNN) model to analyze brain MRI images and identify possible image categories.

It provides a user-friendly dashboard where users can upload MRI images, view AI-generated classification results, explore analysis reports, and access medical educational information.

The main objective is to make the initial MRI image review process more organized, understandable, and accessible through an AI-assisted interface.

**Important:** NeuroVanta AI is an educational prototype, not a medical device. It does not replace radiologists or provide a confirmed medical diagnosis.

## 2. Problem Statement

Brain MRI scans are important for examining brain conditions. Reviewing these images requires medical knowledge, time, and careful attention.

Understanding image classifications and organizing analysis information can also be challenging.

This project explores how Artificial Intelligence can support the initial review of brain MRI images by providing classification results, image-quality information, and structured reports.

## 3. Proposed Solution

NeuroVanta AI provides an AI-assisted MRI review platform.

The system allows users to:

- Upload brain MRI images.
- Process images using a pre-existing CNN model.
- View predicted image categories and model scores.
- Check basic image quality information.
- View optional Grad-CAM visualizations.
- Generate structured analysis reports.
- Download reports in PDF format.
- Access previous analysis history.
- Use an AI-powered medical educational assistant.
- Submit expert review feedback for evaluation.

The system is designed to support understanding and organization of MRI analysis information, not to make independent clinical decisions.

## 4. Key Features

### 4.1 Dashboard
- Provides access to the main application workspace.
- Displays the available application sections.
- Provides navigation to MRI analysis, assistant, history, and project information.

### 4.2 MRI Image Analysis
- Upload brain MRI images in JPG, JPEG, or PNG format.
- Supports image uploads up to 12 MB.
- Processes images using the existing TensorFlow/Keras CNN model.
- Displays the predicted classification and model score.

The model supports four classes:

1. Glioma
2. Meningioma
3. No Tumor
4. Pituitary

### 4.3 Image Quality Assessment

The application performs basic image-quality checks, including:

- Minimum image dimensions.
- Image contrast.
- Image sharpness and blur.

These checks help identify certain image-quality issues. They cannot confirm whether an uploaded image is a valid brain MRI.

### 4.4 AI-Assisted Analysis Report

The application generates structured reports containing:

- Scan summary.
- Predicted classification.
- Model scores.
- Class-specific educational information.
- Important limitations.
- Relevant references.

Optional Gemini integration can enrich report text. If Gemini is unavailable, the application provides curated fallback report content.

### 4.5 Grad-CAM Visualization

The application optionally provides Grad-CAM visualization to show image regions that influenced the CNN prediction.

This visualization represents model influence only. It does not identify exact tumor boundaries or provide medical segmentation.

### 4.6 AI Medical Assistant

The application includes a conversational assistant for medical educational information.

It supports:
- Gemini-based chat.
- Optional OpenAI-compatible chat provider.
- Current report context for relevant conversations.

The assistant is intended for educational support, not medical diagnosis.

### 4.7 Analysis History

- Stores previous analysis records locally.
- Allows users to access saved analysis information.
- Helps review previously generated reports.

### 4.8 PDF Report Generation

- Generates downloadable PDF reports.
- Organizes analysis information into a readable format.
- Allows users to keep a copy of the analysis report.

### 4.9 Expert Review Feedback

Authorized reviewers can submit review decisions and optional notes using a shared access key.

Feedback is stored separately for evaluation purposes and does not automatically retrain the CNN model.

## 5. Technologies Used

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Backend Framework | Flask |
| Frontend | HTML, CSS, JavaScript |
| Deep Learning | TensorFlow, Keras |
| AI Model | Convolutional Neural Network (CNN) |
| Image Processing | Image preprocessing and quality checks |
| Visualization | Grad-CAM |
| Database | SQLite |
| AI Integration | Google Gemini API |
| Optional AI Provider | OpenAI-compatible API |
| Report Generation | PDF generation |
| Testing | Python testing framework |

## 6. Project Architecture

The application follows this general workflow:

1. User opens the NeuroVanta AI dashboard.
2. User navigates to the MRI Analysis section.
3. User uploads a brain MRI image.
4. The application validates the uploaded image.
5. Image-quality checks are performed.
6. The image is preprocessed into the model's required format.
7. The existing CNN model processes the image.
8. The application displays the predicted class and model scores.
9. Optional Grad-CAM visualization is generated.
10. A structured analysis report is created.
11. Analysis information is saved in the local SQLite database.
12. The user can view the report, download the PDF, or access analysis history.

**Workflow:**

Dashboard → MRI Upload → Image Validation → Preprocessing → CNN Classification → Analysis Report → History / PDF

## 7. Model Information

NeuroVanta AI uses an existing four-class TensorFlow/Keras CNN model.

The application retains the original model architecture, weights, and class ordering.

**Model preprocessing:**
- Input image size: 224 × 224 pixels.
- Color format: RGB.
- Pixel values scaled to the range 0–1.

**Classification categories:**
- Glioma
- Meningioma
- No Tumor
- Pituitary

The application uses the existing model rather than retraining or replacing it.

A displayed model score should not be interpreted as a clinically calibrated probability or confirmed diagnosis.

## 8. Project Folder Structure

```text
MRI_mars_shot_ai/
│
├── app.py
│
├── image_quality.py
├── medical_knowledge.py
├── report_generation.py
├── report_pdf.py
│
├── class_names.json
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
│
├── database/
│   └── .gitkeep
│
├── uploads/
│   └── .gitkeep
│
├── static/
│   ├── css/
│   │   └── style.css
│   │
│   └── js/
│       └── script.js
│
├── templates/
│   ├── about.html
│   ├── analysis.html
│   ├── assistant.html
│   ├── base.html
│   ├── history.html
│   ├── index.html
│   └── report.html
│
└── tests/
    ├── test_analysis_report_route.py
    ├── test_gemini_chat.py
    └── test_report_generation.py
```

The existing model assets and original training resources are maintained separately from the application source files.

## 9. Installation and Setup

Follow these steps to run NeuroVanta AI on your local Windows system.

### Step 1: Clone the Repository

Open PowerShell or VS Code Terminal.

```bash
git clone https://github.com/purna-2007/MRI_mars_shot_ai.git
```

### Step 2: Open the Project Folder

```bash
cd MRI_mars_shot_ai
```

### Step 3: Create a Virtual Environment

Python 3.13 was used to validate the development workspace.

```bash
py -3.13 -m venv .venv
```

### Step 4: Activate the Virtual Environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### Step 5: Upgrade pip

```bash
python -m pip install --upgrade pip
```

### Step 6: Install Required Packages

```bash
python -m pip install -r requirements.txt
```

### Step 7: Configure Environment Variables

Create a local `.env` file using the example configuration.

```powershell
Copy-Item .env.example .env
```

Open `.env` and add the required API credentials if you want to enable optional AI integrations.

### Step 8: Run the Application

```bash
python app.py
```

### Step 9: Open the Application

Open your browser and visit:

http://127.0.0.1:5000

The NeuroVanta AI dashboard will be available locally.

## 10. Environment Configuration

The project supports the following environment variables.

| Variable | Purpose |
|---|---|
| GEMINI_API_KEY | Optional Gemini API key |
| GEMINI_MODEL | Gemini model selection |
| OPENAI_API_KEY | Optional alternative chat provider key |
| OPENAI_MODEL | OpenAI-compatible model selection |
| OPENAI_BASE_URL | Chat API endpoint |
| REVIEWER_ACCESS_KEY | Optional reviewer authorization key |
| SECRET_KEY | Flask application secret |
| HOST | Local server host |
| PORT | Application port |
| LOG_LEVEL | Logging configuration |

Keep all actual credentials inside the local `.env` file.

Never upload API keys, passwords, or private credentials to GitHub.

## 11. Application Routes

| Route | Purpose |
|---|---|
| `/` | Main Dashboard |
| `/analysis` | MRI Analysis Interface |
| `/analyze` | MRI Image Analysis |
| `/assistant` | AI Medical Assistant |
| `/chat` | AI Chat API |
| `/history` | Analysis History Data |
| `/history-page` | Analysis History Interface |
| `/report/<id>` | Saved Report Data |
| `/report/<id>/pdf` | Download PDF Report |
| `/reports/<id>` | Report Interface |
| `/image/<id>` | Retrieve Saved Analysis Image |
| `/feedback` | Expert Review Feedback |
| `/about` | Project Information |

## 12. Testing

The project includes test files for checking important application functionality.

The test files cover:

- Analysis report routes.
- Gemini chat functionality.
- Report generation.

To run the tests, install the required testing dependencies if they are not already included, and execute:

```bash
python -m pytest tests/
```

## 13. Data Storage and Security

NeuroVanta AI uses local SQLite storage for analysis records and review feedback.

Uploaded MRI images are stored in the local uploads directory and retrieved through the application using saved analysis IDs.

The project includes `.gitignore` rules to exclude:

- Environment files.
- Virtual environments.
- Python cache files.
- Local database files.
- Uploaded MRI images.

Only example configuration files and required source code should be shared publicly.

This prototype does not provide full user authentication or production-grade access control. It should not be exposed to untrusted networks or used to store identifiable patient information.

## 14. Limitations

- The application is an educational prototype.
- Classification results depend on the existing CNN model.
- Model scores are not equivalent to clinical certainty.
- Image-quality checks cannot confirm that an image is a brain MRI.
- Grad-CAM does not provide tumor segmentation.
- The model does not assess tumor size, exact location, grade, stage, or tissue damage.
- AI-generated information may require professional verification.
- Expert review feedback does not automatically update or retrain the model.

## 15. Future Enhancements

Possible future improvements include:

- Further evaluation using appropriately labeled MRI datasets.
- Improving model performance and validation.
- Enhancing the user interface and reporting experience.
- Adding stronger user authentication and access control.
- Improving analysis history management.
- Expanding the educational medical assistant.
- Further testing with qualified medical professionals.

These are potential future improvements, not claims of currently implemented functionality.

## 16. Medical Disclaimer

NeuroVanta AI is developed strictly for educational and research purposes.

It is not a certified medical device and must not be used as a substitute for professional medical advice, diagnosis, or treatment.

All MRI images and AI-generated results must be reviewed by a qualified radiologist or medical professional.

The final clinical decision must always be made by an authorized medical professional.

## 17. Conclusion

NeuroVanta AI demonstrates how Artificial Intelligence and Deep Learning can be integrated into a web-based brain MRI review application.

By combining CNN-based image classification, image-quality assessment, structured reporting, visualization, and conversational AI assistance, the project aims to explore a more organized approach to MRI image review.

The project represents an educational prototype and a foundation for further research and development.

---

## 18. Project Links

**GitHub Repository:**  
https://github.com/purna-2007/MRI_mars_shot_ai

**Project Name:** NeuroVanta AI – Brain MRI Review Assistant

**Developer:** Purna Dokala

**Project Type:** AI / Machine Learning / Deep Learning Web Application

**Thank you for exploring NeuroVanta AI!**
