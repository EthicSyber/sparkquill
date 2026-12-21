---
title: pytest
group: Libraries
summary: Writing and running tests with plain assert, fixtures, parametrize, tmp_path, monkeypatch, checking exceptions, and coverage.
---
```bash
uv add --dev pytest pytest-cov
uv run pytest            # finds tests/test_*.py and runs every test_* function
uv run pytest -q         # quiet
uv run pytest -x         # stop at the first failure
uv run pytest -k parse   # only tests with "parse" in the name
uv run pytest --lf       # rerun the last failures
```

## A test is a function with assert

```python
# src/money.py
def to_cents(text: str) -> int:
    whole, _, frac = text.strip().lstrip("$").partition(".")
    return int(whole or 0) * 100 + int((frac + "00")[:2])

# tests/test_money.py
from money import to_cents

def test_whole_dollars():
    assert to_cents("$5") == 500

def test_cents():
    assert to_cents("3.07") == 307
```

When an assert fails, pytest shows both sides of the comparison. No `assertEqual` needed.

## Parametrize: many cases, one test

```python
import pytest

@pytest.mark.parametrize("text, expected", [
    ("5", 500),
    ("$1.5", 150),
    (" 0.99 ", 99),
    (".25", 25),
])
def test_to_cents(text, expected):
    assert to_cents(text) == expected
```

## Expecting errors

```python
def test_rejects_words():
    with pytest.raises(ValueError, match="invalid literal"):
        to_cents("five")
```

## Fixtures: shared setup

```python
import pytest, sqlite3

@pytest.fixture
def db():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE t (x INTEGER)")
    yield con                  # the test runs here
    con.close()                # teardown

def test_insert(db):           # ask for a fixture by naming it
    db.execute("INSERT INTO t VALUES (1)")
    assert db.execute("SELECT COUNT(*) FROM t").fetchone()[0] == 1
```

Put fixtures used by many files in `tests/conftest.py`.

## Built-in fixtures

| Fixture | Gives |
|---|---|
| `tmp_path` | a fresh temporary folder (`Path`) per test |
| `monkeypatch` | set env vars, attributes, `cwd`, undone after the test |
| `capsys` | captured stdout/stderr: `capsys.readouterr().out` |
| `caplog` | captured log records |

```python
def test_writes_report(tmp_path):
    out = tmp_path / "report.txt"
    out.write_text("ok", encoding="utf-8")
    assert out.read_text(encoding="utf-8") == "ok"

def test_reads_env(monkeypatch):
    monkeypatch.setenv("APP_MODE", "test")
    assert os.environ["APP_MODE"] == "test"

def test_prints(capsys):
    print("hello")
    assert capsys.readouterr().out == "hello\n"
```

## Approximate numbers

```python
assert 0.1 + 0.2 == pytest.approx(0.3)
```

## Configuration in pyproject.toml

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]          # so `from money import ...` works without installing
addopts = "-q"
```

## Coverage

```bash
uv run pytest --cov=src --cov-report=term-missing
```

> [!TIP]
> Test behaviour, not implementation: call the public function and check what comes out. Write a failing test for each bug before fixing it, and it can never come back unnoticed.
