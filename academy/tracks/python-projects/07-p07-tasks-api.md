---
title: "P7: Tasks REST API"
group: "Part 3: Building services"
summary: A typed REST API with FastAPI and Pydantic, backed by SQLite, with validation, error handling, automatic docs and tests.
decks: [python, http-status-codes]
labs: [python-data-drills]
---
## What you'll build

A Tasks API that any front end, script or phone app can use:

```text
POST   /tasks              create a task                 201 Created
GET    /tasks?done=false   list, filter, search, page    200 OK
GET    /tasks/{id}         one task                      200 / 404
PATCH  /tasks/{id}         change some fields            200 / 404 / 422
DELETE /tasks/{id}         delete                        204 / 404
GET    /health             is it up?                     200
```

FastAPI generates interactive documentation at `/docs` from your code, data lives in SQLite, writes need an API key, and a test suite checks every endpoint in under a second.

## What you'll learn

- REST in practice: resources, methods, status codes
- FastAPI routes with path and query parameters and JSON bodies
- Pydantic models for input, output and partial updates
- Dependencies: a database connection per request, settings, an API key
- Errors as clear JSON with the right status code
- Testing with `TestClient` and dependency overrides

## REST in one table

A **resource** is a noun with a URL (`/tasks`, `/tasks/7`). The HTTP **method** is the verb:

| Method | Meaning | Safe to repeat? | Typical success |
|---|---|---|---|
| `GET` | read | yes | `200 OK` |
| `POST` | create (the server picks the id) | no | `201 Created` + `Location` header |
| `PUT` | replace entirely | yes | `200 OK` |
| `PATCH` | change some fields | usually | `200 OK` |
| `DELETE` | remove | yes | `204 No Content` |

And the errors clients need to tell apart: `400`/`422` (your input is wrong), `401` (who are you?), `403` (you can't), `404` (no such thing), `409` (conflicts with current state), `500` (our bug). The [HTTP status codes deck](/decks/http-status-codes) drills them.

## Step 1: models

```python
from datetime import datetime
from pydantic import BaseModel, Field

class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    notes: str = Field(default="", max_length=2000)
    priority: int = Field(default=3, ge=1, le=5)
    due: datetime | None = None

class TaskPatch(BaseModel):            # every field optional: send only what changes
    title: str | None = Field(default=None, min_length=1, max_length=200)
    notes: str | None = Field(default=None, max_length=2000)
    priority: int | None = Field(default=None, ge=1, le=5)
    due: datetime | None = None
    done: bool | None = None

class Task(TaskIn):
    id: int
    done: bool
    created: datetime
```

Separate **input** and **output** models are a habit worth keeping: clients can't set `id` or `created`, and you can add internal columns without leaking them. For `PATCH`, `patch.model_dump(exclude_unset=True)` gives only the fields the client actually sent, so "not sent" and "set to null" are different.

> [!NOTE]
> The model is the contract for the request body. `Field(ge=1, le=5)` means "a number from 1 to 5", and when a request breaks the rules FastAPI answers `422 Unprocessable Content` with a JSON list of what was wrong, before your function runs.

## Step 2: a database connection per request

FastAPI **dependencies** are functions whose results are passed into your endpoints. With `yield`, code after the `yield` runs once the response is sent: perfect for closing a connection.

```python
import sqlite3
from typing import Annotated
from fastapi import Depends

def get_db(settings: Annotated[Settings, Depends(get_settings)]):
    con = sqlite3.connect(settings.db_path)
    con.row_factory = sqlite3.Row
    try:
        yield con
    finally:
        con.close()

Db = Annotated[sqlite3.Connection, Depends(get_db)]

@app.get("/tasks/{task_id}")
def get_task(task_id: int, db: Db) -> Task:
    ...
```

`Annotated[..., Depends(...)]` gives the dependency a reusable name, `Db`. Endpoints that use plain `def` (not `async def`) run in a thread pool, which is right for blocking libraries like `sqlite3`.

## Step 3: errors

```python
from fastapi import HTTPException, status

row = db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
if row is None:
    raise HTTPException(status.HTTP_404_NOT_FOUND, detail=f"task {task_id} not found")
```

FastAPI answers `{"detail": "task 7 not found"}` with status 404. Invalid input never reaches your code: FastAPI returns `422` with a list saying exactly which field failed and why.

## Step 4: an API key for writes

```python
import secrets
from fastapi import Header

def require_key(settings: SettingsDep, x_api_key: Annotated[str | None, Header()] = None) -> None:
    if not settings.api_key:
        return                                   # no key configured: open (local development)
    if x_api_key is None or not secrets.compare_digest(x_api_key, settings.api_key):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing or wrong X-API-Key header")
```

`secrets.compare_digest` takes the same time whether the first or the last character is wrong, so attackers can't guess the key one character at a time from response timings. A single shared key is fine for a personal API; multi-user apps need real authentication, such as OAuth2 with JWTs (FastAPI's security docs walk through it).

