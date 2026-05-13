# Consent Flow Tracker

Track paper-based informed consent document flow using OCR + state machine. Nurses can upload photos to track progress, and both patients and nurses can view signing status, reducing the risk of missed signatures and the communication cost of repeated follow-ups.

## Features

- **State Machine Flow Tracking**: PENDING → NURSE_RECEIVED → PATIENT_SIGNED → ARCHIVED
- **OCR Smart Recognition**: Upload consent form photos to automatically extract patient name, date, and signature status
- **Multi-terminal Support**:
  - Web Dashboard: Overview statistics, list filtering, detail timeline
  - CLI Tool: Quick queries, batch operations
  - RESTful API: Easy integration
- **Overdue Alerts**: Records stuck in a status are highlighted in red
- **Operation Logs**: Complete record of every status change

## Tech Stack

- **Backend**: FastAPI + Python
- **OCR**: Tesseract + pytesseract
- **Frontend**: HTML/CSS/JS (no framework dependencies)
- **Data**: JSON file persistence

## Directory Structure

```
consent-tracker/
├── src/                 # Source code
│   ├── api/            # API routes
│   ├── models.py       # Data models
│   ├── repository.py   # Data storage
│   ├── service.py      # Business logic
│   ├── ocr_processor.py # OCR processing
│   └── main.py         # FastAPI entry
├── static/             # Web frontend
│   ├── index.html      # Dashboard
│   ├── detail.html     # Detail page
│   ├── stats.html      # Statistics page
│   ├── css/style.css
│   └── js/
├── data/               # Data directory
├── logs/               # Logs directory
├── cli.py              # CLI tool entry
├── requirements.txt    # Python dependencies
└── README.md
```

## Local Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Tesseract OCR

Ensure Tesseract OCR is installed on your system (Windows users need to configure the path, see `.env.example`).

### 3. Start the Service

```bash
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

Access http://localhost:8000/static/index.html

### 5. Quick Start

```bash
# 1. Create a new record
python cli.py create --patient "Zhang San" --form-type "SURGERY"

# 2. View list
python cli.py list

# 3. Advance status (nurse received)
python cli.py next <record_id>

# 4. OCR image
python cli.py ocr --image data/test_samples/consent_surgery.jpg
```

### 6. Using CLI

```bash
# View help
python cli.py --help

# Create new record
python cli.py create --patient "Zhang San" --form-type "SURGERY"

# View list
python cli.py list

# Advance status
python cli.py next <record_id>

# OCR recognition
python cli.py ocr --image path/to/image.jpg
```

## Operator Whitelist (Optional)

The system supports operator whitelist verification to prevent unauthorized operations. Configure via environment variable:

```bash
# Set in .env file (comma-separated)
OPERATOR_WHITELIST=nurseA,nurseB,doctorC
```

- When the whitelist is empty, no restrictions apply
- Operators not in the whitelist will be logged for audit but still allowed to operate (for audit purposes)
- Both CLI and API support specifying operator via `X-Operator-ID` Header or `--operator` parameter

## API Endpoints

| Method | Path | Description |
|------|------|-------------|
| GET | /api/health | Health check |
| POST | /api/consents | Create record |
| GET | /api/consents | List query |
| GET | /api/consents/{id} | Detail query |
| POST | /api/consents/{id}/receive | Nurse confirms receipt |
| POST | /api/consents/{id}/sign | Patient signs |
| POST | /api/consents/{id}/archive | Archive |
| POST | /api/consents/{id}/upload | Image upload OCR |
| GET | /api/consents/{id}/history | Change history |