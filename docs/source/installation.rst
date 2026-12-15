Installation
============

Prerequisites
-------------

Before installing DevInsight AI, ensure the following are available:

* Python 3.12 (required for local development).
* Docker Desktop and Docker Compose (for containerized setup).
* A Google Gemini API key (for AI-powered code review).
* PostgreSQL with pgvector support (for local development).

Docker Installation
-------------------

Docker Compose provides the application and PostgreSQL database services.

1. Clone the repository::

       git clone https://github.com/GauraviThakur/DevInsight-AI.git
       cd DevInsight-AI

2. Create the environment file::

       Copy-Item .env.example .env

3. Open ``.env`` and configure the required values:

   * ``GEMINI_API_KEY`` - your Google Gemini API key.
   * ``POSTGRES_PASSWORD`` - a secure database password.

4. Build and start the application::

       docker compose up --build

5. Open the application:

   * Web interface: http://localhost:8000
   * Interactive API documentation: http://localhost:8000/docs

To stop the application, run::

    docker compose down

To stop the application and remove its Docker volumes, run::

    docker compose down -v

Warning: Removing Docker volumes also removes the persisted database data.

Local Development Installation
-------------------------------

1. Create a Python 3.12 virtual environment::

       py -3.12 -m venv .venv

2. Activate the virtual environment::

       .\.venv\Scripts\Activate.ps1

   If PowerShell blocks script execution, use the following command for the
   current terminal session::

       Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

   Then activate the environment again.

3. Upgrade pip and install application dependencies::

       python -m pip install --upgrade pip
       python -m pip install -r requirements.txt

   For development and testing, install the development dependencies instead::

       python -m pip install -r requirements-dev.txt

   The development requirements include the application dependencies and
   additional testing tools.

4. Create the environment file::

       Copy-Item .env.example .env

5. Configure the following settings in ``.env``:

   * ``DATABASE_URL`` - PostgreSQL connection string.
   * ``GEMINI_API_KEY`` - Google Gemini API key.
   * Other application settings as required.

6. Ensure PostgreSQL is running and the pgvector extension is available
   in the configured database.

   The database connection must match the ``DATABASE_URL`` configured
   in the environment file.

7. Start the FastAPI application::

       uvicorn app.main:app --reload

8. Open http://localhost:8000.

Documentation Dependencies
--------------------------

Install Sphinx and the Read the Docs theme::

    python -m pip install -r docs/requirements.txt

Build the HTML documentation from the project root::

    python -m sphinx -E -a -b html docs/source docs/build/html

Open the generated documentation::

    Start-Process docs/build/html/index.html

Running Tests
-------------

Install the development dependencies::

    python -m pip install -r requirements-dev.txt

Run the test suite::

    pytest -q

Generate a test coverage report::

    pytest --cov=app --cov-report=term-missing

The tests are designed to validate application behavior without requiring
live Gemini API calls for every test.

Configuration Reference
-----------------------

Application settings are loaded from environment variables or the
``.env`` file.

Important settings include:

* ``APP_ENV`` - development, testing or production.
* ``DATABASE_URL`` - PostgreSQL connection string.
* ``GEMINI_API_KEY`` - Gemini API credentials.
* ``GEMINI_MODEL`` - text generation model.
* ``GEMINI_EMBEDDING_MODEL`` - embedding model.
* ``EMBEDDING_DIMENSIONS`` - embedding vector dimensions.
* ``MAX_UPLOAD_MB`` - maximum uploaded archive size.
* ``MAX_FILES_PER_PROJECT`` - maximum Python files indexed per project.
* ``CORS_ORIGINS`` - allowed application origins.
* ``LOG_LEVEL`` - application logging level.

Docker Compose also uses ``POSTGRES_PASSWORD`` for database configuration.

For the complete list of defaults and validation rules, see
:doc:`overview` and the application configuration module documented
in :doc:`modules`.