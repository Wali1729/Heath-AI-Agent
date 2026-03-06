## 🩺 HIA (Health Insights Agent)

AI backend and web app for analyzing blood test reports and providing structured health insights, with secure user accounts, per‑report sessions, and chat over your report using RAG.

This README describes the **current FastAPI backend–driven architecture**, how it works end‑to‑end, and how to run it locally.

---

## 🌟 What HIA Is Trying To Achieve

- **Turn raw lab reports into understandable insights**: Given a blood report (PDF or text), the system extracts the content and uses LLMs to produce a structured, patient‑friendly explanation.
- **Keep analyses organized per user and session**: Each user can have multiple sessions, each tied to one report and its analysis/chat history.
- **Enable follow‑up questions with context**: After an analysis is generated, users can chat about their report; answers are grounded in the report text via RAG.
- **Control usage safely**: Daily analysis limits and model fallbacks keep the service reliable and protect underlying AI resources.

---

## 🛠️ Tech Stack

- **Backend**: FastAPI (`backend/app/main.py`)
- **Database / ORM**: PostgreSQL via SQLAlchemy
- **Auth & Security**:
  - JWT access tokens (`python-jose`, `passlib[bcrypt]`)
  - Password hashing with bcrypt (see `backend/DEPS.md` for notes)
- **AI / LLMs**:
  - Groq API
  - Multi‑tier model cascade (`AnalysisService` / `ModelManager`)
  - RAG for chat over reports using FAISS + HuggingFace embeddings
- **PDF Processing**: `pdfplumber`
- **Vector / RAG**:
  - `langchain-text-splitters`
  - `langchain-huggingface`
  - `langchain-community`
  - `faiss-cpu`
- **Frontend**:
  - Separate Vite/React frontend in `frontend/` (talks to the FastAPI backend via `/api/v1/...` routes)

---

## ⚙️ Backend Architecture Overview

- **Application entrypoint**: `backend/app/main.py`
  - Creates the FastAPI app with CORS enabled.
  - On startup, creates all database tables via SQLAlchemy.
  - Mounts versioned API routes under `API_V1_PREFIX` (default: `/api/v1`).
- **Routers** (`backend/app/api`):
  - `auth.py`: signup, login (JWT), and `GET /auth/me`.
  - `sessions.py`: CRUD for chat/analysis sessions.
  - `report.py`: upload or set report text for a session.
  - `analysis.py`: trigger AI analysis for a given session/report.
  - `chat.py`: chat over an analyzed report using RAG.
- **Services** (`backend/app/services`):
  - `ai.py`:
    - `ModelManager`: encapsulates Groq clients and model‑tier selection/fallback.
    - `AnalysisService`: orchestrates rate limiting, calls Groq, and persists analysis messages.
  - `rag.py`:
    - `ChatRagService`: builds a vector store from the report text and answers follow‑up questions with RAG+LLM.
  - `pdf.py`: extracts text from uploaded PDFs using `pdfplumber`.
- **Persistence / DB**:
  - `db/session.py`: SQLAlchemy engine, `SessionLocal`, and `Base`.
  - `models/`: SQLAlchemy models (e.g., `User`, `ChatSession`, `ChatMessage`, `AnalysisRequest`).
  - `schemas/`: Pydantic models for request/response validation.
- **Configuration & Security**:
  - `core/config.py`: central settings (env‑driven).
  - `core/security.py`: password hashing and JWT encode/decode.

---

## 🔐 Configuration & Environment

Backend configuration is managed by Pydantic settings (`backend/app/core/config.py`) and loaded from environment variables (or a `.env` file in the backend root).

**Required environment variables:**

- **Core**
  - `APP_NAME` (optional, default: `"Health Insights Agent"`)
  - `API_V1_PREFIX` (optional, default: `"/api/v1"`)
- **Security / Auth**
  - `SECRET_KEY` – strong random string used for JWT signing.
  - `ACCESS_TOKEN_EXPIRE_MINUTES` (optional, default: `1440` / 1 day).
  - `ALGORITHM` (optional, default: `"HS256"`).
- **Database**
  - `DATABASE_URL` – e.g. `postgresql://user:password@localhost:5432/hia`.
- **AI / Groq**
  - `GROQ_API_KEY` – Groq API key for LLM calls.
- **Usage & Limits**
  - `DAILY_ANALYSIS_LIMIT` (optional, default: `15`).
