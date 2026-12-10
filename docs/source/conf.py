"""Sphinx configuration for DevInsight AI documentation."""

import os
import sys
sys.path.insert(0, os.path.abspath("../.."))

project = "DevInsight AI"
author = "DevInsight AI Contributors"
release = "1.0.0"
extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
]
templates_path = ["_templates"]
exclude_patterns = ["_build"]
html_theme = "sphinx_rtd_theme"
autodoc_typehints = "description"
