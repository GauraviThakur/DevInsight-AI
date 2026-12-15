Application Modules
===================

This section provides API documentation for the main DevInsight AI
application modules.

The documentation is generated using Sphinx autodoc, which reads module
docstrings, classes and function signatures directly from the Python source
code.

Core Configuration
------------------

Modules responsible for application settings and logging.

``app.core.config``
    Centralized environment-based settings, configuration validation
    and cached settings access.

``app.core.logging``
    Application logging configuration.

.. automodule:: app.core.config
   :members:
   :undoc-members:

.. automodule:: app.core.logging
   :members:
   :undoc-members:

Database
--------

Modules responsible for database connectivity, session management
and ORM entities.

``app.db.session``
    SQLAlchemy engine, session management and database base configuration.

``app.models.entities``
    ORM entities representing the application's persisted data.

.. automodule:: app.db.session
   :exclude-members: Base
   :members:
   :undoc-members:

.. automodule:: app.models.entities
   :members:
   :undoc-members:

API Schemas
-----------

Pydantic models used to validate and structure API request and response data.

.. automodule:: app.schemas.analysis
   :members:
   :undoc-members:

API Routes
----------

FastAPI route modules exposing application functionality.

``analysis``
    Code analysis endpoints.

``projects``
    Repository upload, project listing and indexed-file endpoints.

``health``
    Application health-check endpoint.

.. automodule:: app.api.routes.analysis
   :members:
   :undoc-members:

.. automodule:: app.api.routes.projects
   :members:
   :undoc-members:

.. automodule:: app.api.routes.health
   :members:
   :undoc-members:

Application Services
--------------------

Service modules containing the application's core business logic.

``analysis_service``
    Coordinates code investigation and analysis persistence.

``static_analyzer``
    Performs deterministic Python AST-based code inspection.

``repository_indexer``
    Validates ZIP repositories, extracts Python code chunks and generates
    optional embeddings.

``rag_service``
    Retrieves relevant project code using embedding similarity and
    keyword-based fallback.

``gemini_service``
    Provides Gemini text-generation and embedding operations.

.. automodule:: app.services.analysis_service
   :members:
   :undoc-members:

.. automodule:: app.services.static_analyzer
   :members:
   :undoc-members:

.. automodule:: app.services.repository_indexer
   :members:
   :undoc-members:

.. automodule:: app.services.rag_service
   :members:
   :undoc-members:

.. automodule:: app.services.gemini_service
   :members:
   :undoc-members:

AI Agent Workflow
-----------------

The LangGraph workflow coordinates static analysis, Gemini-powered review
and final report generation.

``app.agents.workflow``
    Defines the investigation state, validates AI responses, removes
    duplicate findings and compiles the investigation graph.

.. automodule:: app.agents.workflow
   :members:
   :undoc-members: