# Hyundai AI Automotive Assistant – SmartDrive AI

**Assessment Organization:** Cyepro Solutions  
**Project Name:** Hyundai AI Automotive Assistant – SmartDrive AI

An intelligent full-stack automotive consultant powered by **Retrieval-Augmented Generation (RAG)** running **exclusively on the Google Gemini API Free Tier** (`gemini-3.8-flash` + `gemini-embedding-001`). Authenticated consultants and users can upload official Hyundai vehicle PDF brochures, index them into **Supabase PostgreSQL + pgvector**, ask automotive questions with follow-up context, compare vehicle models and variants side-by-side, and generate evidence-based customer recommendations with exact source document and page number citations.

---

## Problem Statement

Automotive dealerships and buyers frequently deal with dense, multi-page PDF brochures across several Hyundai models and trim levels (such as Alcazar, Creta, i20, and Aura). Manually cross-referencing engine specs, safety packages, variant matrices, and seating configurations is slow and error-prone, while generic AI chatbots often hallucinate specifications, prices, or unavailable features.

**SmartDrive AI** solves this by grounding every response strictly in uploaded Hyundai PDF brochures using vector similarity retrieval (`pgvector`), page-preserving chunking (`PyMuPDF`), 1536-dimensional semantic embeddings (`gemini-embedding-001`), and strict citation-enforced reasoning (`gemini-3.8-flash`) with zero paid AI APIs.

---

## Core Features

- **100% Free-Tier AI Architecture:** Powered exclusively by `google-genai` (`gemini-3.8-flash` and `gemini-embedding-001` at 1536 dimensions) with graceful HTTP 429 quota/rate-limit handling and zero paid fallback providers.
- **Authentication & Security:** Supabase email/password signup, login, logout, persistent sessions, protected React routes, backend JWT verification (`HS256` / `JWKS` / Supabase Auth), and PostgreSQL Row Level Security (RLS).
- **PDF Brochure Management:** Upload PDF brochures with file-type, magic-header, size, and SHA-256 duplicate validation; persistent storage in Supabase Storage; automatic PyMuPDF page-by-page extraction; chunk inspection; retry on failures; safe deletion; and bulk `POST /api/documents/reindex` support.
- **Grounded RAG AI Consultant Chat:** Conversational interface with follow-up query contextualization, model filters, persistent conversation history, structured markdown answers, and expandable source document + page number citations.
- **Model & Variant Comparison:** Balanced multi-query vector retrieval across compared models (`Alcazar vs Creta`, `i20 vs Aura`) or variants (`Alcazar Prestige vs Signature`), difference highlighting, common/unique feature breakdown, and explicit `"Not available in uploaded documents."` indicators.
- **Personalized Vehicle Recommendation:** Structured customer requirement intake (budget, family size, seating, daily/highway driving, comfort, safety, technology, performance) producing evidence-backed recommendations with advantages, limitations, missing info notices, and source references.

---

## Technology Stack

| Layer | Technologies |
| --- | --- |
| **Frontend** | React 18, Vite, JavaScript, Tailwind CSS, React Router, Axios, Lucide React, `@supabase/supabase-js`, `react-markdown` |
| **Backend** | Python 3.13, FastAPI, Pydantic v2, Pydantic Settings, PyJWT, Uvicorn |
| **AI & RAG (Free Tier)** | PyMuPDF (`pymupdf`), LangChain (`langchain-text-splitters`), Google GenAI SDK (`google-genai`), Gemini Embeddings (`gemini-embedding-001`, 1536-dim), Gemini Flash (`gemini-3.8-flash`) |
| **Database & Storage** | Supabase PostgreSQL, `pgvector` (HNSW cosine similarity index), Supabase Storage, Supabase Auth, Row Level Security (RLS) |
| **Deployment** | GitHub (Source), Vercel (Frontend), Render (Backend), Supabase (DB/Auth/Storage) |

---

## Architecture

