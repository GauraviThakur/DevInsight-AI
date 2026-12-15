# DevInsight AI – Intelligent Code Intelligence Platform

DevInsight AI is an AI-assisted Python code intelligence platform that helps developers understand, review and investigate Python source code and repositories.

It combines deterministic static analysis, Retrieval-Augmented Generation (RAG), Google's Gemini models and LangGraph orchestration to generate structured code-review reports.

## Key Features

- **Code Analysis:** Analyze Python code snippets directly through the web interface.
- **Repository Upload:** Upload ZIP archives containing Python projects for indexing.
- **Static Analysis:** Use Python's AST module to identify syntax errors, risky patterns, long functions and other code-review signals without executing source code.
- **Repository Indexing:** Extract Python functions, classes and module-level code into searchable chunks.
- **AI-Powered Review:** Use Google Gemini to generate explanations, recommendations, suggested code and test ideas.
- **RAG-Based Context Retrieval:** Retrieve relevant repository code using embedding similarity, with keyword matching as a fallback.
- **LangGraph Workflow:** Orchestrate static analysis, AI review and report generation through a structured workflow.
- **Analysis History:** Store and retrieve previous analysis reports.
- **Web Interface and API:** Access functionality through a FastAPI backend and browser-based interface.

## Technology Stack

| Area | Technologies |
|---|---|
| Backend | Python, FastAPI |
| AI Model | Google Gemini |
| Agent Workflow | LangGraph |
| RAG | Embeddings, cosine similarity, keyword fallback |
| Static Analysis | Python AST |
| Database | PostgreSQL |
| Vector Support | pgvector |
| ORM | SQLAlchemy |
| Frontend | HTML, CSS, JavaScript |
| Documentation | Sphinx, Read the Docs theme |
| Deployment | Docker, Docker Compose |
| Testing | pytest, pytest-cov |

## Architecture Overview

```text
                  Browser
                     |
                     v
              FastAPI Application
                     |
          +----------+----------+
          |                     |
          v                     v
    Code Analysis         Repository Upload
          |                     |
          v                     v
    Static Analyzer       ZIP Validation
          |                     |
          |               Python Chunking
          |                     |
          |               Embeddings
          |                     |
          |                     v
          |              PostgreSQL
          |              + pgvector
          |                     |
          +----------+----------+
                     |
                     v
              LangGraph Workflow
                     |
          +----------+----------+
          |          |          |
          v          v          v
       Static      Gemini     Context
      Findings     Review    Retrieval
          |          |          |
          +----------+----------+
                     |
                     v
              Combined Report
                     |
                     v
               PostgreSQL
```

## How It Works

### 1. Code Analysis

Users submit Python source code through the application. The static analyzer parses the code using Python's AST module and generates deterministic findings without executing the submitted source.

### 2. Repository Indexing

Users can upload a ZIP archive containing a Python repository.

The indexing service:

- Validates archive paths and file entries.
- Applies upload, archive-size and file-count limits.
- Processes eligible `.py` files.
- Extracts functions, classes and module-level code into chunks.
- Generates Gemini embeddings when the model is configured.
- Stores code chunks and available embeddings in PostgreSQL.

### 3. Context Retrieval

When a repository is selected for investigation, the RAG service retrieves relevant code chunks.

It uses cosine similarity between embeddings when available. If vector retrieval is unavailable or fails, it falls back to keyword-based matching.

### 4. AI Investigation

LangGraph coordinates three workflow nodes:

1. **Static Analysis:** Collects deterministic findings.
2. **AI Review:** Sends the source code, static findings and relevant repository context to Gemini.
3. **Report Combination:** Combines findings, removes duplicates and prepares the final report.

The resulting report can include explanations, severity levels, recommendations, suggested code, test ideas, references and limitations.

## Safety and Security

DevInsight AI treats uploaded source code as untrusted input.

- Uploaded Python files are not executed.
- ZIP contents are processed in memory rather than extracted to disk.
- ZIP paths and archive entries are validated.
- Upload and archive processing limits are enforced.
- AI-generated findings and recommendations are suggestions and require human review.
- Do not submit confidential source code, credentials or secrets to an external AI provider without appropriate authorization.

## Getting Started

### Prerequisites

- Python 3.12
- Docker Desktop and Docker Compose (for containerized setup)
- A Google Gemini API key for AI-powered reviews
- PostgreSQL with pgvector support (for local development)

### Option 1: Run with Docker

1. Clone the repository:

   ```powershell
   git clone https://github.com/GauraviThakur/DevInsight-AI.git
   cd DevInsight-AI
   ```

2. Create the environment file:

   ```powershell
   Copy-Item .env.example .env
   ```

