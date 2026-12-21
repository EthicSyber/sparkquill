---
title: The most useful third-party libraries
group: Libraries
summary: A map of the packages Python developers reach for most, by job, with what each is for, how to install it, and a first line of code.
---
Install any of these into your project's environment with `uv add name` (or `python -m pip install name` inside an active venv). See [modules, packages and venvs](/python-reference/modules-packages-and-venv).

## Web, APIs and the network

| Package | For | First line |
|---|---|---|
| [`requests`](/python-reference/requests-and-httpx) | simple, synchronous HTTP | `requests.get(url, timeout=10).json()` |
| [`httpx`](/python-reference/requests-and-httpx) | HTTP with async and HTTP/2 | `httpx.get(url)` / `httpx.AsyncClient()` |
| [`fastapi`](/python-reference/fastapi) | typed REST APIs with automatic docs | `@app.get("/items/{id}")` |
| `flask` | small web apps and APIs | `@app.route("/")` |
| `django` | full web framework with admin, ORM, auth | `django-admin startproject site` |
| `beautifulsoup4` (`bs4`) | parse HTML | `BeautifulSoup(html, "html.parser").select("a")` |
| `playwright` | drive a real browser: scraping JS sites, end-to-end tests | `page.goto(url)` |
| `paramiko` / `fabric` | SSH automation | `client.exec_command("uptime")` |
| `scapy` | craft and sniff packets (security labs) | `sr1(IP(dst=host)/ICMP())` |

## Data and science

| Package | For | First line |
|---|---|---|
| [`pandas`](/python-reference/pandas) | tables: load, clean, group, join, export | `pd.read_csv("sales.csv")` |
| `polars` | fast DataFrames for large data | `pl.read_csv("big.csv")` |
| `numpy` | fast arrays and maths | `np.array([1, 2, 3]).mean()` |
| `matplotlib` / `seaborn` / `plotly` | charts | `plt.plot(x, y); plt.show()` |
| `openpyxl` | read and write Excel files | `load_workbook("book.xlsx")` |
| `scikit-learn` | classic machine learning | `LinearRegression().fit(X, y)` |
| `jupyterlab` | notebooks for exploring | `jupyter lab` |

## Command-line tools and terminal UI

| Package | For | First line |
|---|---|---|
| `typer` | CLIs from type hints | `typer.run(main)` |
| `click` | composable CLIs (typer is built on it) | `@click.command()` |
| `rich` | colour, tables, progress bars, pretty tracebacks | `rich.print("[bold red]alert[/]")` |
| `textual` | full terminal apps | `class App(App): ...` |
| `python-dotenv` | load settings from `.env` | `load_dotenv()` |

## Data modelling and storage

| Package | For | First line |
|---|---|---|
| `pydantic` | validate and parse data with type hints | `User.model_validate(json_data)` |
| `sqlalchemy` | SQL toolkit and ORM | `select(User).where(User.id == 1)` |
| `sqlmodel` | SQLAlchemy + Pydantic, made for FastAPI | `class Hero(SQLModel, table=True)` |
| `alembic` | database migrations | `alembic revision --autogenerate` |
| `redis` | Redis client | `r.set("k", "v")` |

## Quality and tooling

| Package | For | First line |
|---|---|---|
| [`pytest`](/python-reference/pytest) | testing | `def test_x(): assert f() == 1` |
| `ruff` | linter and formatter (replaces flake8, isort, black) | `ruff check . && ruff format .` |
| `mypy` / `pyright` / `ty` | type checking | `mypy src` |
| `uv` | packages, venvs and Python versions | `uv add requests` |
| `pre-commit` | run checks before every commit | `pre-commit install` |
| `hypothesis` | property-based testing | `@given(st.integers())` |

## Automation and files

| Package | For | First line |
|---|---|---|
| `pillow` (`PIL`) | open, resize, convert images | `Image.open("a.png").resize((200, 200))` |
| `pypdf` | read, merge and split PDFs | `PdfReader("a.pdf").pages` |
| `python-docx` | Word documents | `Document().add_paragraph("hi")` |
| `watchdog` | react to file changes | `Observer().schedule(handler, path)` |
| `schedule` / `apscheduler` | run jobs on a timer | `schedule.every().day.at("08:00").do(job)` |
| `pyyaml` | YAML files | `yaml.safe_load(text)` |

> [!WARNING]
> Install only packages you mean to. Typo-squatted names (`reqeusts`, `python-dateutils`) are a real malware route. Check the name and the project page on pypi.org, pin versions in a lock file (`uv.lock` or `requirements.txt`), and use `yaml.safe_load`, never `yaml.load`, on untrusted input.

## Three quick tastes

```python
# rich: a table in the terminal
from rich.console import Console
from rich.table import Table

table = Table(title="Disk usage")
table.add_column("Folder"); table.add_column("Size", justify="right")
table.add_row("Downloads", "4.2 GB"); table.add_row("Photos", "38.0 GB")
Console().print(table)
```

```python
# typer: a CLI from a function signature
import typer

def main(name: str, times: int = 1, shout: bool = False):
    for _ in range(times):
        print(name.upper() if shout else name)

if __name__ == "__main__":
    typer.run(main)        # python hello.py Ada --times 2 --shout
```

```python
# pydantic: validate untrusted input
from pydantic import BaseModel, Field, ValidationError

class Signup(BaseModel):
    email: str
    age: int = Field(ge=13)

try:
    Signup.model_validate({"email": "a@b.co", "age": "9"})
except ValidationError as e:
    print(e.errors()[0]["msg"])     # Input should be greater than or equal to 13
```
