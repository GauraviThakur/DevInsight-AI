# DevInsight AI — Intelligent Code Intelligence Platform

DevInsight AI is a production-oriented portfolio application for reviewing Python code and investigating Python repositories. It combines deterministic static analysis, Gemini-powered explanations, a LangGraph workflow, and retrieval-augmented generation (RAG) over an uploaded codebase.

## What it does

- Analyze pasted Python snippets.
- Upload a `.zip` Python repository for indexing.
- Parse Python files with `ast` without executing them.
- Identify syntax errors, risky patterns, long functions, broad exception handling, and other review signals.
- Retrieve relevant code chunks from the indexed repository.
- Run a LangGraph investigation workflow that combines static findings, retrieved context, and Gemini.
- Return structured findings, explanations, suggested fixes, and test ideas.
- Browse previous analyses and indexed project files.
- Expose documented FastAPI endpoints and a simple web UI.

> Safety boundary: uploaded code is treated as untrusted data. DevInsight AI does **not** execute uploaded code, install uploaded dependencies, or apply generated patches. Treat AI findings as suggestions requiring human review. Do not upload secrets, credentials, private keys, or confidential source code to a third-party model.

## Architecture

```text
Browser (HTML/CSS/JS)
        |
        v
FastAPI routes ---------------------- PostgreSQL + pgvector
        |                                      ^
        v                                      |
LangGraph investigation workflow              |
   |                                           |
   +-- Python AST/static checks                |
   +-- Gemini generation + embeddings --------+
   +-- RAG retrieval over indexed code chunks
        |
        v
Structured analysis report + history
```

## Quick start (Docker — recommended)

Requirements: Docker Desktop with Compose and a Gemini API key.

1. Copy `.env.example` to `.env`.
2. Set `GEMINI_API_KEY` in `.env`.
3. From this directory run:

   ```bash
   docker compose up --build
   ```

4. Open <http://localhost:8000>.
5. API documentation: <http://localhost:8000/docs>.

The Compose stack starts PostgreSQL with the pgvector extension and the FastAPI application. Database tables are created automatically on application startup.

## Run locally in VS Code (without Docker)

Requirements: Python 3.11+ and PostgreSQL 16+ with pgvector installed.

```powershell
# Windows PowerShell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env with your Gemini API key and PostgreSQL connection details
uvicorn app.main:app --reload
```

Open <http://localhost:8000>.

If PowerShell blocks activation, run:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## Configuration

| Variable | Purpose | Default |
|---|---|---|
| `APP_NAME` | Application title | `DevInsight AI` |
| `APP_ENV` | Environment label | `development` |
| `DATABASE_URL` | PostgreSQL SQLAlchemy URL | local dev database |
| `GEMINI_API_KEY` | Gemini API key | required for AI features |
| `GEMINI_MODEL` | Generation model | `gemini-2.5-flash` |
| `GEMINI_EMBEDDING_MODEL` | Embedding model | `gemini-embedding-001` |
| `EMBEDDING_DIMENSIONS` | Vector size | `768` |
| `MAX_UPLOAD_MB` | Maximum ZIP upload size | `20` |
| `MAX_FILES_PER_PROJECT` | Maximum indexed source files | `300` |
| `CORS_ORIGINS` | Allowed browser origins | `http://localhost:8000` |

Gemini model availability and free-tier limits vary by account, region and date. If a model is unavailable to your account, update the model names in `.env`.

## API overview

- `GET /api/health` — health and configuration status.
- `POST /api/analyze` — analyze a pasted Python snippet.
- `POST /api/projects/upload` — upload and index a ZIP repository.
- `GET /api/projects` — list indexed projects.
- `GET /api/projects/{project_id}/files` — list indexed files.
- `POST /api/projects/{project_id}/analyze` — analyze code with repository context.
- `GET /api/analyses` — list recent analyses.
- `GET /api/analyses/{analysis_id}` — retrieve an analysis.

Interactive OpenAPI docs are available at `/docs`.

## Development and quality

```bash
pytest -q
python -m sphinx -b html docs/source docs/build/html
```

The test suite uses mocks for external Gemini calls. It does not require a Gemini API key for unit tests.

## Project structure

```text
devinsight_ai/
├── app/
│   ├── api/routes/       # HTTP endpoints
│   ├── core/             # settings, logging
│   ├── db/               # database setup
│   ├── models/           # SQLAlchemy models
│   ├── schemas/          # API contracts
│   ├── services/         # analysis, indexing, RAG, Gemini
│   ├── agents/           # LangGraph workflow
│   ├── static/           # CSS and browser JavaScript
│   ├── templates/        # Jinja2 pages
│   └── main.py
├── docs/                 # Sphinx documentation
├── tests/
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## Important production-hardening work before real enterprise deployment

This is a complete runnable portfolio baseline, not a certified enterprise product. Before handling real customer code, add authentication/authorization, tenant isolation, encrypted object storage, malware scanning, audit retention policies, rate limiting, secret scanning, model-provider governance, and an isolated execution service if code execution is ever introduced. Keep uploaded code read-only by default.
