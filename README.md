# Clinical Trial Matcher API (Hybrid NLP + LLM Pipeline)

A production-ready clinical AI microservice that screens unstructured patient notes against clinical trial eligibility criteria. Built with **Privacy-by-Design NLP de-identification**, **deterministic Pydantic structured outputs**, **async batch concurrency**, **observability telemetry**, and **automated `pytest` evaluation suites**.

---

## Architecture & Pipeline Flow

```text
Raw Clinical Note + Trial Criteria
       │
       ▼  [1. Hybrid NLP Privacy Scrubber (spaCy NER + Clinical Allowlist + Regex)]
De-Identified Clinical Note (Names, MRNs, Dates, Phones redacted)
       │
       ▼  [2. Async LLM Reasoning Engine (Gemini 2.5 Flash + Pydantic Schema)]
Structured Eligibility Decision + Telemetry (Latency & Token Usage)
       │
       ▼  [3. FastAPI Microservice (/match & /match/batch)]
Containerized Deployment (Docker -> Google Cloud Run)
```

### Key Engineering Features
* **Hybrid PHI De-Identification (`src/nlp_scrubber.py`):** Uses `spaCy` (`en_core_web_sm`) Named Entity Recognition combined with regex rules to strip Protected Health Information (names, MRNs, dates, phone numbers) locally before text reaches an external LLM. Includes a clinical abbreviation allowlist (e.g., `T2D`, `CKD`, `HbA1c`, `eGFR`) to prevent false-positive redactions.
* **Contract-First LLM Extraction (`src/schemas.py`):** Enforces strict Pydantic JSON schemas with `temperature=0.0` so outputs never hallucinate unstated lab values or break downstream schemas.
* **Async Batch Concurrency (`src/matcher.py`):** Uses `asyncio` and `asyncio.Semaphore` rate-limit protection to screen multiple patient records concurrently without triggering `429` API throttling.
* **Observability & Telemetry:** Logs wall-clock latency (`latency_ms`) and token consumption (`total_tokens`) on every inference call.
* **Automated Model Evaluation & CI (`tests/` & `.github/workflows/ci.yml`):** Parameterized `pytest` suite running against a curated `golden_dataset.json` of inclusion, exclusion, boundary, and missing-data edge cases, plus automated Docker build verification on every commit.

---

## Project Structure

```text
clinical-trial-matcher/
├── .github/
│   └── workflows/
│       └── ci.yml            # GitHub Actions CI: unit tests, evals, and Docker build check
├── src/
│   ├── __init__.py
│   ├── app.py                # FastAPI endpoints (/health, /match, /match/batch)
│   ├── matcher.py            # Sync & async Gemini inference + telemetry logging
│   ├── nlp_scrubber.py       # spaCy NER + clinical allowlist PHI scrubber
│   └── schemas.py            # Pydantic request/response contracts
├── tests/
│   ├── golden_dataset.json   # Benchmark clinical test cases
│   └── test_evals.py         # Parameterized pytest evaluation & regression suite
├── .dockerignore
├── .gitignore
├── Dockerfile                # Slim Python 3.11 container for Google Cloud Run
├── README.md
└── requirements.txt
```

---

## Quickstart & Local Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Set Environment Variables
```bash
export GEMINI_API_KEY="your-gemini-api-key"
```

### 3. Run the FastAPI Server
```bash
uvicorn src.app:app --host 0.0.0.0 --port 8080 --reload
```
Interactive API documentation is available at `http://localhost:8080/docs`.

---

## API Usage Example

### `POST /match/batch`
Screens multiple patients concurrently against trial criteria:

```bash
curl -X POST "http://localhost:8080/match/batch" \
  -H "Content-Type: application/json" \
  -d '{
    "trial_criteria": "Inclusion: Age >= 18, Type 2 Diabetes, HbA1c 7.5%-10.5%. Exclusion: eGFR < 30.",
    "patient_notes": [
      "Patient Alice Smith (MRN: 101). 54yo female, T2D, HbA1c 8.1%, eGFR 80.",
      "Patient Bob Jones (MRN: 102). 68yo male, T2D, HbA1c 9.2%, Stage 4 CKD with eGFR 22."
    ]
  }'
```

---

## Running Evaluations & Tests

```bash
# Run deterministic NLP scrubber regression tests (no API key required)
pytest -v -k "scrubber"

# Run full LLM evaluation benchmark against golden_dataset.json
pytest -v
```

---

## Docker & Google Cloud Run Deployment

Build and test the container locally:
```bash
docker build -t clinical-trial-matcher .
docker run -p 8080:8080 -e GEMINI_API_KEY=\$GEMINI_API_KEY clinical-trial-matcher
```

To deploy continuously on **Google Cloud Run**, connect this repository in the Cloud Run console, select **Dockerfile** as the build source, and configure `GEMINI_API_KEY` under **Variables & Secrets**.

---

## Live Deployment (Google Cloud Run)
* **Base API URL:** `https://clinical-trial-matcher-1061944019006.us-central1.run.app`
* **Interactive API Docs (Swagger UI):** https://clinical-trial-matcher-1061944019006.us-central1.run.app/docs
* **Health Check:** [https://run.app](https://run.app)
* **Batch Screening Endpoint:** `https://run.app`