```text
+---------------------------+        HTTPS + Bearer JWT        +-----------------------------+
|  React + Vite Frontend    | --------------------------------> |   FastAPI Backend (Render)  |
|  (Vercel)                 |                                   |                             |
|  - Supabase Auth Client   | <-------------------------------- |  - JWT Verification         |
|  - Dashboard / Docs /     |     JSON + Source Citations       |  - PyMuPDF + Chunker        |
|    Chat / Compare / Rec   |                                   |  - Balanced Vector Retriever|
+---------------------------+                                   +----+------------------+-----+
         |                                                           |                  |
         | Auth (Email/Password)                                     | Embeddings       | Generation
         v                                                           v                  v
+----------------------------------------+              +-----------------+   +-------------------+
|           Supabase Platform            |              | Google Gemini   |   | Google Gemini     |
|  - Supabase Auth                       |              | Free Tier       |   | Free Tier         |
|  - Storage (hyundai-brochures bucket)  |              | gemini-         |   | gemini-3.8-flash  |
|  - PostgreSQL + pgvector + RLS         | <------------| embedding-001   |   | (Grounded RAG)    |
+----------------------------------------+   SQL + RPC    (1536 dims)         +-------------------+
```

---

## RAG Workflow

### 1. Document Indexing Pipeline
`Uploaded PDF` → `Validation (extension, %PDF- header, size, SHA-256 duplicate check)` → `Supabase Storage upload` → `PyMuPDF page-by-page text extraction (preserving 1-indexed page numbers)` → `Text cleaning` → `LangChain RecursiveCharacterTextSplitter (900 chars, 180 overlap)` → `Google Gemini Embeddings (gemini-embedding-001, output_dimensionality=1536, L2-normalized)` → `Supabase document_chunks table (pgvector)`

### 2. Question Answering & Agent Retrieval Pipeline
`User Question / Follow-up` → `Query Contextualization (using conversation history)` → `Gemini Query Embedding (gemini-embedding-001, 1536-dim)` → `pgvector Cosine Similarity Search (match_document_chunks RPC with user_id, model, document, and similarity threshold filters)` → `Balanced Multi-Model Retrieval (for comparisons & recommendations)` → `Gemini Flash Prompt with Strict Grounding System Prompt` → `Cited Answer + Page References`

> **Note on Re-Indexing:** Both document indexing and query embedding use the exact same model (`gemini-embedding-001`) and dimension (`1536`). If switching from a different embedding model, call `POST /api/documents/reindex` to cleanly regenerate all stored chunk vectors from the original PDFs in Supabase Storage.

> **Free-Tier Quota Note:** Google Gemini Free Tier quotas (RPM/TPM/RPD) are governed by Google AI Studio and may change over time. When a limit is reached, SmartDrive AI returns HTTP `429` with a clear retry message and never falls back to paid APIs.

---

## Database Design

All SQL migrations are located in `supabase/migrations/`:
1. `001_initial_schema.sql`: `profiles`, `documents`, `document_chunks` (`vector(1536)` + HNSW cosine index), `conversations`, `chat_messages`, and auth profile triggers.
2. `002_rls_and_storage.sql`: Row Level Security (`auth.uid()`) on all tables + private `hyundai-brochures` storage bucket & folder policies.
3. `003_vector_search_functions.sql`: `match_document_chunks(...)` pgvector RPC and `get_user_vehicle_models(...)` helper RPC.

---

## Folder Structure

