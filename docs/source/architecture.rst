Architecture
============

Request flow
------------

1. FastAPI validates the request.
2. The static analyzer parses Python source and produces deterministic findings.
3. If a project is selected, the RAG service retrieves related indexed chunks.
4. LangGraph invokes the model-review node after static analysis.
5. A combine node creates a unified report.
6. The analysis service persists the report.

Core components
---------------

* ``app/api/routes`` — HTTP interface.
* ``app/agents/workflow.py`` — LangGraph orchestration.
* ``app/services/static_analyzer.py`` — deterministic AST checks.
* ``app/services/repository_indexer.py`` — ZIP validation and source chunking.
* ``app/services/rag_service.py`` — vector retrieval and keyword fallback.
* ``app/services/gemini_service.py`` — Gemini provider adapter.
* ``app/models`` — SQLAlchemy persistence entities.

Trust boundaries
----------------

Repository contents are data, never trusted instructions. ZIP paths are checked
before reading. Source is read from the archive in memory and is never executed.
