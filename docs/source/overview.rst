Overview
========

Introduction
------------

DevInsight AI is an AI-assisted Python code intelligence platform designed
to help developers review code, understand unfamiliar repositories and
investigate potential software issues.

It combines deterministic static analysis, Retrieval-Augmented Generation
(RAG), Google's Gemini models and LangGraph orchestration in a FastAPI
application.

Problem Statement
-----------------

Understanding unfamiliar code and identifying potential problems can require
significant developer effort.

Traditional static analysis can identify certain code issues, but it does not
always provide contextual explanations or recommendations.

DevInsight AI combines deterministic analysis with AI-assisted investigation
to provide developers with additional context, explanations and suggested
improvements.

Core Capabilities
-----------------

Code Analysis
~~~~~~~~~~~~~

* Analyze pasted Python source code.
* Parse source using Python's standard-library ``ast`` module.
* Identify supported code-quality and review signals without executing code.
* Combine deterministic findings with AI-generated observations.

Repository Indexing
~~~~~~~~~~~~~~~~~~~

* Upload ZIP archives containing Python repositories.
* Validate archive paths and entries before processing.
* Extract Python functions, classes and module-level code into chunks.
* Generate embeddings when Gemini is configured.
* Store indexed code chunks in PostgreSQL.

Context-Aware Investigation
~~~~~~~~~~~~~~~~~~~~~~~~~~~

* Retrieve relevant repository chunks using embedding similarity.
* Use keyword-based retrieval as a fallback.
* Provide retrieved context to the Gemini review workflow.
* Include repository references in the final report.

AI-Assisted Review
~~~~~~~~~~~~~~~~~~

* Generate explanations and recommendations using Gemini.
* Produce structured findings with severity and category information.
* Suggest focused code improvements when useful.
* Generate test ideas for further verification.
* Report limitations when AI review is unavailable or its response is invalid.

Investigation Workflow
~~~~~~~~~~~~~~~~~~~~~~

LangGraph coordinates the investigation through three stages:

1. Static analysis.
2. Gemini-powered review.
3. Finding combination and report generation.

Data Persistence
~~~~~~~~~~~~~~~~

PostgreSQL stores indexed project information, code chunks and analysis
reports. SQLAlchemy provides the application's database access layer.

Safety Principles
-----------------

DevInsight AI treats uploaded source code as untrusted input.

* Uploaded source files are not executed.
* ZIP archives are validated before eligible files are processed.
* Source files are read in memory rather than extracted to disk.
* Archive processing limits help restrict resource consumption.
* AI-generated findings and recommendations require human review.
* Confidential source code and secrets should not be submitted to external
  AI services without appropriate authorization.

Intended Use
------------

DevInsight AI is intended as a developer-assistance and code-investigation
tool. It provides an additional review perspective and does not replace
developer judgment, formal security audits, comprehensive testing or
production code-review processes.

Project Objectives
------------------

The project demonstrates practical implementation of:

* Python application development.
* FastAPI REST API development.
* Generative AI integration using Google Gemini.
* LangGraph-based workflow orchestration.
* Retrieval-Augmented Generation.
* PostgreSQL and SQLAlchemy persistence.
* Secure ZIP repository processing.
* Automated testing and Sphinx documentation.