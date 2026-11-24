# CWS SMART ARCHIVE
### Drive-Connected Intelligent Media & Information Discovery Platform
**Centre for Wildlife Studies (CWS)**  
*Product Type:* Web Application (MVP / Prototype)  
*Primary Users:* Media & Outreach team, Research Scientists, and Authorised CWS Staff

---

## 1. Project Overview

CWS SMART ARCHIVE is a modern, responsive web application that creates a searchable discovery layer over CWS's existing Google Drive media archive and institutional records.

### Core Product Principle
> **Google Drive remains the original storage system.**  
> The application stores metadata, searchable records, approval tracking, and references to original files.  
> It **never** moves, renames, edits, or deletes original CWS files in Google Drive.

### Two Core Modules
1. **Media Discovery**
   - Search wildlife photographs and videos by species, filename, location, photographer, programme, and keywords.
   - Distinct separation of **AI-suggested tags** (unverified) and **human-verified tags** (searchable).
   - Usage-rights clearance indicators (Known / Unknown / Restricted) with copyright & attribution details.
   - Direct, permission-aware links to open original files in Google Drive.

2. **Approved Facts Register**
   - Institutional facts and statistics with reporting periods and verified source documents.
   - Strict 3-state approval tracking:
     - <span style="color:#059669">**Approved**</span> — Verified and authorised for external communication.
     - <span style="color:#D97706">**Pending**</span> — Awaiting sign-off by an authorised reviewer.
     - <span style="color:#64748B">**Outdated**</span> — Superseded or historical; flagged for review.
   - Traceable link to original source documents in Google Drive.

---

## 2. Technology Stack

- **Framework:** React 18 with TypeScript
- **Build Tool:** Vite
- **Styling:** Tailwind CSS with custom CWS design tokens:
  - Deep Navy Blue: `#102B46` (Primary)
  - Forest Green: `#285943` (Secondary)
  - Muted Yellow: `#F2C94C` (Accent)
  - Neutral Background: `#F7F9F8`
  - Clean Surface: `#FFFFFF`
- **Icons:** Lucide React
- **Routing:** React Router v6
- **Data Caching & Fetching:** TanStack Query v5
- **Data Persistence:** LocalStorage-backed state with full CRUD operations, live dashboard counters, and mock API service layer.

---

## 3. Application Structure & Pages

```
frontend/
├── src/
│   ├── components/
│   │   ├── ui/             # Reusable UI tokens (Badge, Button, Card, Modal, Input, Select, Alert, Skeleton)
│   │   ├── layout/         # AppLayout, Sidebar, Header, GlobalSearchModal, DemoBanner, ToastContainer
│   │   ├── media/          # MediaCard, MediaFilters, MediaEditModal
│   │   ├── facts/          # FactCard, FactStatusBadge, FactFilters
│   │   └── reviews/        # ReviewCard
│   ├── pages/
│   │   ├── Dashboard.tsx    # Live metric counters, recent media, recent facts, pending review queue
│   │   ├── MediaLibrary.tsx # Search, multi-criteria filters, grid/list view toggle, active filter chips
│   │   ├── MediaDetails.tsx # Full metadata inspection, large preview, AI vs verified tags, Drive link
│   │   ├── AIReview.tsx     # Review queue: approve/reject AI suggestions, manual tag entry, bulk actions
│   │   ├── FactsRegister.tsx# Searchable institutional facts, table/grid toggle, approval status badges
│   │   ├── FactDetails.tsx  # Verifiable source details, sign-off workflow, mark outdated
│   │   ├── FactForm.tsx     # Add & edit facts with required source traceability
│   │   ├── Activity.tsx     # Audit & activity timeline tracking approvals and revisions
│   │   ├── Settings.tsx     # Profile, active persona role switcher, Google Drive sync, demo data reset
│   │   └── NotFound.tsx     # 404 fallback
│   ├── services/           # Central API abstraction layer with mock fallback
│   ├── mocks/              # Realistic CWS demonstration datasets and MockStore
│   ├── context/            # AuthContext (Role permissions) & ToastContext (Notifications)
│   ├── types/              # Strongly typed TypeScript interfaces
│   └── utils/              # Class merging (cn) and formatting helpers
```

---

## 4. Key Interactive Features

1. **Role-Based Permissions & Live Persona Switcher:**
   - Supported roles: **Admin**, **Reviewer**, **Editor**, **Viewer**.
   - Review actions (approving/rejecting tags, signing off facts) require Reviewer or Admin.
   - Metadata and fact editing require Editor, Reviewer, or Admin.
   - A built-in role switcher is available in the sidebar and Settings page to test every role interactively.

2. **AI Tag Verification Workflow:**
   - AI suggestions from image analysis (Google Cloud Vision) arrive as **Pending**.
   - Reviewers can approve individual labels (moving them to verified searchable metadata) or reject inaccurate labels.
   - Reviewers can manually add verified tags.
   - Changes immediately update the live database, dashboard metrics, and activity logs.

3. **Global Search Modal (`Ctrl + K`):**
   - Instant search across both media records and approved institutional facts simultaneously.
   - Keyboard accessible (`Ctrl + K` or `Cmd + K` to trigger, `Esc` to dismiss).

4. **Interactive Google Drive Sync:**
   - Manual "Sync Drive" button scans authorized folders and updates the metadata index with progress indicator and toast notifications.

5. **Demo Data Management:**
   - Data persists across browser refreshes via LocalStorage.
   - "Reset All Demo Data" button in Settings allows reverting to the original pristine baseline at any time.

---

## 5. Getting Started

### Prerequisites
- Node.js (v18 or newer)
- npm

### Installation & Development
```bash
# Navigate to the frontend directory
cd frontend

# Install dependencies (already installed)
npm install

# Start the Vite development server
npm run dev
```

The application will be available at `http://localhost:3000`.

### Production Build
```bash
cd frontend
npm run build
```
Generates an optimized production bundle in `frontend/dist/`.
