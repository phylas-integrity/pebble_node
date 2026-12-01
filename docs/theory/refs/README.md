# Theory bibliography

One BibTeX file per theory chapter, named after the chapter file: `01_inventory.bib` for `01_inventory.md`, and so
on. `docs/conf.py` loads every `*.bib` file in this directory (sorted by name) into `bibtex_bibfiles`, so a new file
needs no configuration change.

Rules:

- Citation keys must be unique across all files in this directory. If two chapters cite the same work, define it
  in one file only and cite it from both; a key defined twice makes the `-W` build fail.
- Cite with `{cite}` (author and year as running text) or `{cite:p}` (parenthetical) in MyST Markdown.
- Each chapter closes its own reference list with

  ````md
  ## References

  ```{bibliography}
  :filter: docname in docnames
  ```
  ````

  which lists only the works cited in that chapter.
- Prefer entries with a DOI. Do not add third-party PDFs to the repository.

This README is excluded from the Sphinx build.
