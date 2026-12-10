Installation
============

Docker
------

1. Copy ``.env.example`` to ``.env``.
2. Set ``GEMINI_API_KEY``.
3. Run ``docker compose up --build``.
4. Open http://localhost:8000.

Local development
-----------------

Create a Python 3.12 virtual environment, install ``requirements.txt``, configure
a PostgreSQL database with the pgvector extension, set ``DATABASE_URL`` and
``GEMINI_API_KEY`` in ``.env``, then run::

    uvicorn app.main:app --reload

Tests and documentation
-----------------------

::

    pytest -q
    python -m sphinx -b html docs/source docs/build/html