- **PDF Limits**
  - `MAX_PDF_PAGES` (optional, default: `10`).
  - `MAX_UPLOAD_SIZE_MB` (optional, default: `5`).

Create a `.env` file in `backend/` with:

```env
APP_NAME="Health Insights Agent"
API_V1_PREFIX="/api/v1"
SECRET_KEY="replace-with-a-strong-secret"
ACCESS_TOKEN_EXPIRE_MINUTES=1440
ALGORITHM="HS256"
DATABASE_URL="postgresql://user:password@localhost:5432/hia"
GROQ_API_KEY="your-groq-api-key"
DAILY_ANALYSIS_LIMIT=15
MAX_PDF_PAGES=10
MAX_UPLOAD_SIZE_MB=5
```

---

## 🚀 Running The Backend

From the repo root:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn backend.app.main:app --reload
```

The API will be available at:

- `http://localhost:8000` – FastAPI root
- `http://localhost:8000/docs` – Swagger UI
- `http://localhost:8000/redoc` – ReDoc

The versioned API is mounted under `API_V1_PREFIX` (by default `/api/v1`), so for example:

- `POST /api/v1/auth/signup`
- `POST /api/v1/auth/login`
- `GET  /api/v1/sessions`

---

## 🧠 How The System Works (Step‑By‑Step)

### 1. User Authentication

- A new user calls `POST /api/v1/auth/signup` with `name`, `email`, and `password`.
  - The password is hashed with bcrypt (via Passlib) and stored.
  - Passwords longer than 72 characters are rejected to avoid ambiguous bcrypt truncation (see `backend/DEPS.md`).
- The user logs in via `POST /api/v1/auth/login` (OAuth2 password flow).
  - On success, the backend issues a JWT access token with `sub=<user_id>` and an expiry, signed using `SECRET_KEY`.
- Authenticated endpoints (sessions, reports, analysis, chat) use a `get_current_user` dependency to:
  - Read the bearer token.
  - Decode and validate it.
  - Load the associated `User` from the database.

### 2. Session Management

- A user creates a session with `POST /api/v1/sessions`.
  - Request body: `ChatSessionCreate` (optional `title`).
  - If no title is provided, a timestamp‑based title is generated.
  - A `ChatSession` row is created and associated to the current user.
- The user can:
  - List their sessions via `GET /api/v1/sessions`.
  - Fetch a single session and its message thread via `GET /api/v1/sessions/{session_id}`.
  - Delete a session via `DELETE /api/v1/sessions/{session_id}`.

The session is the anchor for:

- The uploaded / provided report text.
- The analysis result and associated messages.
- The ongoing chat history.

### 3. Report Ingestion (PDF or Raw Text)

Within a given session:

- **Upload a PDF** via `POST /api/v1/sessions/{session_id}/upload-report`:
  - Endpoint accepts `multipart/form-data` with `file`.
  - `extract_text_from_pdf` reads the PDF (respecting `MAX_PDF_PAGES` and `MAX_UPLOAD_SIZE_MB`).
  - Extracted text is stored as `session.report_text` and a preview is returned.
- **Or set raw text directly** via `POST /api/v1/sessions/{session_id}/set-report-text`:
  - Body: `ReportTextRequest` with `report_text`.
  - Backend validates non‑empty text, stores it on the session and returns a preview.

At this point, the system has **structured session state and raw report text** ready for analysis.

### 4. AI Analysis (Multi‑Model Cascade)

To generate a full analysis:

- Client calls `POST /api/v1/sessions/{session_id}/analyze` with `AnalysisRequest`:
  - `patient_name`, `age`, `gender`.
  - Optional `report` (if omitted, backend uses `session.report_text`).
  - Optional `check_only` (see below).
- The endpoint:
  1. Validates that the session belongs to the current user.
  2. If `check_only` is `true`, it:
     - Calls `AnalysisService.check_rate_limit` to see if the user can run another analysis today.
     - Returns a simple `AnalysisResult` indicating whether a full analysis is allowed, without calling the LLM.
  3. Otherwise:
     - Ensures there is report text (either from the payload or the session).
     - Assembles a `data` payload (`patient_name`, `age`, `gender`, `report`).
     - Pulls the `"comprehensive_analyst"` system prompt from `SPECIALIST_PROMPTS`.
     - Calls `ModelManager.generate_analysis(...)`.

**ModelManager’s multi‑model flow:**