```text
Hyundai-AI-Assistant/
|-- frontend/
|   |-- src/
|   |   |-- components/        # Layout, ProtectedRoute, CitationBadge, StatusBadge
|   |   |-- pages/             # Login, Register, Dashboard, Documents, Chat, Compare, Recommend, Settings
|   |   |-- services/          # supabaseClient.js, api.js (Axios + JWT interceptor)
|   |   |-- hooks/             # useDocuments.js
|   |   |-- context/           # AuthContext.jsx
|   |   |-- App.jsx
|   |   |-- main.jsx
|   |   |-- index.css
|   |-- package.json
|   |-- vite.config.js
|   |-- tailwind.config.js
|   |-- vercel.json
|   |-- .env.example
|-- backend/
|   |-- routers/               # health.py, documents.py, chat.py, vehicles.py
|   |-- services/              # document_service.py, chat_service.py, vehicle_agent_service.py
|   |-- rag/                   # chunker.py, embedder.py, retriever.py, generator.py, prompts.py
|   |-- database/              # supabase_client.py, repositories.py
|   |-- models/
|   |-- schemas/               # documents.py, chat.py, vehicles.py
|   |-- core/                  # config.py, errors.py, security.py, dependencies.py, logging.py
|   |-- utils/                 # pdf_utils.py
|   |-- tests/                 # conftest.py, test_auth_and_security.py, test_pdf_and_documents.py, test_rag_and_agent.py
|   |-- main.py
|   |-- requirements.txt
|   |-- pytest.ini
|   |-- .env.example
|-- supabase/
|   |-- migrations/
|       |-- 001_initial_schema.sql
|       |-- 002_rls_and_storage.sql
|       |-- 003_vector_search_functions.sql
|-- docs/
|   |-- SUPABASE_SETUP.md
|   |-- DEPLOYMENT_GUIDE.md
|-- render.yaml
|-- README.md
|-- .gitignore
```

---

## Installation & Local Setup

