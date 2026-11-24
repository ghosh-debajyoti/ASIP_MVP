# Find Anything CWS — Backend API

**Drive-Connected Intelligent Media & Information Discovery Platform**  
*Centre for Wildlife Studies (CWS)*  
*Role & Stack:* FastAPI, SQLAlchemy 2.0, PostgreSQL (with SQLite zero-setup development fallback), Pydantic v2, Alembic, Google Drive API, Google OAuth 2.0.

---

## 1. Architectural Principles

1. **Google Drive Custody**: Google Drive remains the authoritative repository for all CWS wildlife media and institutional documents. The backend maintains an indexing and verification layer with references to original Drive files. Original files are **never** moved, modified, renamed, or deleted.
2. **Human Authority over AI**: AI suggested tags (via Google Cloud Vision or the modular AI provider) arrive strictly as `pending`. Human reviewers hold sole authority to verify or reject suggestions.
3. **Institutional Facts Traceability**: Every approved fact in the Facts Register requires a verifiable source document reference in Google Drive and an applicable reporting period. Editing an approved fact automatically resets its status to `pending` and logs historical changes to `fact_versions`.
4. **Self-Approval Prevention**: Creators cannot approve their own submitted facts. A separate reviewer or administrator sign-off is enforced on the backend.
5. **Role-Based Access Control**: Strict server-side permission enforcement across four roles:
   - **Admin**: System management, Drive sync, user admin, full access.
   - **Reviewer**: AI tag sign-off, fact verification and approval, status management.
   - **Editor**: Media metadata curation, fact creation and editing.
   - **Viewer**: Read-only discovery across approved media and facts.

---

## 2. Project Structure

```
backend/
├── app/
│   ├── main.py                  # FastAPI application entrypoint, CORS, routers
│   ├── api/
│   │   ├── dependencies.py      # Auth and RBAC dependency injectors
│   │   └── v1/
│   │       ├── auth.py          # Google OAuth, persona switcher, user profiles
│   │       ├── media.py         # Media CRUD, search, filtering, pagination
│   │       ├── facts.py         # Facts Register, approval workflow, versioning
│   │       ├── ai.py            # AI vision labeling, review queue, tag approval
│   │       ├── drive.py         # Google Drive manual sync and status
│   │       ├── dashboard.py     # Live database-calculated metrics
│   │       ├── activity.py      # Comprehensive audit trail
│   │       └── search.py        # Unified cross-module global search
│   ├── core/
│   │   ├── config.py            # Pydantic Settings & environment variables
│   │   ├── security.py          # JWT creation and token validation
│   │   ├── permissions.py       # RBAC permission matrix
│   │   └── exceptions.py        # Standardized CWS application exceptions
│   ├── database/
│   │   ├── base.py              # SQLAlchemy DeclarativeBase
│   │   └── session.py           # Engine & SessionLocal generator
│   ├── models/                  # SQLAlchemy 2.0 ORM Models
│   │   ├── user.py              # users table
│   │   ├── media.py             # media table
│   │   ├── media_tag.py         # media_tags table
│   │   ├── fact.py              # facts table
│   │   ├── fact_version.py      # fact_versions table
│   │   ├── activity_log.py      # activity_logs table
│   │   └── sync_log.py          # sync_logs table
│   ├── schemas/                 # Pydantic v2 schemas
│   ├── services/                # Modular business logic services
│   │   ├── auth/                # OAuth & token service
│   │   ├── drive/               # DriveIndexer & mock/real adapters
│   │   ├── media/               # Media search & metadata service
│   │   ├── facts/               # Facts & approval workflow service
│   │   ├── ai/                  # AI labeling & review service
│   │   ├── search/              # Unified search service
│   │   ├── activity/            # Activity logging service
│   │   └── dashboard/           # Aggregated statistics service
│   └── utils/
├── alembic/                     # Database migrations
├── scripts/
│   └── seed_data.py             # CWS baseline dataset seeder
├── tests/                       # Pytest automated test suite
├── requirements.txt
├── alembic.ini
├── .env.example
└── README.md
```