- Maintains a `MODEL_CONFIG` mapping for tiers:
  - **PRIMARY**: `meta-llama/llama-4-maverick-17b-128e-instruct`
  - **SECONDARY**: `llama-3.3-70b-versatile`
  - **TERTIARY**: `llama-3.1-8b-instant`
  - **FALLBACK**: `llama3-70b-8192`
- For each attempt:
  - Selects the appropriate tier based on `retry_count`.
  - Calls Groq’s chat completion API with the system prompt + user data.
  - If a **rate‑limit/quota** error occurs, it automatically retries with the next tier.
  - After 3 retries, if all tiers fail, it returns a failure message.

**On successful analysis:**

- An `AnalysisRequest` record is written for rate‑limiting.
- `session.report_text` is updated with the analyzed report text (for later RAG use).
- Three `ChatMessage` rows are added:
  - A synthetic user message describing the analysis request.
  - A system message embedding the raw report text (for compatibility with the previous app).
  - An assistant message with the analysis result (optionally annotated with the model used).
- The endpoint returns `AnalysisResult` with:
  - `success`
  - `content` (the analysis text)
  - `model_used` (if available)

### 5. Chatting Over The Report (RAG)

To ask follow‑up questions:

- Client calls `POST /api/v1/sessions/{session_id}/chat` with `ChatRequest` (`question`).
- The endpoint:
  1. Verifies session ownership and that `session.report_text` exists.
  2. Loads the chat history from `ChatMessage` ordered by creation.
  3. Passes `question`, `report_text`, and `chat_history` to `ChatRagService.get_response(...)`.

**Inside `ChatRagService`:**

1. **Contextualizing the query**:
   - Takes the last few messages of history.
   - Asks the LLM to rewrite the question into a standalone query if needed.
2. **Building the vector store**:
   - Splits `report_text` into overlapping chunks via `RecursiveCharacterTextSplitter`.
   - Builds a FAISS index using `HuggingFaceEmbeddings` (`all-MiniLM-L6-v2`).
   - Falls back to `FakeEmbeddings` if the huggingface stack is not available (so the system still runs, just without true semantic search).
3. **Retrieving context**:
   - Retrieves top‑k relevant chunks (default `k=3`) for the contextualized query.
   - Concatenates them into a context string (unless the report is missing or retrieval fails).
4. **Answering via Groq**:
   - Prepares a concise QA system prompt.
   - Optionally includes conversation history (last few messages).
   - Sends a user message that includes:
     - The retrieved context (if available).
     - The original question.
   - Returns the model’s answer or a graceful error string.

Back in the API layer:

- The user question and assistant answer are persisted as `ChatMessage` rows.
- The endpoint returns `ChatResponse` with `answer`.

This gives users a **grounded, conversational interface** over their specific report and analysis.

---

## 🧱 High‑Level Project Structure

At a high level, the repository looks like:

```text
hia/
├── backend/                 # FastAPI backend (described above)
├── frontend/                # Vite/React frontend consuming the backend APIs
├── public/                  # Public assets (e.g. demo GIFs, diagrams)
├── requirements.txt         # Legacy/Streamlit requirements (kept for reference)
├── README.md                # This file
└── ...                      # Other meta files (LICENSE, CONTRIBUTING, etc.)
```

Within `backend/`:

```text
backend/
├── app/
│   ├── api/                 # FastAPI routers (auth, sessions, report, analysis, chat)
│   ├── core/                # Config, security, prompts
│   ├── db/                  # SQLAlchemy session and base
│   ├── models/              # Database models
│   ├── schemas/             # Pydantic schemas
│   └── services/            # AI, RAG, PDF services
├── requirements.txt         # Backend‑specific dependencies
└── DEPS.md                  # Notes on bcrypt/passlib behavior
```

---

## 🧩 How The Frontend Uses The Backend (Conceptual)

Although the frontend implementation lives separately in `frontend/`, the expected flow is:

1. User signs up and logs in using the auth endpoints; frontend stores the JWT.
2. Frontend creates a session, then:
   - Uploads a report PDF, **or**
   - Sets raw report text directly.
3. Frontend calls the analysis endpoint and displays the returned content.
4. Frontend uses the chat endpoint for follow‑up questions, rendering the conversation thread as messages.

Any HTTP client (web UI, mobile app, or CLI) can implement the same flow by calling the `/api/v1/...` endpoints described above.

---