### 1. Obtain a Free-Tier Google Gemini API Key
1. Visit [Google AI Studio API Keys](https://aistudio.google.com/apikey).
2. Sign in with your Google account and click **Create API Key** on a project **without** paid Cloud Billing linked.
3. Copy the key for `GEMINI_API_KEY` in `backend/.env`.

### 2. Supabase Setup
Follow [docs/SUPABASE_SETUP.md](./docs/SUPABASE_SETUP.md) to create your Supabase project and execute the SQL migrations in `supabase/migrations/`.

### 3. Backend Setup
```bash
cd Hyundai-AI-Assistant/backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
# Edit .env with your SUPABASE_URL, SUPABASE_ANON_KEY, SUPABASE_SERVICE_ROLE_KEY,
# SUPABASE_JWT_SECRET, and GEMINI_API_KEY

uvicorn main:app --reload --port 8000
```
API docs are available at `http://localhost:8000/docs`.

### 4. Frontend Setup
```bash
cd Hyundai-AI-Assistant/frontend
npm install
cp .env.example .env
# Edit .env with VITE_API_BASE_URL=http://localhost:8000, VITE_SUPABASE_URL, and VITE_SUPABASE_ANON_KEY

npm run dev
```
Open `http://localhost:5173`.

---

## Environment Variables

### Backend (`backend/.env`)
| Variable | Description |
| --- | --- |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_ANON_KEY` | Supabase public anon key |
| `SUPABASE_SERVICE_ROLE_KEY` | Supabase private service-role key (backend only) |
| `SUPABASE_JWT_SECRET` | Supabase JWT secret (backend only) |
| `SUPABASE_STORAGE_BUCKET` | Storage bucket name (`hyundai-brochures`) |
| `GEMINI_API_KEY` | Google Gemini API key (free tier, backend only) |
| `GEMINI_MODEL` | Gemini Flash generation model (`gemini-3.8-flash`) |
| `GEMINI_EMBEDDING_MODEL` | Gemini embedding model (`gemini-embedding-001`) |
| `GEMINI_EMBEDDING_DIMENSIONS` | Vector dimension (`1536`) |

### Frontend (`frontend/.env`)
| Variable | Description |
| --- | --- |
| `VITE_API_BASE_URL` | Backend API base URL |
| `VITE_SUPABASE_URL` | Supabase project URL |
| `VITE_SUPABASE_ANON_KEY` | Supabase public anon key |

---

## API Documentation

| Method | Endpoint | Auth | Description |
| --- | --- | --- | --- |
| `GET` | `/health` | Public | Health check & Gemini/Supabase readiness flags |
| `POST` | `/api/documents/upload` | Bearer JWT | Upload, store, extract, chunk, and embed a Hyundai PDF brochure |
| `GET` | `/api/documents` | Bearer JWT | List user's brochures with search, model, and status filters |
| `POST` | `/api/documents/reindex` | Bearer JWT | Re-index all stored brochures with the configured Gemini embedding model |
| `GET` | `/api/documents/{document_id}` | Bearer JWT | Retrieve document metadata and extracted chunk previews |
| `POST` | `/api/documents/{document_id}/retry` | Bearer JWT | Retry processing a failed document from Supabase Storage |
| `DELETE` | `/api/documents/{document_id}` | Bearer JWT | Delete brochure metadata, Storage PDF, and vector chunks |
| `POST` | `/api/chat` | Bearer JWT | RAG chat with follow-up context and source citations |
| `GET` | `/api/conversations` | Bearer JWT | List authenticated user's conversations |
| `GET` | `/api/conversations/{conversation_id}` | Bearer JWT | Fetch full conversation message history |
| `DELETE` | `/api/conversations/{conversation_id}` | Bearer JWT | Delete a conversation and its messages |
| `POST` | `/api/vehicles/features` | Bearer JWT | Extract structured features for a Hyundai model |
| `POST` | `/api/vehicles/compare` | Bearer JWT | Compare two Hyundai models or two variants side-by-side |
| `POST` | `/api/vehicles/recommend` | Bearer JWT | Recommend a Hyundai vehicle based on customer requirements |

---

## Testing

Run the automated backend test suite (`pytest`):
```bash
cd Hyundai-AI-Assistant/backend
.\.venv\Scripts\pytest.exe -v
```
Build the frontend production bundle:
```bash
cd Hyundai-AI-Assistant/frontend
npm run build
```

---

## Deployment

See [docs/DEPLOYMENT_GUIDE.md](./docs/DEPLOYMENT_GUIDE.md) for complete step-by-step deployment instructions for **GitHub**, **Supabase**, **Render**, and **Vercel**.

### Deployment Checklist
- [ ] Run SQL migrations (`001`, `002`, `003`) in Supabase SQL Editor.
- [ ] Configure Supabase Auth Site URL & Redirect URLs.
- [ ] Obtain a free-tier `GEMINI_API_KEY` from Google AI Studio (no billing account linked).
- [ ] Push repository to GitHub.
- [ ] Deploy `backend/` on Render using `render.yaml` and configure private environment variables.
- [ ] Deploy `frontend/` on Vercel with `VITE_API_BASE_URL`, `VITE_SUPABASE_URL`, and `VITE_SUPABASE_ANON_KEY`.
- [ ] Set `CORS_ORIGINS` on Render to the live Vercel URL.
- [ ] Verify `/health`, registration/login, PDF brochure upload, RAG chat, comparisons, and recommendations in production.

---

## Screenshots & Demonstration Video

- **Screenshots:** *(Add screenshots of Dashboard, Document Management, AI Chat with Citations, Vehicle Comparison, and Recommendation pages after deploying with live brochures.)*
- **Demonstration Video:** *(Placeholder: Insert link to walkthrough video demonstrating PDF upload, RAG Q&A with citations, comparisons, and recommendations.)*

---

## Assessment Requirement Checklist

- [x] React + Vite + JavaScript + Tailwind CSS + React Router + Axios + Lucide React frontend
- [x] Python + FastAPI + Pydantic REST backend
- [x] Supabase PostgreSQL + pgvector + Storage + Auth + RLS SQL migrations
- [x] PyMuPDF page-preserving PDF extraction + LangChain chunking + vector indexing
- [x] Google Gemini free-tier embeddings (`gemini-embedding-001`, 1536-dim) + Gemini Flash (`gemini-3.8-flash`) RAG generation with strict grounding system prompt
- [x] Protected routes + backend JWT verification + zero exposed secrets on frontend
- [x] Duplicate PDF detection, error handling, retry, safe re-indexing, and cascade vector/storage deletion
- [x] All 5 automotive agent scenarios (Alcazar features, Alcazar vs Creta, Alcazar variants, i20 vs Aura, customer recommendation)
- [x] Automated test suite covering auth, isolation, PDF extraction, Gemini SDK mocking (1536 dims & 429 rate-limit handling), RAG, comparisons, recommendations, and unsupported queries
- [x] Production deployment configs (`render.yaml`, `frontend/vercel.json`, `.env.example`, deployment docs)
"# hyundai-ai-assistant" 