---

## 3. Setup & Installation

### Prerequisites
- Python 3.11+
- pip

### Step 1: Install Dependencies
```bash
cd backend
pip install -r requirements.txt
```

### Step 2: Configure Environment
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```

The default `.env` is pre-configured with SQLite for immediate out-of-the-box local development:
```env
DATABASE_URL="sqlite:///./cws_archive.db"
AI_PROVIDER="mock"
```

To connect to **Supabase** or **PostgreSQL**, simply update `DATABASE_URL`:
```env
DATABASE_URL="postgresql+psycopg2://postgres:YOUR_PASSWORD@db.YOUR_PROJECT.supabase.co:5432/postgres"
```

### Step 3: Run Database Migrations
```bash
alembic upgrade head
```

### Step 4: Seed Initial CWS Demonstration Records
```bash
python scripts/seed_data.py
```

### Step 5: Start the API Server
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
Interactive API Documentation will be available at:
- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)
- **Health Check**: [http://localhost:8000/health](http://localhost:8000/health)

---

## 4. Key API Endpoints

| Area | Method | Endpoint | Description |
|---|---|---|---|
| **Health** | `GET` | `/health` | API service health check |
| **Auth** | `GET` | `/api/auth/me` | Current user profile & resolved permissions |
| **Auth** | `POST` | `/api/auth/switch-role` | Switch persona (Admin / Reviewer / Editor / Viewer) |
| **Media** | `GET` | `/api/media` | Search & filter media records |
| **Media** | `GET` | `/api/media/{id}` | Detailed media inspection with tags |
| **Media** | `POST` | `/api/media` | Index new media asset (Editor/Admin) |
| **Media** | `PATCH` | `/api/media/{id}` | Update metadata fields |
| **Media** | `DELETE` | `/api/media/{id}` | Delete media index record only (Admin) |
| **AI** | `POST` | `/api/ai/tag/{media_id}` | Trigger AI Vision labeling |
| **AI** | `GET` | `/api/ai/reviews` | Retrieve review queue |
| **AI** | `POST` | `/api/ai/reviews/{id}/tags/{t_id}/approve` | Approve AI tag into verified metadata |
| **AI** | `POST` | `/api/ai/reviews/{id}/tags/{t_id}/reject` | Reject inaccurate AI tag |
| **Facts** | `GET` | `/api/facts` | Search approved facts (pending/outdated with filter) |
| **Facts** | `POST` | `/api/facts` | Submit new pending fact with source document |
| **Facts** | `PATCH` | `/api/facts/{id}` | Update fact (triggers re-review & versioning) |
| **Facts** | `POST` | `/api/facts/{id}/approve` | Sign-off & approve fact (Reviewer/Admin) |
| **Facts** | `POST` | `/api/facts/{id}/mark-outdated` | Flag fact as outdated |
| **Drive** | `GET` | `/api/drive/sync-status` | Get Drive connection & sync status |
| **Drive** | `POST` | `/api/drive/sync` | Trigger manual Drive archive synchronisation |
| **Dashboard** | `GET` | `/api/dashboard/stats` | Live database-computed archive metrics |
| **Activity** | `GET` | `/api/activity` | Full audit & activity timeline |
| **Search** | `GET` | `/api/search?q={query}` | Cross-module search across Media & Facts |

---

## 5. Automated Tests

Execute the test suite using pytest:
```bash
cd backend
python -m pytest tests/ -v
```
The test suite covers:
- Authentication & JWT token resolution
- Role-based access control restrictions
- Media CRUD, duplicate Drive ID prevention, filtering, and search
- Fact creation, approval workflows, version history, self-approval prevention
- AI tag suggestions, human verification, and restricted media boundaries
- Google Drive indexing & idempotent synchronization
- Database-calculated dashboard metrics & audit trail logging
