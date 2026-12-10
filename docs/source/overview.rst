Overview
========

Problem
-------

Developers spend time understanding unfamiliar code, reviewing changes,
investigating defects and preparing tests. DevInsight AI provides one workspace
for an initial, evidence-oriented review.

Capabilities
------------

* Analyze pasted Python source.
* Index Python source files from ZIP repositories.
* Parse code with Python's :mod:`ast` module without executing it.
* Retrieve relevant repository context.
* Orchestrate static analysis and model review with LangGraph.
* Persist reports in PostgreSQL.

Safety principles
-----------------

Uploaded source is untrusted input. The application does not execute source
files or install project dependencies. Model-generated suggestions require
human review. Never submit secrets or confidential source code to an external
model without organizational approval.
