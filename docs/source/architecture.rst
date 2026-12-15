Architecture
============

DevInsight AI uses a layered architecture that separates HTTP handling,
business logic, AI integration, repository retrieval and database persistence.

High-Level Architecture
-----------------------

The application follows this request flow:

1. The browser sends requests to the FastAPI application.
2. API routes validate incoming requests and invoke application services.
3. The static analyzer inspects Python source code using the AST module.
4. Repository indexing processes uploaded ZIP archives and stores Python code
   chunks and optional embeddings.
5. The RAG service retrieves relevant repository context.
6. LangGraph coordinates static analysis, Gemini review and report combination.
7. The analysis service stores the resulting report in PostgreSQL.

Core Components
---------------

API Layer
~~~~~~~~~

The modules under ``app/api/routes`` expose HTTP endpoints for code analysis,
repository management, analysis history and health checks.

The API layer handles incoming requests and delegates application logic to
the relevant services.

Static Analysis
~~~~~~~~~~~~~~~

The module ``app/services/static_analyzer.py`` performs deterministic
inspection of Python source code using the standard-library ``ast`` module.

It identifies code issues without executing submitted source files.

Repository Indexing
~~~~~~~~~~~~~~~~~~~

The module ``app/services/repository_indexer.py`` handles ZIP repository
ingestion.

Its responsibilities include:

* Validating ZIP archive entries and paths.
* Enforcing archive size, compression ratio and file-count limits.
* Processing eligible Python source files.
* Extracting functions, classes and module-level code into chunks.
* Generating embeddings when Gemini is configured.
* Persisting code chunks and optional embeddings.

Uploaded source files are read from the archive in memory and are not
extracted to disk or executed.

Gemini Integration
~~~~~~~~~~~~~~~~~~

The module ``app/services/gemini_service.py`` provides the integration with
Google Gemini.

It supports two operations:

* Text generation for AI-assisted code review.
* Embedding generation for source code and retrieval queries.

Model names, API credentials and embedding dimensions are supplied through
application settings.

RAG Retrieval
~~~~~~~~~~~~~

The module ``app/services/rag_service.py`` retrieves relevant code chunks
from the selected project.

When Gemini embeddings are available, it ranks embedded chunks using cosine
distance between the query vector and stored vectors.

If embedding retrieval is unavailable or fails, it uses keyword-based
matching against code content, file paths and symbols.

The default retrieval limit is five chunks.

LangGraph Investigation Workflow
--------------------------------

The module ``app/agents/workflow.py`` defines the investigation workflow
using LangGraph.

The graph contains three sequential nodes.

Static Analysis Node
~~~~~~~~~~~~~~~~~~~~

The first node runs deterministic AST-based analysis against the submitted
Python source code.

It produces findings that can be combined with the AI-generated review.

AI Review Node
~~~~~~~~~~~~~~

The second node sends the following information to Gemini:

* Submitted Python source code.
* Static analysis findings.
* Relevant repository context, when available.
* The selected review focus and filename.

Gemini is instructed to return a structured JSON response containing a
summary, findings, suggested code, test ideas and limitations.

The response is validated before being used. Invalid structures receive
safe defaults, and finding line numbers are checked against the source.

If Gemini is not configured or the request fails, the workflow preserves
the static analysis result and reports the limitation.

Report Combination Node
~~~~~~~~~~~~~~~~~~~~~~~

The final node combines static and AI-generated findings.

It removes duplicate findings using normalized titles, categories, file paths
and line numbers. Static findings are processed first and therefore take
priority when duplicates are identified.

The final report can contain:

* Summary.
* Findings and recommendations.
* Suggested code.
* Test ideas.
* Repository references.
* Limitations.
* Original static analysis results.

Database Layer
--------------

PostgreSQL stores application data, including indexed projects, code chunks
and analysis reports.

SQLAlchemy provides database access and ORM-based persistence. The project
also includes pgvector support for storing embedding vectors.

The current RAG retrieval service loads the selected project's chunks and
calculates cosine similarity in Python. It also provides a keyword-based
fallback when vector retrieval cannot be used.

Trust Boundaries and Safety
---------------------------

Repository source code is treated as untrusted data, not as executable
instructions.

The application applies the following safeguards:

* ZIP paths are validated to prevent unsafe archive paths.
* Unsupported special file entries are rejected.
* Archive size, entry count and compression ratio are limited.
* Python source is parsed without execution.
* AI-generated recommendations are treated as suggestions requiring
  human review.
* Model output is validated before being added to the final report.

External AI providers may receive submitted source code and retrieved
repository context. Users should not submit confidential source code or
secrets without appropriate authorization.
