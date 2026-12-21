---
title: FastAPI
group: Libraries
summary: Building a typed REST API with path and query parameters, Pydantic request bodies, status codes, errors, dependencies, automatic docs, and tests.
---
```bash
uv add "fastapi[standard]"
uv run fastapi dev main.py      # auto-reload; docs at http://127.0.0.1:8000/docs
```

## A small API

```python
# main.py
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

app = FastAPI(title="Tasks API")

class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    priority: int = Field(default=3, ge=1, le=5)

class Task(TaskIn):
    id: int
    done: bool = False

tasks: dict[int, Task] = {}

@app.get("/tasks")
def list_tasks(done: bool | None = None, limit: int = 50) -> list[Task]:   # query params
    items = [t for t in tasks.values() if done is None or t.done == done]
    return items[:limit]

@app.get("/tasks/{task_id}")
def get_task(task_id: int) -> Task:                                         # path param
    if task_id not in tasks:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="task not found")
    return tasks[task_id]

@app.post("/tasks", status_code=status.HTTP_201_CREATED)
def create_task(body: TaskIn) -> Task:                                      # JSON body
    task = Task(id=len(tasks) + 1, **body.model_dump())
    tasks[task.id] = task
    return task

@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int) -> None:
    tasks.pop(task_id, None)
```

FastAPI reads your type hints to:

- parse and **validate** inputs (a bad body returns `422` with details, automatically),
- convert the return value to JSON,
- generate interactive docs at `/docs` and an OpenAPI schema at `/openapi.json`.

## Where parameters come from

| Declared as | Comes from |
|---|---|
| name in the path `{task_id}` | the URL path |
| simple type not in the path | the query string `?done=true` |
| a Pydantic model | the JSON body |
| `Header()`, `Cookie()`, `Form()`, `UploadFile` | headers, cookies, forms, uploads |

## Dependencies

```python
from typing import Annotated
from fastapi import Depends, Header

def require_key(x_api_key: Annotated[str, Header()]) -> str:
    if x_api_key != "secret-from-env":
        raise HTTPException(401, "bad key")
    return x_api_key

@app.post("/admin/reset")
def reset(_: Annotated[str, Depends(require_key)]):
    tasks.clear()
    return {"ok": True}
```

Dependencies are how you share database sessions, current users and settings across endpoints. A dependency with `yield` gets cleanup after the response.

> [!TIP]
> Three things you get for free: `Depends` hands each endpoint the objects it needs (dependency injection), Pydantic models validate request bodies before your code runs, and `/docs` serves interactive Swagger UI for every endpoint.

## async or not?

Use `async def` endpoints when you `await` async libraries (httpx, async database drivers). Use plain `def` when you call blocking code; FastAPI runs those in a thread pool so they don't stall the server.

## Testing

```python
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_create_and_get():
    r = client.post("/tasks", json={"title": "write tests"})
    assert r.status_code == 201
    task_id = r.json()["id"]
    assert client.get(f"/tasks/{task_id}").json()["title"] == "write tests"

def test_validation():
    assert client.post("/tasks", json={"title": ""}).status_code == 422
```

## Run in production

```bash
uv run fastapi run main.py --port 8000          # no reload, binds 0.0.0.0
```

Put it behind a reverse proxy (or a platform like Fly.io, Render, or a container). Keep secrets in environment variables, and add a real database (SQLModel or SQLAlchemy) instead of an in-memory dict.
