---
title: How to package and publish a project
group: How to
summary: The src layout, pyproject.toml metadata, building a wheel, testing the install, versioning, and publishing to PyPI with trusted publishing.
---
## 1. Use the src layout

```text
tidyfiles/
├── pyproject.toml
├── README.md
├── LICENSE
├── src/tidyfiles/
│   ├── __init__.py        # __version__ = "0.1.0"
│   └── cli.py
└── tests/
```

The `src/` folder stops tests from accidentally importing your local folder instead of the installed package.

## 2. Describe it in pyproject.toml

```toml
[project]
name = "tidyfiles"
version = "0.1.0"
description = "Sort a messy folder into tidy subfolders."
readme = "README.md"
license = "MIT"
authors = [{ name = "Your Name" }]
requires-python = ">=3.11"
dependencies = []
classifiers = ["Programming Language :: Python :: 3", "Operating System :: OS Independent"]

[project.urls]
Homepage = "https://github.com/you/tidyfiles"

[project.scripts]
tidyfiles = "tidyfiles.cli:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

## 3. Build and check

```bash
uv build                         # creates dist/tidyfiles-0.1.0.tar.gz and .whl
uv venv /tmp/try && uv pip install --python /tmp/try dist/*.whl
/tmp/try/bin/tidyfiles --help    # does the installed command work?
```

## 4. Version numbers

Use **semantic versioning**: `MAJOR.MINOR.PATCH`. Bump PATCH for fixes, MINOR for new features, MAJOR for breaking changes. Keep a `CHANGELOG.md`. A PyPI version can never be re-uploaded, so bump before every release.

## 5. Publish

First try **TestPyPI**, then the real thing:

```bash
uv publish --publish-url https://test.pypi.org/legacy/   # needs a TestPyPI token
uv publish                                               # PyPI
```

The safest way is **trusted publishing** from GitHub Actions: no tokens to leak. On pypi.org add a "pending publisher" for your repo and workflow, then:

```yaml
# .github/workflows/release.yml
on:
  push:
    tags: ["v*"]
jobs:
  publish:
    runs-on: ubuntu-latest
    environment: pypi
    permissions:
      id-token: write
    steps:
      - uses: actions/checkout@v7
      - uses: astral-sh/setup-uv@v7
      - run: uv build
      - run: uv publish
```

Push a tag (`git tag v0.1.0 && git push --tags`) and the release happens. SparkQuill itself is published exactly this way.

> [!TIP]
> Check the name is free on pypi.org first, and don't put secrets or large data files in the package: everything in `src/` ships to every user.