3. Update `.env` with your Gemini API key and a secure database password.

4. Start the application:

   ```powershell
   docker compose up --build
   ```

5. Open the application:

   - Web application: http://localhost:8000
   - Swagger API documentation: http://localhost:8000/docs

Docker Compose starts the FastAPI application and PostgreSQL database with pgvector support.

### Option 2: Run Locally

1. Create and activate a virtual environment:

   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Install application dependencies:

   ```powershell
   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
   ```

   For development and testing, install the development dependencies instead:

   ```powershell
   python -m pip install -r requirements-dev.txt
   ```

3. Configure the environment:

   ```powershell
   Copy-Item .env.example .env
   ```

4. Update `.env` with:
   - `DATABASE_URL`
   - `GEMINI_API_KEY`
   - Other application settings as required.

5. Ensure PostgreSQL is running and the pgvector extension is available in the configured database.

6. Start the application:

   ```powershell
   uvicorn app.main:app --reload
   ```

7. Open http://localhost:8000.

## Configuration

Application configuration is loaded from environment variables or the `.env` file.

| Variable | Default | Description |
|---|---|---|
| `APP_NAME` | `DevInsight AI` | Application name |
| `APP_ENV` | `development` | Environment: development, testing or production |
| `DATABASE_URL` | Local PostgreSQL URL | Database connection string |
| `GEMINI_API_KEY` | Empty | Gemini API credentials |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Text generation model |
| `GEMINI_EMBEDDING_MODEL` | `gemini-embedding-001` | Embedding model |
| `EMBEDDING_DIMENSIONS` | `768` | Embedding vector dimensions |
| `MAX_UPLOAD_MB` | `20` | Maximum uploaded ZIP size in MB |
| `MAX_FILES_PER_PROJECT` | `300` | Maximum Python files indexed per project |
| `CORS_ORIGINS` | `http://localhost:8000` | Allowed CORS origins |
| `LOG_LEVEL` | `INFO` | Application logging level |

Docker Compose also uses `POSTGRES_PASSWORD` for database configuration. Set a secure value in `.env` before running the application.

Gemini model availability, API quotas and pricing depend on Google's current service terms.

## API Overview

The application exposes REST API endpoints through FastAPI.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Health check |
| POST | `/api/analyze` | Analyze Python source code |
| POST | `/api/projects/upload` | Upload and index a ZIP repository |
| GET | `/api/projects` | List indexed projects |
| GET | `/api/projects/{project_id}/files` | List indexed project files |
| POST | `/api/projects/{project_id}/analyze` | Analyze code with repository context |
| GET | `/api/analyses` | List previous analyses |
| GET | `/api/analyses/{analysis_id}` | Retrieve an analysis report |

Interactive API documentation is available at:

http://localhost:8000/docs

## Testing

Install the development dependencies:

```powershell
python -m pip install -r requirements-dev.txt
```

Run the test suite:

```powershell
pytest -q
```

Generate a test coverage report:

```powershell
pytest --cov=app --cov-report=term-missing
```

Tests are designed to validate application behavior without requiring live Gemini API calls for every test.

## Documentation

Install documentation dependencies:

```powershell
python -m pip install -r docs/requirements.txt
```

Build the Sphinx documentation:

```powershell
python -m sphinx -E -a -b html docs/source docs/build/html
```

Open the generated documentation:

```powershell
Start-Process docs/build/html/index.html
```

## Project Structure

```text
DevInsight_AI/
|
|-- app/
|   |-- agents/
|   |-- api/
|   |   |-- routes/
|   |-- core/
|   |-- db/
|   |-- models/
|   |-- schemas/
|   |-- services/
|   |-- static/
|   |-- templates/
|   |-- main.py
|
|-- docs/
|   |-- requirements.txt
|   |-- source/
|   |-- build/
|
|-- tests/
|-- sql/
|-- .env.example
|-- .gitignore
|-- Dockerfile
|-- docker-compose.yml
|-- requirements.txt
|-- requirements-dev.txt
|-- README.md
```

## Production Considerations

DevInsight AI is a portfolio-oriented application and a foundation for further development. Before production deployment, additional controls should be considered, including:

- User authentication and authorization.
- Tenant isolation and access controls.
- Rate limiting and API abuse protection.
- Secret scanning and sensitive-data handling.
- Audit logging and data-retention policies.
- Secure database and secret management.
- Monitoring, backups and operational alerting.

## Project Goal

The goal of DevInsight AI is to demonstrate practical application development using Python, FastAPI, generative AI, RAG, LangGraph, PostgreSQL and secure source-code processing in an integrated software project.