---
title: "P9: Ship it"
group: "Part 3: Building services"
summary: Turn one of your tools into a real package with tests, linting, type checks, CI on GitHub Actions, and a release on PyPI.
status: outline
---
## What this module will cover

- The src layout and `pyproject.toml`
- pytest fixtures and parametrize for the whole tool
- ruff for linting and formatting, mypy for types
- GitHub Actions: run the checks on every push
- Versioning, a changelog, and trusted publishing to PyPI

## Project

**Publish `tidy` (from P2)**: package it, add CI, and release it so anyone can run `uvx tidy ~/Downloads`.

References: [how to package a project](/python-reference/how-to-package-a-project), [pytest](/python-reference/pytest), [type hints](/python-reference/typing).
