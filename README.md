# AgroTech & Kisan Voice (ರೈತಣ್ಣ / Raitanna)

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-61DAFB.svg)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-5.4-646CFF.svg)](https://vitejs.dev/)
[![ONNX Runtime](https://img.shields.io/badge/ONNX%20Runtime-Quantized%20CPU-purple.svg)](https://onnxruntime.ai/)
[![Exotel Voicebot](https://img.shields.io/badge/Telephony-Exotel%20Live%20AI-green.svg)](#4-kisan-voice--live-exotel-telephone-helpline)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

An end-to-end, multimodal, multilingual **Agriculture AI Decision-Support Platform & Live Telephone Helpline** built for Indian farmers (with deep taluk-level coverage across all **30 Karnataka districts** plus **14 Indian states** and **Jammu & Kashmir**).

AgroTech unites **Classical Tabular ML (`Random Forest` + `XGBoost`)**, **Agronomic Multi-Criteria Decision Analysis (MCDA)**, **Growing-Degree-Day (GDD) Phenology**, **Offline Quantized Deep Learning Vision (`CLIP ViT-B/32` + `MobileNetV2` ONNX)**, **Cloud Multimodal LLMs (`Google Gemini 2.0/1.5 Flash` & `Exotel Gemma4`)**, **Offline Agronomy RAG (`TF-IDF` + optional Qdrant)**, **`PyMuPDF` Soil Report Parsing**, **CIBRC Pesticide Compliance**, **Branded A4 PDF Advisories**, and a **Real Telephone AI Helpline (`₹0` cost to farmers)** inside one cohesive platform.

---

## Table of Contents
1. [End-to-End System Architecture](#1-end-to-end-system-architecture)
2. [Core Platform Features (6 Web Pages + Live Phone Helpline)](#2-core-platform-features)
3. [Where Intelligence Lives in Code (All ML, DL, LLM & Agent Modules)](#3-where-intelligence-lives-in-code)
4. [Kisan Voice — Live Exotel Telephone Helpline](#4-kisan-voice--live-exotel-telephone-helpline)
5. [Benchmarks, Datasets & Vision Evaluation](#5-benchmarks-datasets--vision-evaluation)
6. [Quick Start & Environment Setup](#6-quick-start--environment-setup)
7. [API Reference](#7-api-reference)
8. [Automated Verification Suites](#8-automated-verification-suites)
9. [Project Structure & Team Credits](#9-project-structure--team-credits)

---

## 1. End-to-End System Architecture

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│  1. DATA & TRAINING PIPELINE (data_pipeline/ & training/)                    │
│  IMD Weather (383,520 rows) · ISRIC SoilGrids (175+ Taluks) · ICAR / UAS KB  │
│  iNatAg · PlantDoc · PlantVillage · IP102 Insects · Soil Type Datasets       │
└───────────────────────────────────────┬──────────────────────────────────────┘
                                        ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│  2. FASTAPI BACKEND & MODEL REGISTRY (backend/app/main.py, model_loader.py)  │
│  Singleton preloads .pkl + ONNX models · SQLAlchemy DB (raithanna.db / PG)   │
│  Dynamic Plugin Loader mounts Raithanna AI (/api/v1/plugin/raithanna)        │
└───────────┬───────────────────────────┬───────────────────────────┬──────────┘
            │                           │                           │
            ▼                           ▼                           ▼
┌───────────────────────┐   ┌───────────────────────┐   ┌──────────────────────┐
│ 5 Core ML Engines     │   │ Vision & Document AI  │   │ Agents & Telephony   │
│ • Taluk Soil Resolver │   │ • Laplacian Blur Gate │   │ • RaithannaEngine    │
│ • RandomForest + MCDA │   │ • CLIP OOD Filter     │   │ • TF-IDF ICAR RAG    │
│ • 35 XGBoost Weather  │   │ • CLIP ViT-B/32 ONNX  │   │ • CIBRC Safety Check │
│ • XGBoost Yield Model │   │ • MobileNetV2 ONNX    │   │ • Exotel Gemma4 +    │
│ • GDD Growth + A4 PDF │   │ • Gemini Flash + fitz │   │   NumPy VAD WebSocket│
└───────────┬───────────┘   └───────────┬───────────┘   └───────────┬──────────┘
            └───────────────────────────┼───────────────────────────┘
                                        ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│  3. FARMER ACCESS CHANNELS                                                   │
│  • 6-Page React + Vite Web App (Olive-Sand-Gold UI, Responsive Mobile/PC)    │
│  • Real Telephone Call (Exotel Voicebot + Smallest AI STT/TTS + Cloudflared) │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Core Platform Features

The React + Vite frontend (`frontend/src/App.jsx`) delivers 6 integrated pages backed by FastAPI REST + WebSocket APIs:

1. **Home (`HomePage.jsx`):** Platform entry overview and quick navigation across all AI modules.
2. **Raithanna AI Assistant (`AIAssistantPage.jsx` & floating `RaithannaChatWidget.jsx`):**
   - **Plant Identification:** Identifies 15 Indian crops (`CLIP ViT-B/32` + morphology tie-breakers) with Kannada, Hindi, English, and botanical names.
   - **Crop Disease Diagnosis:** Dual-backbone (`CLIP` 71-class head + `MobileNetV2` 38-class ONNX) detection paired with **CIBRC-verified** organic/IPM & chemical treatments.
   - **Pest & Beneficial Detection:** Identifies 20 agricultural insect/beneficial species (`IP102`) and avoids harmful sprays on beneficial insects.
   - **Soil Photo & Lab PDF Analysis:** Visual soil classification (`6` soil classes) plus **Soil Health Card (SHC) PDF parsing** via PyMuPDF (`fitz`).
   - **Multilingual Chat & Browser Voice:** Supports **Kannada (`ಕನ್ನಡ`), English, Hindi (`हिन्दी`), and Kanglish** with APMC mandi prices, government schemes (`PM-KISAN`, `PMFBY`, `Raitha Siri`, `Krishi Bhagya`, `KCC`), and ICAR/UAS RAG retrieval.
3. **Crop Advisory (`RecommendPage.jsx`):** Single-call Taluk soil lookup, Two-Stage ML + MCDA crop ranking, district yield estimation, Growing-Degree-Day (GDD) stage calendar, 15-day weather outlook, and **downloadable A4 ReportLab PDF advisories**.
4. **Weather Forecast (`WeatherPage.jsx`):** Today-anchored 15–60 day multi-horizon weather forecasts across **30 Karnataka districts** with 80% uncertainty bands, rain-risk badges, and **downloadable A4 Weather PDFs**.
5. **Kisan Voice Helpline (`VoiceIVRPage.jsx`):** Free-for-farmers telephone AI control center with an **Activate AI Call Answering** switch, live call monitor, Exotel webhook telemetry, and an owner-only **Admin Expenditure Dashboard**.
6. **About (`AboutPage.jsx`):** Transparent breakdown of models, data sources (`IMD`, `ICAR`, `ISRIC SoilGrids`), and safety guarantees.

---

## 3. Where Intelligence Lives in Code

| AI Layer | Exact File Path | Key Class / Function | Intelligence & Engineering Logic |
| :--- | :--- | :--- | :--- |
| **App Entry & Model Singleton** | `backend/app/main.py`, `backend/app/model_loader.py` | `lifespan()`, `ModelRegistry`, `load_plugins()` | Loads all `.pkl` & reference datasets once into memory; initializes SQLite/PostgreSQL (`init_db()`); enforces per-IP rate limiting (`120 req/60s`). |
| **Core 5-Module Orchestrator** | `backend/app/routers/recommend.py` | `_compute_recommendation()` | Resolves Taluk soil -> seasonal climate -> Top-N Crop ML -> Growth GDD -> Yield -> 15d Weather in one pipeline. |
| **Two-Stage Crop ML + MCDA** | `backend/app/services/crop_service.py` | `recommend_crops()`, `_agronomic_multiplier()` | Stage 1 **`RandomForestClassifier`** (22 classes, `N, P, K, temperature, humidity, ph, rainfall`) multiplied by Stage 2 MCDA clamp `[0.01, 1.35]` enforcing season gating (`0.08×` out-of-season penalty), climate windows, soil synergy (`1.18×–1.25×`), profit & ease scores. |
| **Multi-Horizon Weather ML** | `backend/app/services/weather_service.py` | `_select_calendar_anchor_history()`, `_forecast_from_current_date()` | **35 `XGBRegressor` / XGBoost models** across 30 Karnataka districts (`h = 1..7` days for `temp_max_c`, `temp_min_c`, `humidity_pct`, `rainfall_mm`, `rain_day`), anchored dynamically to `date.today()` + 80% intervals + Day 8+ climatology blend. |
| **Yield & Thermal Phenology** | `backend/app/services/growth_service.py`, `backend/models_store/yield_model.pkl` | `predict_growth_plan()`, `_gdd_plan()` | **`XGBoost Pipeline`** (15 spatiotemporal, soil-share & climate features) + Growing-Degree-Day (`T_UPPER = 35.0°C`) heat-unit staging + perennial calendar fallback. |
| **Branded A4 PDF Reports** | `backend/app/services/report_pdf.py` | `build_weather_report_pdf()`, `build_crop_recommendation_pdf()` | ReportLab Olive (`#4a492b`) & Warm Sand (`#bcaa94`) multi-page A4 reports for weather and crop advisories. |
| **Vision Gatekeeper & Fusion** | `plugin/raithanna_bot/vision_handler.py`, `plugin/raithanna_bot/clip_engine.py` | `_assess_image_quality()`, `detect_and_crop_subject()`, `_classify_plant()`, `PureClipTokenizer` | OpenCV contour screenshot crop + Laplacian variance blur gate (`< 12.0`) + CLIP OOD rejection + Quantized `CLIP ViT-B/32` ONNX (`512`-dim) + 4 `LogisticRegression` heads + `MobileNetV2` ONNX (`38` classes) + OpenCV pod/fruit morphology tie-breakers + `image_request_id` / `image_sha256` isolation. |
| **Cloud Multimodal LLM** | `plugin/raithanna_bot/gemini_service.py` | `SYSTEM_PROMPT`, `chat_with_gemini()` | Optional **`gemini-2.0-flash` -> `gemini-1.5-flash`** upgrade (`temperature = 0.2` vision / `0.3` chat) with zero-key local fallback. |
| **Soil Lab PDF Parser** | `backend/app/services/soil_report_parser.py` | `extract_text_from_document()`, `parse_soil_metrics_from_text()` | **`PyMuPDF` (`fitz`)** + regex extractor for `pH, EC, OC, N, P, K, Zn, Fe, S, B` (never fabricates lab values). |
| **Multi-Tool Agent & RAG** | `plugin/raithanna_bot/engine.py`, `backend/app/services/rag_engine.py` | `RaithannaEngine.respond()`, `AgriRagEngine.search()` | Script/Kanglish language detector + multi-intent router + **`TfidfVectorizer(ngram_range=(1, 2))`** cosine RAG over ICAR/UAS docs (`min_score = 0.04` anti-hallucination threshold) + optional Qdrant sync. |
| **CIBRC Safety & Nutrients** | `backend/app/services/pesticide_engine.py`, `backend/app/services/fertilizer_engine.py` | `validate_and_recommend_pesticide()`, `compute_fertilizer_recommendation()` | Enforces `CIBRC_VERIFIED_REGISTRY` dosages, **200 L/acre** water volume, **`phi_days`**, PPE, & aquatic warnings; computes Urea/SSP/MOP & micronutrient schedules. |
| **Telephony, VAD & Admin Guard** | `backend/app/routers/ivr_router.py`, `backend/app/services/telephony_service.py`, `backend/app/services/ivr_agent.py` | `exotel_voice_agent_tool()`, `bill_telephony_call_idempotent()`, `AudioStreamSession` | Exotel webhook integration, standby kill-switch (`phone_ai_active`), idempotent owner expenditure tracking, pure-NumPy `_ulaw_to_pcm16` + `_pcm16_rms` VAD barge-in, & pan-India dialect routing. |

---

## 4. Kisan Voice — Live Exotel Telephone Helpline

Farmers without internet or smartphones can call the real Exotel helpline number (`080-474-95053`) at **₹0 cost**:

- **Exotel Cloud Voice Agent (`Raitanna – ರೈತಣ್ಣ`):**
  - **STT Engine:** `Smallest AI · Pulse` with Denoiser & calibrated VAD (`Confidence 0.7`, `Min volume 0.6`, `Start 0.15s`, `Stop 0.35s`)
  - **Voice LLM:** `Gemma4-Gateway-Exotel` configured for **English, Kannada, Hindi, & Telugu**
  - **TTS Engine:** `Smallest AI · Lightning 3.1 Pro` (`format_for_speech()` expands `g/L`, `ml/L`, `kg/ha` cleanly)
- **Live Cloud-to-Backend Webhook Bridge:**
  - `POST /api/v1/ivr/exotel/tool`: Exotel Voicebot integration (`ask_raithanna`) querying AgroTech crop ML, weather ML, CIBRC pesticides, & ICAR RAG in real time.
  - `POST /api/v1/ivr/exotel/incoming`: App Bazaar / session pickup respecting the **`Activate AI Call Answering`** standby guard (returns `<Hangup/>` with zero credit burn when deactivated).
  - `POST /api/v1/ivr/exotel/status`: Logs call duration and computes owner-funded expenditure idempotently (`billed_once` guard, `farmer_charged_rs: 0.0`).
  - `WS /api/v1/ivr/ws/telephony`: Bidirectional streaming audio handler (`_ulaw_to_pcm16`, `_pcm16_rms` VAD, caller barge-in `clear`).

---

## 5. Benchmarks, Datasets & Vision Evaluation

### Core Agronomic ML Benchmarks

| Module | Model / Method | Training Baseline | Metric | Score |
| :--- | :--- | :--- | :--- | :--- |
| **Module 1: Location & Soil** | Taluk Lookup + Agro-Zone Imputation | 175 Karnataka taluks, ISRIC SoilGrids | Coverage | **100% (30 Districts)** |
| **Module 2: Crop Recommendation** | `RandomForestClassifier` (100 trees) + Stage-2 MCDA | 2,200 multi-soil crop records (22 crops) | CV-F1 / Test Acc | **0.9937 / 99.55%** |
| **Module 3: Weather Prediction** | 35 `XGBRegressor` & Classifier Sub-Models | 383,520 IMD/NASA POWER rows (1991–2025) | Rain-Day ROC-AUC | **0.86 – 0.91** |
| **Module 4: Growth Staging** | GDD Thermal Accumulation (`T_UPPER=35°C`) + FAO-56 | ICAR & FAO phenology standards | Error | **± 3.2 days** |
| **Module 5: Empirical Yield** | `XGBoost Pipeline` (15 features) | 18,957 Karnataka historical yields (1998–2014) | R² / Test MAE | **R² = 0.981 / 0.60 t/ha** |

### Held-Out Vision Evaluation (`CLIP ViT-B/32` Quantized ONNX + Calibrated `LogisticRegression`)
Evaluated on strict held-out `test` splits (`training/train_clip_models.py`):
- **Plant Species (`15` crops, `train=1,250`, `test=338`):** **79.59%** Accuracy | **79.61%** Weighted F1 (`C=20.0`)
- **Foliar Diseases (`71` classes, `train=2,416`, `test=718`):** **76.32%** Accuracy | **75.19%** Weighted F1 (`C=20.0`)
- **Insect Pests & Beneficials (`20` IP102 classes, `train=560`, `test=120`):** **55.83%** Accuracy | **55.06%** Weighted F1 (`C=10.0`)
- **Soil Types (`6` classes, `train=720`, `test=147`):** **90.48%** Accuracy | **91.43%** Weighted F1 (`C=20.0`)

### Vision Dataset Provenance (`data_pipeline/download_real_datasets.py`)
- `Project-AgML/iNatAg-mini` (Apache-2.0): 14 Indian target crops (`okra`, `chilli`, `rice`, `maize`, `cotton`, `sugarcane`, `ragi`, `arecanut`, `coconut`, `wheat`, `brinjal`, `groundnut`, `onion`, `potato`)
- `agyaatcoder/PlantDoc` (CC-BY-4.0) & `BrandonFors/Plant-Diseases-PlantVillage-Dataset`
- `Project-AgML/rice_leaf_disease_classification_india` & `Francesco/cotton-plant-disease`
- `EnmmmmOvO/insect-pest-dataset` (MIT / IP102) & `Soil_Type_Identification`

---

## 6. Quick Start & Environment Setup

### Prerequisites
- **Python 3.10+** (verified on Python 3.14)
- **Node.js 18+** & npm
- Optional: `cloudflared` (for exposing local `127.0.0.1:8000` over HTTPS to Exotel)

### 1. Configure `.env`
Copy `.env.example` to `.env` (already gitignored — **never commit `.env`**) and fill in optional credentials:
```powershell
Copy-Item .env.example .env
```
Key variables in `.env`:
- `GEMINI_API_KEY=` *(optional; enables Gemini 2.0/1.5 Flash multimodal chat & vision)*
- `EXOTEL_ACCOUNT_SID`, `EXOTEL_API_KEY`, `EXOTEL_API_TOKEN`, `EXOTEL_CALLER_ID`, `EXOTEL_SUBDOMAIN=api.in.exotel.com`
- `ADMIN_DASHBOARD_KEY` *(defaults to `agrotech-admin-2026`)*, `ADMIN_MONTHLY_BUDGET_RS=1000.0`

### 2. Launch Backend & Frontend

#### One-Click Launch (Windows)
```powershell
.\start_all.ps1
```

#### Manual Launch
**Backend (`FastAPI` on port `8000`):**
```powershell
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --app-dir . --host 127.0.0.1 --port 8000
```
- Swagger Docs: `http://127.0.0.1:8000/docs`
- Health Check: `http://127.0.0.1:8000/health`

**Frontend (`React + Vite` on port `5173`):**
```powershell
cd frontend
npm install
npm run dev -- --host
```
- Web Application: `http://localhost:5173`

**Optional Public Tunnel for Exotel Webhooks:**
```powershell
cloudflared tunnel --url http://127.0.0.1:8000 --no-autoupdate
```

---

## 7. API Reference

### Core Agronomic & PDF Endpoints
- `POST /api/v1/recommend` — Full pipeline (Taluk Soil -> Crop ML + MCDA -> Yield -> GDD Growth -> 15d Weather)
- `POST /api/v1/recommend/report.pdf?focus_crop=...` — Download Olive & Sand multi-page Crop Advisory PDF
- `GET /api/v1/weather/{district}?days=15` — Today-anchored 1–60 day district weather forecast
- `GET /api/v1/weather/{district}/report.pdf?days=15` — Download branded Weather Forecast PDF
- `POST /api/v1/growth` — Custom GDD crop growth calendar
- `GET /api/v1/location/districts` & `/api/v1/location/taluks?district=...` — 30 districts & taluk directory
- `GET /health` — Model registry readiness & loaded dataset counts

### Raithanna Multimodal & Safety Endpoints
- `POST /api/v1/plugin/raithanna/chat` — Multilingual chat (`kn`, `en`, `hi`, `kanglish`)
- `POST /api/v1/plugin/raithanna/analyze-photo` & `/api/v1/identify-plant`, `/detect-disease`, `/identify-pest`, `/analyse-soil`
- `POST /api/v1/soil-report` — PyMuPDF Soil Health Card PDF & text extractor
- `POST /api/v1/pesticides/recommend` — CIBRC-verified pesticide & dosage validator
- `POST /api/v1/fertilizer/recommend` — Nutrient & micronutrient schedule calculator
- `GET /api/v1/knowledge/search` — Offline ICAR / UAS RAG search
- `GET/POST/DELETE /api/v1/conversations/*` & `POST /api/v1/auth/register|login|me` — DB persistence

### Kisan Voice Telephony & Admin Endpoints
- `GET /api/v1/ivr/phone-ai/status` & `POST /api/v1/ivr/phone-ai/toggle` — Activate / Deactivate Phone AI Auto-Answer
- `POST /api/v1/ivr/exotel/tool` — Exotel Voice Agent live tool webhook (`ask_raithanna`)
- `POST /api/v1/ivr/exotel/incoming` & `POST /api/v1/ivr/exotel/status` — Incoming call handler & idempotent billing callback
- `WS /api/v1/ivr/ws/telephony` — Real-time bidirectional `mu-law` / PCM16 audio WebSocket stream
- `GET /api/v1/ivr/admin/usage` & `POST /api/v1/ivr/admin/budget` — Protected (`X-Admin-Key`) owner expenditure controls

---

## 8. Automated Verification Suites

```powershell
# All 29 End-to-End Platform, Vision, RAG, DB & Exotel Telephony Tests
$env:PYTHONPATH='backend;.'; python tests/test_end_to_end_raithanna.py

# Core Feature Suite (9 Tests)
$env:PYTHONPATH='backend;.'; python tests/test_all_features.py

# Production Frontend Build Verification
npm run build --prefix frontend
```

---

## 9. Project Structure & Team Credits

```text
AgroTech/
├── backend/
│   ├── app/
│   │   ├── main.py, config.py, model_loader.py, schemas.py
│   │   ├── db/            # SQLAlchemy ORM models & SQLite/PostgreSQL migrations
│   │   ├── routers/       # recommend.py, others.py, modular_api.py, ivr_router.py
│   │   └── services/      # crop_service, weather_service, growth_service, rag_engine,
│   │                      # pesticide_engine, fertilizer_engine, soil_report_parser,
│   │                      # report_pdf, ivr_agent, telephony_service, db_service
│   └── models_store/      # Trained .pkl models & quantized ONNX CLIP/MobileNetV2
├── plugin/
│   └── raithanna_bot/     # engine.py, vision_handler.py, clip_engine.py, gemini_service.py,
│                          # voice_handler.py, knowledge_base.py, router.py
├── frontend/              # React 18 + Vite UI (6 Pages + RaithannaChatWidget)
├── data_pipeline/         # Dataset downloaders, RAG corpus & evaluation reports
├── training/              # CLIP linear probe & feature extraction trainers
├── tests/                 # End-to-end automated test suites
├── .env.example           # Safe environment template (.env is gitignored)
└── README.md
```

### Contributors
- **Yashwanth M** — System Architecture, Full-Stack Integration, Exotel Telephony & Streaming Audio
- **Ramya S** — Crop ML + Agronomic MCDA, 35-Model Weather Forecaster, Yield & GDD Modeling
- **Pavalli D S** — Quantized ONNX Computer Vision (`CLIP ViT-B/32`, `MobileNetV2`), Gemini Flash & `PyMuPDF` Soil Parser
- **Prateeksha D G** — `RaithannaEngine` Orchestrator, Offline `TF-IDF` RAG, CIBRC Safety Engine & End-to-End Verification

---

### Known Scope Notes
1. Raw ML `.pkl` and ONNX weight files (`> 20–100 MB`) are excluded via `.gitignore` to keep the Git repository lightweight; run the scripts in `training/` and `data_pipeline/` or restore `backend/models_store/` locally.
2. Live Exotel calls use `cloudflared` (or a hosted backend HTTPS URL) when running on a local workstation; `.env` and `.tools/` remain strictly untracked for credential security.
