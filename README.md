# CWS SMART ARCHIVE

> **Centre for Wildlife Studies — Drive-Connected Intelligent Media & Institutional Information Discovery Platform**

---

## 📌 Overview

**CWS SMART ARCHIVE** is a specialized platform developed for the Centre for Wildlife Studies (CWS). It solves the institutional knowledge challenge: thousands of high-value wildlife photographs, camera-trap videos, research metrics, and conservation facts stored across Google Drive without mutating, relocating, or deleting original Drive files.

### Core Architecture & Guiding Principles
1. **Google Drive Non-Destructive Invariance**: Original files in Google Drive are **strictly read-only**. The archive indexes metadata into an independent operational metadata layer (SQLite/PostgreSQL).
2. **AI Tagging & Human-in-the-Loop Review**: Vision/AI auto-suggests species, behaviors, and environmental tags; designated researchers and admins verify or reject them before final publication.
3. **Institutional Fact Repository & Lineage**: Strict versioning, approval workflows, and attribution (source document, reporting period, reviewer) for all institutional facts.
4. **Role-Based Access Control**: Four granular roles (`Admin`, `Reviewer`, `Editor`, `Viewer`) with persona switching for seamless MVP evaluation.
5. **Multi-User Google Drive Integration**: Independent OAuth connection per user with AES/Fernet encrypted token storage and isolated browsing.

---

## 🚀 Quick Start Guide

### 1. Prerequisites
- **Node.js**: v18+ and `npm`
- **Python**: 3.10+ and `pip`

---

### 2. Running the Backend (FastAPI)

```bash
# Navigate to backend directory
cd backend

# Create & activate a virtual environment (optional but recommended)
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run database setup & seed data (automatic on startup, or manually):
python3 scripts/seed_data.py

# Launch FastAPI development server
uvicorn app.main:app --reload --port 8000
```

- API Docs: [http://localhost:8000/docs](http://localhost:8000/docs)
- API Health Check: [http://localhost:8000/health](http://localhost:8000/health)

---

### 3. Running the Frontend (React + Vite + TypeScript)

```bash
# In a separate terminal, navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Start Vite development server
npm run dev
```

- Application UI: [http://localhost:3000](http://localhost:3000)
- Vite proxies `/api/*` automatically to `http://localhost:8000`.

---

## 🧪 Testing & Verification

### Backend Automated Test Suite (46 Tests)
```bash
# Run pytest across all suites (auth, media, ai review, drive sync, facts, security, multi-user drive)
python3 -m pytest backend/tests/ -v
```

### Frontend TypeScript & Production Build Check
```bash
cd frontend
npm run build
```

---

## 📂 Repository Structure

```
ASIP_MVP/
├── README.md               # Project documentation and quickstart
├── .gitignore              # Unified gitignore for Node & Python
├── backend/                # Python FastAPI Backend
│   ├── app/
│   │   ├── api/            # API Routers (/api/v1/ media, facts, drive, ai, etc.)
│   │   ├── core/           # Config, security, permissions, encryption, exceptions
│   │   ├── database/       # SQLAlchemy engine, session, Base, migrations
│   │   ├── models/         # SQLAlchemy ORM models (User, DriveConnection, Media, Fact, etc.)
│   │   ├── schemas/        # Pydantic schemas
│   │   └── services/       # Drive indexing, AI tagging, facts, auth, multiuser drive
│   ├── scripts/            # Seed data and admin provisioning scripts
│   ├── tests/              # Pytest automated test suite (46 tests)
│   ├── requirements.txt    # Python dependencies
│   └── .env.example        # Environment variables template
└── frontend/               # React 18 + Vite + TypeScript Frontend
    ├── src/
    │   ├── components/     # UI, Layout, Modal components
    │   ├── context/        # Auth and Toast contexts
    │   ├── mocks/          # In-browser mock store fallback
    │   ├── pages/          # Dashboard, Media, AI Review, Facts, Drive, Settings
    │   ├── services/       # API clients for drive, media, facts, ai, auth
    │   └── types/          # TypeScript domain models
    ├── package.json        # Node dependencies & scripts
    └── vite.config.ts      # Vite config with /api reverse proxy
```
