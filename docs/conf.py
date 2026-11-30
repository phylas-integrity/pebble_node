"""Sphinx configuration for the pebble_node documentation.

Build from the repository root:

    pip install -r docs/requirements.txt
    sphinx-build -W --keep-going -b html docs docs/_build/html
"""
import os
import sys

# The task directories are imported by dotted path (for example ``measurement.endf_min``) from the repository root.
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

# -- Project information ---------------------------------------------------------------------------------------------

project = "pebble_node"
author = "Vish Ratnaswamy"
copyright = "Vish Ratnaswamy"

# -- General configuration -------------------------------------------------------------------------------------------

extensions = [
    "myst_parser",
    "sphinx.ext.autodoc",
    "sphinx.ext.autosummary",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
    "sphinx.ext.mathjax",
    "sphinx_copybutton",
]

source_suffix = {
    ".rst": "restructuredtext",
    ".md": "markdown",
}
root_doc = "index"
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store", "requirements.txt"]

myst_heading_anchors = 3

# -- Autodoc ---------------------------------------------------------------------------------------------------------

autosummary_generate = False
autodoc_default_options = {
    "members": True,
    "undoc-members": False,
    "show-inheritance": True,
}
autodoc_member_order = "bysource"
autodoc_typehints = "description"

# Every third-party dependency is mocked, so the docs build needs only docs/requirements.txt. Only modules that
# import without running a computation or writing a file are documented (see docs/api/).
autodoc_mock_imports = [
    # numerical stack (requirements.txt)
    "numpy",
    "scipy",
    "pandas",
    "h5py",
    "matplotlib",
    "PIL",
    "openpyxl",
    "yaml",
    "torch",
    # optional or containerised tools (Docker images, separate venvs)
    "openmc",
    "yade",
    "hls4ml",
    "keras",
    "tensorflow",
    "rule4ml",
    "pypdf",
    # sibling checkouts used read-only (../pebble_twin, ../seismic_toy)
    "amortized",
    "seismic_amortized",
]

napoleon_google_docstring = True
napoleon_numpy_docstring = True


def _docstring_as_literal(app, what, name, obj, options, lines):
    """Render docstrings verbatim.

    The docstrings in this repository are plain text (usage lines, column-aligned tables, formulas), not
    reStructuredText. Wrapping each one in a literal block keeps its layout and avoids markup warnings.
    """
    if not lines:
        return
    body = ["    " + ln if ln.strip() else "" for ln in lines]
    lines[:] = ["::", ""] + body + [""]


def setup(app):
    # Run after napoleon (priority 500) so napoleon never sees the wrapped text.
    app.connect("autodoc-process-docstring", _docstring_as_literal, priority=900)

# -- HTML output -----------------------------------------------------------------------------------------------------

html_theme = "furo"
html_title = "pebble_node"
html_static_path = ["_static"]
html_show_sphinx = False

copybutton_prompt_text = r"\$ |>>> "
copybutton_prompt_is_regexp = True
