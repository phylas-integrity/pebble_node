"""Sphinx configuration for the pebble_node documentation.

The documentation is laid out as a book (sphinx-book-theme): an introduction, a getting-started guide, a numbered
theory part, results, the demo notebooks and a reference part. Build from the repository root:

    pip install -r docs/requirements.txt
    sphinx-build -W --keep-going -b html docs docs/_build/html

Demo notebooks
--------------
The notebooks live in ``demos/`` at the repository root, outside the Sphinx source directory. At configuration time
this file copies ``demos/*.ipynb`` and ``demos/README.md`` (as ``index.md``) into ``docs/demos/``, which is
git-ignored. The notebooks are committed with their outputs and are rendered by myst-nb without being executed
(``nb_execution_mode = "off"``), so the docs build needs neither PyTorch nor any data file. Edit the notebooks in
``demos/`` only; ``docs/demos/`` is regenerated on every build.
"""
import glob
import os
import shutil
import sys

DOCS = os.path.abspath(os.path.dirname(__file__))
ROOT = os.path.abspath(os.path.join(DOCS, ".."))

# The task directories are imported by dotted path (for example ``measurement.endf_min``) from the repository root.
sys.path.insert(0, ROOT)


def _sync_demos():
    """Copy the committed demo notebooks into ``docs/demos/`` so myst-nb can render them.

    Files are copied only when their content differs, with timestamps preserved, so incremental builds stay
    incremental. Copies whose source has been removed are deleted.
    """
    src_dir = os.path.join(ROOT, "demos")
    dst_dir = os.path.join(DOCS, "demos")
    os.makedirs(dst_dir, exist_ok=True)
    wanted = {}
    for path in sorted(glob.glob(os.path.join(src_dir, "*.ipynb"))):
        wanted[os.path.basename(path)] = path
    readme = os.path.join(src_dir, "README.md")
    if os.path.isfile(readme):
        wanted["index.md"] = readme
    notebooks = sorted(n for n in wanted if n.endswith(".ipynb"))
    for name, path in wanted.items():
        dst = os.path.join(dst_dir, name)
        with open(path, "rb") as fh:
            new = fh.read()
        if name == "index.md":
            # Link the notebooks into the book navigation.
            toc = "\n\n```{toctree}\n:hidden:\n\n" + "\n".join(n[: -len(".ipynb")] for n in notebooks) + "\n```\n"
            new = new.rstrip() + toc.encode("utf-8")
        old = None
        if os.path.isfile(dst):
            with open(dst, "rb") as fh:
                old = fh.read()
        if new != old:
            with open(dst, "wb") as fh:
                fh.write(new)
    for path in glob.glob(os.path.join(dst_dir, "*")):
        if os.path.basename(path) not in wanted and os.path.isfile(path):
            os.remove(path)


_sync_demos()

# -- Project information ---------------------------------------------------------------------------------------------

project = "pebble_node"
author = "Vish Ratnaswamy"
copyright = "Vish Ratnaswamy"

# -- General configuration -------------------------------------------------------------------------------------------

extensions = [
    "myst_nb",  # MyST Markdown and notebooks (loads myst_parser itself)
    "sphinx_proof",
    "sphinxcontrib.bibtex",
    "sphinx.ext.autodoc",
    "sphinx.ext.autosummary",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
    "sphinx.ext.mathjax",
    "sphinx_copybutton",
]

source_suffix = {
    ".rst": "restructuredtext",
    ".md": "myst-nb",
    ".ipynb": "myst-nb",
}
root_doc = "index"
exclude_patterns = [
    "_build",
    "Thumbs.db",
    ".DS_Store",
    "requirements.txt",
    "theory/refs/README.md",
    "**.ipynb_checkpoints",
]

# -- MyST and notebooks ----------------------------------------------------------------------------------------------

myst_enable_extensions = [
    "dollarmath",
    "amsmath",
    "colon_fence",
    "deflist",
    "html_image",
    "substitution",
]
myst_heading_anchors = 3

# Render the committed outputs; never execute (the notebooks need PyTorch and repository data).
nb_execution_mode = "off"
nb_merge_streams = True

# -- Numbering -------------------------------------------------------------------------------------------------------

numfig = True
math_numfig = True
math_eqref_format = "({number})"
numfig_secnum_depth = 1

# -- Bibliography ----------------------------------------------------------------------------------------------------

# One BibTeX file per theory chapter: docs/theory/refs/<chapter_stem>.bib.
bibtex_bibfiles = sorted(
    os.path.relpath(p, DOCS).replace(os.sep, "/") for p in glob.glob(os.path.join(DOCS, "theory", "refs", "*.bib"))
)
bibtex_reference_style = "author_year"
bibtex_default_style = "plain"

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

html_theme = "sphinx_book_theme"
html_title = "pebble_node"
html_static_path = ["_static"]
html_css_files = ["custom.css"]
html_show_sphinx = False

html_theme_options = {
    "repository_url": "https://github.com/phylas-integrity/pebble_node",
    "repository_branch": "main",
    "path_to_docs": "docs",
    "use_repository_button": True,
    "use_issues_button": True,
    "use_download_button": True,
    "use_fullscreen_button": True,
    "show_toc_level": 2,
    "home_page_in_toc": True,
    "show_navbar_depth": 1,
}

copybutton_prompt_text = r"\$ |>>> "
copybutton_prompt_is_regexp = True
