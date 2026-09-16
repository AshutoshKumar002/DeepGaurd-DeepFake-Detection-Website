**frontend prototype for a deepfake-detection platform**

## Live deployment

This repository includes a Render Blueprint in [`render.yaml`](./render.yaml). It deploys:

- a FastAPI inference API;
- a Vite/React static site that calls that API; and
- a rewrite rule so direct links such as `/detection` continue to work.

### Deploy to Render

1. In Render, select **New +** → **Blueprint** and connect this GitHub repository.
2. Render detects `render.yaml`. Review the two services, then select **Apply**.
3. Wait for both deployments to finish. Open the `deepguard-web-ashutoshkumar002` URL and test an image upload.

If Render adds a suffix to either service name because that name is unavailable, update the two URLs in `render.yaml` before applying the Blueprint:

- `ALLOWED_ORIGINS` must equal the final frontend URL.
- `VITE_API_BASE_URL` must equal the final API URL followed by `/api`.

The free web-service plan can spin down after inactivity, so the first request may take a short time to respond.

# DeepGuard — Deepfake Detection Platform

DeepGuard is a web-based deepfake-detection project designed to help users assess whether an uploaded image or video may have been manipulated using AI-generated content.

> ⚠️ This project is for educational and research purposes. It should not be used as the only source for high-stakes decisions.

## Problem Statement

Deepfakes can be used to spread misinformation, impersonate people, and reduce trust in digital media. DeepGuard aims to provide a simple interface where users can submit media and receive a prediction indicating whether the content is likely to be real or manipulated.

## Features

- Upload image/video files for analysis
- Deepfake prediction result: Real or Fake
- Confidence score for each prediction
- Simple and responsive web interface
- Clear user feedback during analysis
- [Add any real features, such as authentication, history, API integration, etc.]

## Demo

![DeepGuard homepage](./screenshots/homepage.png)

![Detection result](./screenshots/result.png)

> Add your screenshots to a `screenshots/` folder in this repository.

## Tech Stack

### Frontend
- TypeScript
- [React / Next.js / HTML-CSS-JavaScript]
- [Tailwind CSS / Bootstrap / other styling library]

### Backend
- [Python / Node.js / FastAPI / Flask / Express]
- [Add your actual backend technology]

### Machine Learning
- Model: `[e.g., CNN, EfficientNet, XceptionNet, custom model, or external API]`
- Framework: `[e.g., TensorFlow, PyTorch, scikit-learn]`
- Task: Binary classification — Real vs. Fake

## Dataset

The model was trained/evaluated using:

- Dataset: `[dataset name]`
- Source: `[Kaggle / FaceForensics++ / Celeb-DF / DFDC / custom dataset]`
- Total samples: `[number]`
- Classes: Real and Fake
- Preprocessing: `[e.g., face extraction, image resizing, normalization, frame sampling]`

Dataset link: `[paste source URL here]`

## Model and Approach

1. Media is uploaded through the DeepGuard interface.
2. The input is preprocessed by `[describe actual preprocessing]`.
3. The trained `[model name]` analyzes the content.
4. The system returns a prediction and confidence score.

## Evaluation Metrics

| Metric | Score |
| --- | ---: |
| Accuracy | `[XX.XX%]` |
| Precision | `[XX.XX%]` |
| Recall | `[XX.XX%]` |
| F1 Score | `[XX.XX%]` |

> Do not add made-up scores. If the model has not been evaluated yet, replace the table with: “Formal model evaluation is planned for a future version.”

## Project Structure

```text
DeepGuard/
├── frontend/          # User interface
├── backend/           # API and server logic
├── model/             # Model-related files
├── screenshots/       # Application screenshots
├── README.md
└── requirements.txt   # Python dependencies, if applicable