## Step 5: tests with overrides

`TestClient` calls your app in-process, no server needed. `app.dependency_overrides` swaps a dependency, here the settings, so each test gets a fresh temporary database:

```python
from fastapi.testclient import TestClient

def test_create(tmp_path):
    app.dependency_overrides[get_settings] = lambda: Settings(db_path=tmp_path / "t.db", api_key="k")
    client = TestClient(app)
    r = client.post("/tasks", json={"title": "write tests"}, headers={"X-API-Key": "k"})
    assert r.status_code == 201
```

## Practice

**1.** Which status code and body should `PATCH /tasks/7` return when task 7 exists but the body is `{"priority": 9}`?

:::answer
`422 Unprocessable Content`, with FastAPI's validation detail saying `priority` must be less than or equal to 5. The task isn't changed. (Validation runs before your code, so it doesn't matter that the task exists.)
:::

**2.** Write the SQL and parameters for `GET /tasks?q=milk&done=false`, searching title and notes.

:::solution
```python
sql, params = "SELECT * FROM tasks WHERE 1=1", []
if done is not None:
    sql += " AND done = ?"
    params.append(int(done))
if q:
    sql += " AND (title LIKE ? OR notes LIKE ?)"
    params += [f"%{q}%", f"%{q}%"]
```
:::

## Project solution

> [!PROJECT]
> Build `tasks_api.py`:
> 1. Settings from environment variables: `TASKS_DB` (default `tasks.db`) and `TASKS_API_KEY` (optional).
> 2. The six endpoints above, with filters `done`, `priority`, `q`, and paging with `limit` (1–100, default 20) and `offset`; results ordered by `done`, then `priority`, then `due`.
> 3. `POST`, `PATCH` and `DELETE` require the `X-API-Key` header when a key is set.
> 4. `404` for unknown ids, `422` for invalid input, `201` with a `Location` header on create.
> 5. A pytest suite using `TestClient` with a temporary database.

:::hint
Create the table from `get_db` with `CREATE TABLE IF NOT EXISTS`, once per database path (keep a set of paths you've initialised). Then every test's fresh temporary database gets its table automatically, without restarting the app.
:::

:::solution Project solution
```python
"""Tasks API: FastAPI + SQLite."""
import os
import secrets
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Response, status
from pydantic import BaseModel, Field

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    id       INTEGER PRIMARY KEY,
    title    TEXT    NOT NULL,
    notes    TEXT    NOT NULL DEFAULT '',
    priority INTEGER NOT NULL CHECK (priority BETWEEN 1 AND 5),
    due      TEXT,
    done     INTEGER NOT NULL DEFAULT 0,
    created  TEXT    NOT NULL
)"""


@dataclass(frozen=True)
class Settings:
    db_path: Path
    api_key: str | None


def get_settings() -> Settings:
    return Settings(Path(os.environ.get("TASKS_DB", "tasks.db")), os.environ.get("TASKS_API_KEY") or None)


SettingsDep = Annotated[Settings, Depends(get_settings)]
_initialised: set[Path] = set()


def get_db(settings: SettingsDep):
    con = sqlite3.connect(settings.db_path, check_same_thread=False)
    con.row_factory = sqlite3.Row
    if settings.db_path not in _initialised:
        con.execute(SCHEMA)
        _initialised.add(settings.db_path)
    try:
        yield con
    finally:
        con.close()


Db = Annotated[sqlite3.Connection, Depends(get_db)]


def require_key(settings: SettingsDep, x_api_key: Annotated[str | None, Header()] = None) -> None:
    if not settings.api_key:
        return
    if x_api_key is None or not secrets.compare_digest(x_api_key, settings.api_key):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing or wrong X-API-Key header")


class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    notes: str = Field(default="", max_length=2000)
    priority: int = Field(default=3, ge=1, le=5)
    due: datetime | None = None


class TaskPatch(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    notes: str | None = Field(default=None, max_length=2000)
    priority: int | None = Field(default=None, ge=1, le=5)
    due: datetime | None = None
    done: bool | None = None


class Task(TaskIn):
    id: int
    done: bool
    created: datetime


class TaskPage(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[Task]


def to_task(row: sqlite3.Row) -> Task:
    return Task(id=row["id"], title=row["title"], notes=row["notes"], priority=row["priority"],
                due=row["due"], done=bool(row["done"]), created=row["created"])


def find(db: sqlite3.Connection, task_id: int) -> sqlite3.Row:
    row = db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"task {task_id} not found")
    return row


app = FastAPI(title="Tasks API", version="1.0.0")
WriteAccess = [Depends(require_key)]


@app.get("/health")
def health(db: Db) -> dict:
    db.execute("SELECT 1")
    return {"status": "ok"}


@app.get("/tasks")
def list_tasks(db: Db, done: bool | None = None, priority: Annotated[int | None, Query(ge=1, le=5)] = None,
               q: Annotated[str | None, Query(max_length=100)] = None,
               limit: Annotated[int, Query(ge=1, le=100)] = 20, offset: Annotated[int, Query(ge=0)] = 0) -> TaskPage:
    where, params = " WHERE 1=1", []
    if done is not None:
        where += " AND done = ?"
        params.append(int(done))
    if priority is not None:
        where += " AND priority = ?"
        params.append(priority)
    if q:
        where += " AND (title LIKE ? OR notes LIKE ?)"
        params += [f"%{q}%", f"%{q}%"]
    total = db.execute("SELECT COUNT(*) FROM tasks" + where, params).fetchone()[0]
    rows = db.execute("SELECT * FROM tasks" + where + " ORDER BY done, priority, due IS NULL, due, id LIMIT ? OFFSET ?",
                      [*params, limit, offset]).fetchall()
    return TaskPage(total=total, limit=limit, offset=offset, items=[to_task(r) for r in rows])


@app.get("/tasks/{task_id}")
def get_task(task_id: int, db: Db) -> Task:
    return to_task(find(db, task_id))


@app.post("/tasks", status_code=status.HTTP_201_CREATED, dependencies=WriteAccess)
def create_task(body: TaskIn, db: Db, response: Response) -> Task:
    with db:
        cur = db.execute(
            "INSERT INTO tasks (title, notes, priority, due, created) VALUES (?, ?, ?, ?, ?)",
            (body.title.strip(), body.notes, body.priority, body.due.isoformat() if body.due else None,
             datetime.now(timezone.utc).isoformat(timespec="seconds")),
        )
    response.headers["Location"] = f"/tasks/{cur.lastrowid}"
    return to_task(find(db, cur.lastrowid))


@app.patch("/tasks/{task_id}", dependencies=WriteAccess)
def update_task(task_id: int, patch: TaskPatch, db: Db) -> Task:
    find(db, task_id)
    changes = patch.model_dump(exclude_unset=True)
    if "due" in changes and changes["due"] is not None:
        changes["due"] = changes["due"].isoformat()
    if "done" in changes:
        changes["done"] = int(bool(changes["done"]))
    if changes:
        if any(changes.get(k) is None for k in ("title", "notes", "priority", "done") if k in changes):
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "only 'due' can be set to null")
        columns = ", ".join(f"{name} = ?" for name in changes)      # names come from the model, not the client
        with db:
            db.execute(f"UPDATE tasks SET {columns} WHERE id = ?", [*changes.values(), task_id])
    return to_task(find(db, task_id))


@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=WriteAccess)
def delete_task(task_id: int, db: Db) -> None:
    with db:
        if db.execute("DELETE FROM tasks WHERE id = ?", (task_id,)).rowcount == 0:
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"task {task_id} not found")
```

`test_tasks_api.py`:

```python
import pytest
from fastapi.testclient import TestClient

from tasks_api import Settings, app, get_settings

KEY = {"X-API-Key": "test-key"}


@pytest.fixture
def client(tmp_path):
    app.dependency_overrides[get_settings] = lambda: Settings(tmp_path / "tasks.db", "test-key")
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def add(client, **fields):
    r = client.post("/tasks", json={"title": "task", **fields}, headers=KEY)
    assert r.status_code == 201, r.text
    return r


def test_create_and_get(client):
    r = add(client, title="Buy milk", priority=2)
    assert r.headers["location"] == f"/tasks/{r.json()['id']}"
    task = client.get(r.headers["location"]).json()
    assert task["title"] == "Buy milk" and task["priority"] == 2 and task["done"] is False


def test_validation(client):
    r = client.post("/tasks", json={"title": "", "priority": 9}, headers=KEY)
    assert r.status_code == 422
    assert {e["loc"][-1] for e in r.json()["detail"]} == {"title", "priority"}


def test_api_key_required_for_writes(client):
    assert client.post("/tasks", json={"title": "x"}).status_code == 401
    assert client.post("/tasks", json={"title": "x"}, headers={"X-API-Key": "nope"}).status_code == 401
    assert client.get("/tasks").status_code == 200          # reads stay open


def test_filter_search_order_and_paging(client):
    add(client, title="low", priority=5)
    add(client, title="urgent milk", priority=1)
    done = add(client, title="old", priority=1).json()["id"]
    client.patch(f"/tasks/{done}", json={"done": True}, headers=KEY)
    page = client.get("/tasks", params={"limit": 2}).json()
    assert page["total"] == 3 and [t["title"] for t in page["items"]] == ["urgent milk", "low"]
    assert [t["title"] for t in client.get("/tasks", params={"done": True}).json()["items"]] == ["old"]
    assert client.get("/tasks", params={"q": "milk"}).json()["total"] == 1
    assert client.get("/tasks", params={"limit": 0}).status_code == 422


def test_patch_only_changes_what_was_sent(client):
    task_id = add(client, title="draft", notes="keep me").json()["id"]
    r = client.patch(f"/tasks/{task_id}", json={"title": "final"}, headers=KEY)
    assert r.json()["title"] == "final" and r.json()["notes"] == "keep me"
    assert client.patch(f"/tasks/{task_id}", json={"title": None}, headers=KEY).status_code == 422


def test_not_found_and_delete(client):
    assert client.get("/tasks/999").status_code == 404
    task_id = add(client).json()["id"]
    assert client.delete(f"/tasks/{task_id}", headers=KEY).status_code == 204
    assert client.delete(f"/tasks/{task_id}", headers=KEY).status_code == 404
```

Run it:

```bash
uv add "fastapi[standard]"
uv add --dev pytest
uv run pytest
TASKS_API_KEY=change-me uv run fastapi dev tasks_api.py      # docs at http://127.0.0.1:8000/docs
curl -s -X POST localhost:8000/tasks -H 'X-API-Key: change-me' -H 'Content-Type: application/json' -d '{"title":"Ship P7","priority":1}'
```
:::

> [!CHALLENGE]
> Write a tiny front end for it: the [fetch and render how-to](/web-reference/how-to-fetch-and-render) is a good start (enable CORS with FastAPI's `CORSMiddleware`). Or swap `sqlite3` for SQLModel and compare how much code disappears.

## Quick reference

| Need | FastAPI |
|---|---|
| A route | `@app.get("/tasks/{task_id}")` |
| Query parameter with limits | `limit: Annotated[int, Query(ge=1, le=100)] = 20` |
| JSON body | a Pydantic model parameter |
| Status code | `@app.post(..., status_code=201)` |
| Error | `raise HTTPException(404, "not found")` |
| Shared resource per request | a `yield` dependency + `Annotated[T, Depends(fn)]` |
| Protect some routes | `dependencies=[Depends(require_key)]` |
| Only the sent fields | `model.model_dump(exclude_unset=True)` |
| Test | `TestClient(app)`, `app.dependency_overrides[dep] = fake` |

## Self-check

**Q1.** Why have separate `TaskIn`, `TaskPatch` and `Task` models?

:::answer
They describe different things: what a client may send to create a task, what it may change (everything optional), and what the API returns (including server-set fields like `id` and `created`). One model for all three would let clients set fields they shouldn't, or force them to send fields they don't want to change.
:::

**Q2.** The `UPDATE` statement is built with an f-string. Why is that safe here?

:::answer
Only the **column names** are interpolated, and they come from the Pydantic model's field names, never from the client's raw input (unknown keys are ignored by the model). The **values** still go through `?` placeholders.
:::

**Q3.** Why use `secrets.compare_digest` for the API key?

:::answer
A normal `==` can stop at the first differing character, so response times leak how much of a guess was right. `compare_digest` takes constant time, closing that timing side channel.
:::
