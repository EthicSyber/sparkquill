---
title: "R8: A notes API"
group: "Part 3: Networked and shipped"
summary: Build a REST API for notes with axum and SQLite, and learn routing, handlers and extractors, shared state, running blocking database code from async, an error type that becomes HTTP responses, API-key middleware with a constant-time check, and fast tests that call the router directly.
---
## What you'll build

A small JSON API that stores notes in SQLite, the kind of backend a web page, a phone app or a script would talk to:

```text
$ NOTES_API_KEY=demo-key-0123456789abcdef cargo run --release
notes API on http://127.0.0.1:3000 (database notes.db)
```

```bash
K=demo-key-0123456789abcdef
curl -s -X POST localhost:3000/notes -H "x-api-key: $K" -H 'content-type: application/json' \
     -d '{"title":"Rust tip","body":"use ? for errors"}'
curl -s "localhost:3000/notes?search=rust"
```

```text
{"id":2,"title":"Rust tip","body":"use ? for errors","created":"2026-12-21T03:00:19Z"}
[{"id":2,"title":"Rust tip","body":"use ? for errors","created":"2026-12-21T03:00:19Z"}]
```

| Method and path | Does | Key needed |
|---|---|---|
| `GET /health` | `ok`, for monitoring (R6's `uptime` can check it) | no |
| `GET /notes?search=&page=&per_page=` | newest first, 20 per page, optional text search | no |
| `POST /notes` | create; `201 Created` with the note | yes |
| `GET /notes/{id}` | one note, or `404` | no |
| `PATCH /notes/{id}` | change the title and/or body | yes |
| `DELETE /notes/{id}` | `204 No Content`, or `404` | yes |

Errors are JSON with the right status: `{"error":"missing or wrong API key"}` with `401`, `{"error":"title must not be empty"}` with `422`. (The ASP.NET Core track builds the same kind of API in C# in [A8](/tracks/aspnet/a08-ef-core-basics), if you ever want to see it in another language.)

## What you'll learn

- **axum**: a `Router`, async handler functions, and extractors (`Path`, `Query`, `Json`, `State`)
- Shared application state, and why it's `Arc<Mutex<Connection>>`
- SQLite with **rusqlite**, run on `spawn_blocking` so it never stalls the server
- Parameterised SQL, and why it makes SQL injection impossible
- One error enum that turns into HTTP responses with `IntoResponse`
- Middleware that checks an API key in constant time
- Integration tests that call the router directly with `tower::ServiceExt::oneshot`
- Graceful shutdown on Ctrl+C

## Step 1: set up

```bash
cargo new notes-api
cd notes-api
cargo add axum
cargo add tokio -F rt-multi-thread,macros,net,signal
cargo add rusqlite -F bundled
cargo add serde -F derive
cargo add serde_json thiserror
cargo add --dev tower -F util
cargo add --dev http-body-util
```

rusqlite's `bundled` feature compiles SQLite into your program, so it doesn't depend on whatever version the system has.

## Step 2: handlers and extractors

An axum **handler** is an async function. Its arguments are **extractors**: each pulls one thing out of the request, and axum rejects the request with a 4xx status if it can't. Its return value is anything that implements `IntoResponse`.

```rust
use axum::extract::Path;
use axum::routing::get;
use axum::{Json, Router};
use serde_json::{Value, json};

async fn hello(Path(name): Path<String>) -> Json<Value> {
    Json(json!({ "hello": name }))
}

#[tokio::main]
async fn main() {
    let app = Router::new().route("/hello/{name}", get(hello));
    let listener = tokio::net::TcpListener::bind("127.0.0.1:3000").await.unwrap();
    axum::serve(listener, app).await.unwrap();
}
```

`curl localhost:3000/hello/ada` returns `{"hello":"ada"}`. axum 0.8 writes path parameters as `{name}` (older versions used `:name`).

| Extractor | Takes | Fails with |
|---|---|---|
| `Path<T>` | parts of the path, like `{id}` | `400` if `T` doesn't parse (`/notes/abc` for an `i64`) |
| `Query<T>` | the query string into a struct | `400` |
| `Json<T>` | the body, as JSON, into a struct | `415` without a JSON content type, `400` for bad JSON, `422` for a missing or wrong field |
| `State<S>` | the shared application state | (never) |

`Json<T>` must be the **last** argument: it consumes the body, and only one extractor can.

## Step 3: state and the database

Every request needs the database and the API key:

```rust
// src/lib.rs (excerpt)
#[derive(Clone)]
pub struct AppState {
    db: Arc<Mutex<Connection>>,
    api_key: Arc<str>,
}
```

axum clones the state for each request, so the fields are `Arc`s: cloning copies a pointer, not the data. A `rusqlite::Connection` isn't safe to use from two threads at once (it's `Send` but not `Sync`), so it sits behind a `Mutex`: one request uses it at a time. For a notes app that's plenty, SQLite is very fast for small queries; a busy service would use a connection pool (`r2d2`) or an async driver such as `sqlx`.

## Step 4: blocking code in an async server

SQLite calls **block** the thread until the disk answers. tokio runs many requests on a few threads, so a blocking call there stalls every other request on that thread. `spawn_blocking` moves the work to a separate pool meant for it:

```rust
// src/lib.rs (excerpt)
async fn with_db<T, F>(state: &AppState, f: F) -> Result<T, ApiError>
where
    T: Send + 'static,
    F: FnOnce(&Connection) -> Result<T, ApiError> + Send + 'static,
{
    let db = Arc::clone(&state.db);
    tokio::task::spawn_blocking(move || {
        let conn = db.lock().expect("a request panicked while holding the database");
        f(&conn)
    })
    .await
    .expect("database task panicked")
}
```

Every handler passes its database work as a closure. The bounds say what crossing threads requires: the closure and its result must be `Send` (safe to move to another thread) and `'static` (owning their data, not borrowing from the handler).

## Step 5: SQL without injection

```rust
// src/lib.rs (excerpt)
let pattern = format!("%{}%", q.search.unwrap_or_default());
let notes = with_db(&state, move |conn| {
    let mut stmt = conn.prepare(
        "SELECT id, title, body, created FROM notes
         WHERE title LIKE ?1 OR body LIKE ?1
         ORDER BY id DESC LIMIT ?2 OFFSET ?3",
    )?;
    let rows = stmt.query_map(params![pattern, per_page, offset], row_to_note)?;
    Ok(rows.collect::<rusqlite::Result<Vec<_>>>()?)
})
.await?;
```

`?1`, `?2` and `?3` are **parameters**: SQLite receives the SQL and the values separately, so a search for `' OR 1=1 --` is just text to look for, never SQL to run. Building SQL with `format!` and user input is how SQL injection happens; never do it, in any language. One of the tests sends exactly that search and expects zero results.

`collect::<rusqlite::Result<Vec<_>>>()` turns an iterator of `Result`s into one `Result` that fails on the first bad row: a handy trick whenever every item can fail.

## Step 6: errors as responses

```rust
// src/lib.rs (excerpt)
#[derive(Debug, thiserror::Error)]
pub enum ApiError {
    #[error("note not found")]
    NotFound,
    #[error("{0}")]
    Invalid(String),
    #[error("missing or wrong API key")]
    Unauthorized,
    #[error("internal error")]
    Internal(#[from] rusqlite::Error),
}

impl IntoResponse for ApiError {
    fn into_response(self) -> Response {
        let status = match &self {
            ApiError::NotFound => StatusCode::NOT_FOUND,
            ApiError::Invalid(_) => StatusCode::UNPROCESSABLE_ENTITY,
            ApiError::Unauthorized => StatusCode::UNAUTHORIZED,
            ApiError::Internal(e) => {
                eprintln!("database error: {e}");
                StatusCode::INTERNAL_SERVER_ERROR
            }
        };
        (status, Json(serde_json::json!({ "error": self.to_string() }))).into_response()
    }
}
```

Handlers return `Result<Json<Note>, ApiError>`, and `?` works on database calls thanks to `#[from]`. A database error is logged on the server but the client only sees "internal error": error details such as table names and SQL help attackers and don't help users.

## Step 7: the API key

Reads are public; anything that changes data needs an `X-Api-Key` header. A **middleware** runs before the handlers of the routes it wraps:

```rust
// src/lib.rs (excerpt)
async fn require_key(State(state): State<AppState>, req: Request, next: Next) -> Result<Response, ApiError> {
    let reads = matches!(req.method().as_str(), "GET" | "HEAD" | "OPTIONS");
    if !reads {
        let given = req.headers().get("x-api-key").map(|v| v.as_bytes()).unwrap_or_default();
        if !constant_time_eq(given, state.api_key.as_bytes()) {
            return Err(ApiError::Unauthorized);
        }
    }
    Ok(next.run(req).await)
}

fn constant_time_eq(a: &[u8], b: &[u8]) -> bool {
    a.len() == b.len() && a.iter().zip(b).fold(0u8, |acc, (x, y)| acc | (x ^ y)) == 0
}
```

Why not `given == key`? A normal comparison stops at the first different byte, so a wrong guess with a correct first character takes a few nanoseconds longer. Over many requests an attacker can measure that and recover the key byte by byte (a **timing attack**). The fold compares every byte whatever happens. The `subtle` crate provides the same, well reviewed, for production code.

`route_layer` attaches the middleware only to the `/notes` routes, so `/health` stays open and a request for an unknown path still gets `404` rather than `401`.

## Step 8: tests without a server

An axum `Router` is a tower `Service`: you can hand it a request and get a response back, with no port and no network. Each test builds the app on an **in-memory** SQLite database, so tests are fast and independent:

```rust
// tests/api.rs (excerpt)
fn test_app() -> Router {
    app(AppState::new(Connection::open_in_memory().unwrap(), KEY).unwrap())
}

let res = app.clone().oneshot(req).await.unwrap();   // tower::ServiceExt::oneshot
let bytes = res.into_body().collect().await.unwrap().to_bytes();
```

The four tests cover the full create, read, update and delete cycle; the key on every write method; validation errors; and search and paging, including the injection attempt.

## Step 9: run it for real

`main` reads its settings from environment variables, refuses to start without a key of at least 16 characters, and shuts down gracefully: when Ctrl+C arrives, axum stops accepting connections, finishes the requests in progress, then exits.

```bash
export NOTES_API_KEY=$(openssl rand -hex 32)
cargo run --release
```

> [!WARNING]
> An API key sent over plain HTTP can be read by anyone on the network path. Run the API behind HTTPS (a reverse proxy such as Caddy or nginx) before it leaves `127.0.0.1`, and never commit the key to git.

## Practice

**1.** A user searches for `100%`. What happens, and how do you make `%` and `_` match literally?

:::answer
In `LIKE`, `%` matches any run of characters and `_` any single character, so `100%` matches every note containing "100". Escape them: replace `\` with `\\`, `%` with `\%` and `_` with `\_` in the search text, and add `ESCAPE '\'` after each `LIKE` in the SQL.
:::

**2.** Add `GET /notes/count` that returns `{"count": 25}`. Where must the route go so `/notes/{id}` doesn't capture `count`?

:::hint
axum's router prefers a static segment over a parameter, so `/notes/count` and `/notes/{id}` can both exist in any order. The query is `SELECT COUNT(*) FROM notes`, read with `query_row(..., [], |r| r.get(0))`.
:::

**3.** Why is `api_key` an `Arc<str>` and not a `String`?

:::answer
The state is cloned for every request. Cloning a `String` copies the text (an allocation each time); cloning an `Arc<str>` only increments a counter. `Arc<str>` is also immutable, which is right for a key that never changes while the server runs.
:::

## Project solution

> [!PROJECT]
> Build the notes API:
> 1. the six routes in the table above, with notes stored in SQLite and JSON in and out;
> 2. titles are trimmed, required, and at most 200 characters; bodies at most 10,000; violations return `422` with a JSON message;
> 3. listing is newest first, with `search`, `page` and `per_page` (1 to 100), using parameterised SQL only;
> 4. writes need `X-Api-Key`, compared in constant time; errors never leak database details;
> 5. tests call the router with `oneshot` on an in-memory database and cover every route and error.

:::hint
Write `app()` in the library so tests and `main` build exactly the same router. Start with `/health` and one test, then add routes one at a time, each with its test.
:::

:::solution Project solution
`Cargo.toml` dependencies:

```toml
[dependencies]
axum = "0.8.9"
rusqlite = { version = "0.44.0", features = ["bundled"] }
serde = { version = "1.0.230", features = ["derive"] }
serde_json = "1.0.157"
thiserror = "2.0.21"
tokio = { version = "1.55.0", features = ["rt-multi-thread", "macros", "net", "signal"] }

[dev-dependencies]
http-body-util = "0.1.5"
tower = { version = "0.5.3", features = ["util"] }
```

`src/lib.rs`:

```rust
//! A small notes API: axum for HTTP, SQLite for storage.

use std::sync::{Arc, Mutex};

use axum::extract::{Path, Query, Request, State};
use axum::http::StatusCode;
use axum::middleware::{self, Next};
use axum::response::{IntoResponse, Response};
use axum::routing::get;
use axum::{Json, Router};
use rusqlite::{Connection, OptionalExtension, params};
use serde::{Deserialize, Serialize};

/// Shared by every request. Cloning is cheap: both fields are reference-counted.
#[derive(Clone)]
pub struct AppState {
    db: Arc<Mutex<Connection>>,
    api_key: Arc<str>,
}

impl AppState {
    /// Opens (or creates) the database and makes sure the table exists.
    pub fn new(conn: Connection, api_key: &str) -> rusqlite::Result<Self> {
        conn.execute_batch(
            "CREATE TABLE IF NOT EXISTS notes (
                 id INTEGER PRIMARY KEY,
                 title TEXT NOT NULL,
                 body TEXT NOT NULL DEFAULT '',
                 created TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
             );",
        )?;
        Ok(AppState {
            db: Arc::new(Mutex::new(conn)),
            api_key: api_key.into(),
        })
    }
}

#[derive(Debug, Serialize, Deserialize, PartialEq)]
pub struct Note {
    pub id: i64,
    pub title: String,
    pub body: String,
    pub created: String,
}

#[derive(Debug, Deserialize)]
pub struct NewNote {
    pub title: String,
    #[serde(default)]
    pub body: String,
}

#[derive(Debug, Deserialize)]
pub struct NoteChanges {
    pub title: Option<String>,
    pub body: Option<String>,
}

#[derive(Debug, Deserialize)]
pub struct ListQuery {
    pub search: Option<String>,
    pub page: Option<u32>,
    pub per_page: Option<u32>,
}

/// Every way a request can fail, each mapped to a status code.
#[derive(Debug, thiserror::Error)]
pub enum ApiError {
    #[error("note not found")]
    NotFound,
    #[error("{0}")]
    Invalid(String),
    #[error("missing or wrong API key")]
    Unauthorized,
    #[error("internal error")]
    Internal(#[from] rusqlite::Error),
}

impl IntoResponse for ApiError {
    fn into_response(self) -> Response {
        let status = match &self {
            ApiError::NotFound => StatusCode::NOT_FOUND,
            ApiError::Invalid(_) => StatusCode::UNPROCESSABLE_ENTITY,
            ApiError::Unauthorized => StatusCode::UNAUTHORIZED,
            ApiError::Internal(e) => {
                eprintln!("database error: {e}"); // log the detail, don't send it to the client
                StatusCode::INTERNAL_SERVER_ERROR
            }
        };
        (
            status,
            Json(serde_json::json!({ "error": self.to_string() })),
        )
            .into_response()
    }
}

/// Runs a database closure on tokio's blocking thread pool, so SQLite never stalls the async workers.
async fn with_db<T, F>(state: &AppState, f: F) -> Result<T, ApiError>
where
    T: Send + 'static,
    F: FnOnce(&Connection) -> Result<T, ApiError> + Send + 'static,
{
    let db = Arc::clone(&state.db);
    tokio::task::spawn_blocking(move || {
        let conn = db
            .lock()
            .expect("a request panicked while holding the database");
        f(&conn)
    })
    .await
    .expect("database task panicked")
}

fn check_title(title: &str) -> Result<String, ApiError> {
    let t = title.trim();
    match t.chars().count() {
        0 => Err(ApiError::Invalid("title must not be empty".into())),
        n if n > 200 => Err(ApiError::Invalid(
            "title must be at most 200 characters".into(),
        )),
        _ => Ok(t.to_string()),
    }
}

fn check_body(body: &str) -> Result<(), ApiError> {
    if body.chars().count() > 10_000 {
        return Err(ApiError::Invalid(
            "body must be at most 10000 characters".into(),
        ));
    }
    Ok(())
}

fn row_to_note(row: &rusqlite::Row) -> rusqlite::Result<Note> {
    Ok(Note {
        id: row.get(0)?,
        title: row.get(1)?,
        body: row.get(2)?,
        created: row.get(3)?,
    })
}

fn get_note(conn: &Connection, id: i64) -> Result<Note, ApiError> {
    conn.query_row(
        "SELECT id, title, body, created FROM notes WHERE id = ?1",
        [id],
        row_to_note,
    )
    .optional()?
    .ok_or(ApiError::NotFound)
}

async fn health() -> &'static str {
    "ok"
}

async fn list_notes(
    State(state): State<AppState>,
    Query(q): Query<ListQuery>,
) -> Result<Json<Vec<Note>>, ApiError> {
    let page = q.page.unwrap_or(1).max(1);
    let per_page = q.per_page.unwrap_or(20).clamp(1, 100);
    let offset = (page - 1) * per_page;
    // The search text is a bound parameter, never pasted into the SQL: no injection possible.
    let pattern = format!("%{}%", q.search.unwrap_or_default());
    let notes = with_db(&state, move |conn| {
        let mut stmt = conn.prepare(
            "SELECT id, title, body, created FROM notes
             WHERE title LIKE ?1 OR body LIKE ?1
             ORDER BY id DESC LIMIT ?2 OFFSET ?3",
        )?;
        let rows = stmt.query_map(params![pattern, per_page, offset], row_to_note)?;
        Ok(rows.collect::<rusqlite::Result<Vec<_>>>()?)
    })
    .await?;
    Ok(Json(notes))
}

async fn create_note(
    State(state): State<AppState>,
    Json(new): Json<NewNote>,
) -> Result<(StatusCode, Json<Note>), ApiError> {
    let title = check_title(&new.title)?;
    check_body(&new.body)?;
    let note = with_db(&state, move |conn| {
        conn.execute(
            "INSERT INTO notes (title, body) VALUES (?1, ?2)",
            params![title, new.body],
        )?;
        get_note(conn, conn.last_insert_rowid())
    })
    .await?;
    Ok((StatusCode::CREATED, Json(note)))
}

async fn read_note(
    State(state): State<AppState>,
    Path(id): Path<i64>,
) -> Result<Json<Note>, ApiError> {
    Ok(Json(with_db(&state, move |conn| get_note(conn, id)).await?))
}

async fn update_note(
    State(state): State<AppState>,
    Path(id): Path<i64>,
    Json(changes): Json<NoteChanges>,
) -> Result<Json<Note>, ApiError> {
    let title = changes.title.as_deref().map(check_title).transpose()?;
    if let Some(body) = &changes.body {
        check_body(body)?;
    }
    let note = with_db(&state, move |conn| {
        let current = get_note(conn, id)?;
        conn.execute(
            "UPDATE notes SET title = ?1, body = ?2 WHERE id = ?3",
            params![
                title.unwrap_or(current.title),
                changes.body.unwrap_or(current.body),
                id
            ],
        )?;
        get_note(conn, id)
    })
    .await?;
    Ok(Json(note))
}

async fn delete_note(
    State(state): State<AppState>,
    Path(id): Path<i64>,
) -> Result<StatusCode, ApiError> {
    let deleted = with_db(&state, move |conn| {
        Ok(conn.execute("DELETE FROM notes WHERE id = ?1", [id])?)
    })
    .await?;
    if deleted == 0 {
        Err(ApiError::NotFound)
    } else {
        Ok(StatusCode::NO_CONTENT)
    }
}

/// Compares in time that depends only on the length, so response timing can't reveal
/// how many leading characters of a guess were right.
fn constant_time_eq(a: &[u8], b: &[u8]) -> bool {
    a.len() == b.len() && a.iter().zip(b).fold(0u8, |acc, (x, y)| acc | (x ^ y)) == 0
}

/// Middleware: every request that changes data needs the right `X-Api-Key`.
async fn require_key(
    State(state): State<AppState>,
    req: Request,
    next: Next,
) -> Result<Response, ApiError> {
    let reads = matches!(req.method().as_str(), "GET" | "HEAD" | "OPTIONS");
    if !reads {
        let given = req
            .headers()
            .get("x-api-key")
            .map(|v| v.as_bytes())
            .unwrap_or_default();
        if !constant_time_eq(given, state.api_key.as_bytes()) {
            return Err(ApiError::Unauthorized);
        }
    }
    Ok(next.run(req).await)
}

/// The whole application, ready to serve or to test.
pub fn app(state: AppState) -> Router {
    let notes = Router::new()
        .route("/notes", get(list_notes).post(create_note))
        .route(
            "/notes/{id}",
            get(read_note).patch(update_note).delete(delete_note),
        )
        .route_layer(middleware::from_fn_with_state(state.clone(), require_key));
    Router::new()
        .route("/health", get(health))
        .merge(notes)
        .with_state(state)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn constant_time_eq_works() {
        assert!(constant_time_eq(b"secret", b"secret"));
        assert!(!constant_time_eq(b"secret", b"secreT"));
        assert!(!constant_time_eq(b"secret", b"secret!"));
        assert!(!constant_time_eq(b"", b"secret"));
    }

    #[test]
    fn titles_are_trimmed_and_limited() {
        assert_eq!(check_title("  hello ").unwrap(), "hello");
        assert!(check_title("   ").is_err());
        assert!(check_title(&"x".repeat(201)).is_err());
        assert!(check_title(&"é".repeat(200)).is_ok()); // characters, not bytes
    }
}
```

`src/main.rs`:

```rust
use std::env;

use notes_api::{AppState, app};
use rusqlite::Connection;

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let Ok(api_key) = env::var("NOTES_API_KEY") else {
        return Err(
            "set NOTES_API_KEY to a long random value (for example: openssl rand -hex 32)".into(),
        );
    };
    if api_key.len() < 16 {
        return Err("NOTES_API_KEY must be at least 16 characters".into());
    }
    let db_path = env::var("NOTES_DB").unwrap_or_else(|_| "notes.db".into());
    let addr = env::var("NOTES_ADDR").unwrap_or_else(|_| "127.0.0.1:3000".into());

    let state = AppState::new(Connection::open(&db_path)?, &api_key)?;
    let listener = tokio::net::TcpListener::bind(&addr).await?;
    println!("notes API on http://{addr} (database {db_path})");
    axum::serve(listener, app(state))
        .with_graceful_shutdown(async {
            let _ = tokio::signal::ctrl_c().await; // finish open requests, then stop
        })
        .await?;
    Ok(())
}
```

`tests/api.rs`:

```rust
//! The router is called directly: no port, no network, one fresh in-memory database per test.

use axum::Router;
use axum::body::Body;
use axum::http::{Request, StatusCode};
use http_body_util::BodyExt;
use notes_api::{AppState, Note, app};
use rusqlite::Connection;
use serde_json::{Value, json};
use tower::ServiceExt; // for `oneshot`

const KEY: &str = "test-key-0123456789";

fn test_app() -> Router {
    app(AppState::new(Connection::open_in_memory().unwrap(), KEY).unwrap())
}

/// Sends one request and returns the status and the body: JSON when it parses,
/// otherwise the text as a JSON string (Null when empty).
async fn send(
    app: &Router,
    method: &str,
    uri: &str,
    body: Option<Value>,
    key: Option<&str>,
) -> (StatusCode, Value) {
    let mut req = Request::builder().method(method).uri(uri);
    if let Some(k) = key {
        req = req.header("x-api-key", k);
    }
    let req = match body {
        Some(b) => req
            .header("content-type", "application/json")
            .body(Body::from(b.to_string())),
        None => req.body(Body::empty()),
    }
    .unwrap();
    let res = app.clone().oneshot(req).await.unwrap();
    let status = res.status();
    let bytes = res.into_body().collect().await.unwrap().to_bytes();
    let json = if bytes.is_empty() {
        Value::Null
    } else {
        serde_json::from_slice(&bytes)
            .unwrap_or_else(|_| Value::String(String::from_utf8_lossy(&bytes).into()))
    };
    (status, json)
}

#[tokio::test]
async fn create_read_update_delete() {
    let app = test_app();
    let (status, created) = send(
        &app,
        "POST",
        "/notes",
        Some(json!({"title": " Rust ", "body": "ownership"})),
        Some(KEY),
    )
    .await;
    assert_eq!(status, StatusCode::CREATED);
    let note: Note = serde_json::from_value(created).unwrap();
    assert_eq!(
        (note.id, note.title.as_str(), note.body.as_str()),
        (1, "Rust", "ownership")
    );

    let (status, got) = send(&app, "GET", "/notes/1", None, None).await;
    assert_eq!(
        (status, got["title"].as_str()),
        (StatusCode::OK, Some("Rust"))
    );

    let (status, patched) = send(
        &app,
        "PATCH",
        "/notes/1",
        Some(json!({"body": "borrowing"})),
        Some(KEY),
    )
    .await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(
        (patched["title"].as_str(), patched["body"].as_str()),
        (Some("Rust"), Some("borrowing"))
    );

    let (status, _) = send(&app, "DELETE", "/notes/1", None, Some(KEY)).await;
    assert_eq!(status, StatusCode::NO_CONTENT);
    let (status, err) = send(&app, "GET", "/notes/1", None, None).await;
    assert_eq!(
        (status, err["error"].as_str()),
        (StatusCode::NOT_FOUND, Some("note not found"))
    );
}

#[tokio::test]
async fn writes_need_the_key() {
    let app = test_app();
    let new = json!({"title": "x"});
    assert_eq!(
        send(&app, "POST", "/notes", Some(new.clone()), None)
            .await
            .0,
        StatusCode::UNAUTHORIZED
    );
    assert_eq!(
        send(&app, "POST", "/notes", Some(new.clone()), Some("wrong"))
            .await
            .0,
        StatusCode::UNAUTHORIZED
    );
    assert_eq!(
        send(&app, "DELETE", "/notes/1", None, None).await.0,
        StatusCode::UNAUTHORIZED
    );
    assert_eq!(
        send(&app, "POST", "/notes", Some(new), Some(KEY)).await.0,
        StatusCode::CREATED
    );
    assert_eq!(
        send(&app, "GET", "/notes", None, None).await.0,
        StatusCode::OK,
        "reads are public"
    );
    assert_eq!(
        send(&app, "GET", "/health", None, None).await.0,
        StatusCode::OK
    );
}

#[tokio::test]
async fn validation_errors_are_422_with_a_message() {
    let app = test_app();
    let (status, err) = send(
        &app,
        "POST",
        "/notes",
        Some(json!({"title": "   "})),
        Some(KEY),
    )
    .await;
    assert_eq!(
        (status, err["error"].as_str()),
        (
            StatusCode::UNPROCESSABLE_ENTITY,
            Some("title must not be empty")
        )
    );
    // Missing required field: axum's Json extractor rejects it before our handler runs.
    let (status, _) = send(
        &app,
        "POST",
        "/notes",
        Some(json!({"body": "no title"})),
        Some(KEY),
    )
    .await;
    assert_eq!(status, StatusCode::UNPROCESSABLE_ENTITY);
}

#[tokio::test]
async fn search_and_pages() {
    let app = test_app();
    for i in 1..=25 {
        let title = if i % 5 == 0 {
            format!("rust tip {i}")
        } else {
            format!("note {i}")
        };
        send(
            &app,
            "POST",
            "/notes",
            Some(json!({"title": title})),
            Some(KEY),
        )
        .await;
    }
    let (_, page1) = send(&app, "GET", "/notes", None, None).await;
    assert_eq!(page1.as_array().unwrap().len(), 20);
    assert_eq!(page1[0]["id"], 25, "newest first");
    let (_, page2) = send(&app, "GET", "/notes?page=2", None, None).await;
    assert_eq!(page2.as_array().unwrap().len(), 5);

    let (_, found) = send(&app, "GET", "/notes?search=rust&per_page=2", None, None).await;
    let titles: Vec<&str> = found
        .as_array()
        .unwrap()
        .iter()
        .map(|n| n["title"].as_str().unwrap())
        .collect();
    assert_eq!(titles, ["rust tip 25", "rust tip 20"]);

    // A search that looks like SQL is just text.
    let (status, none) = send(
        &app,
        "GET",
        "/notes?search=%27%20OR%201%3D1%20--",
        None,
        None,
    )
    .await;
    assert_eq!(
        (status, none.as_array().unwrap().len()),
        (StatusCode::OK, 0)
    );
}
```

A session with curl:

```text
$ curl -s -i -X POST localhost:3000/notes -H 'content-type: application/json' -d '{"title":"x"}'
HTTP/1.1 401 Unauthorized
{"error":"missing or wrong API key"}
$ curl -s -i -X PATCH localhost:3000/notes/1 -H "x-api-key: $K" -H 'content-type: application/json' -d '{"title":""}'
HTTP/1.1 422 Unprocessable Entity
{"error":"title must not be empty"}
$ curl -s -X DELETE localhost:3000/notes/2 -H "x-api-key: $K" -o /dev/null -w '%{http_code}\n'
204
$ curl -s localhost:3000/notes/2
{"error":"note not found"}
```

(Headers other than the status line are left out above.)
:::

> [!CHALLENGE]
> Make the `422` from a malformed body JSON too: axum's own rejection is plain text (`Failed to deserialize the JSON body into the target type: missing field `title` at line 1 column 19`). Accept `Result<Json<NewNote>, JsonRejection>` in the handler and map the rejection into `ApiError::Invalid(rejection.body_text())`.

## Quick reference

| Need | Use |
|---|---|
| Routes | `Router::new().route("/notes/{id}", get(read).patch(update))` |
| Path, query, body | `Path(id): Path<i64>`, `Query(q): Query<ListQuery>`, `Json(new): Json<NewNote>` |
| Shared state | `#[derive(Clone)] struct AppState`, `.with_state(state)`, `State(s): State<AppState>` |
| Status plus body | `(StatusCode::CREATED, Json(note))` |
| Error type as a response | `impl IntoResponse for ApiError` |
| Blocking work from async | `tokio::task::spawn_blocking(move \|\| ...).await` |
| SQL parameters | `conn.execute("... ?1 ?2", params![a, b])` |
| Zero or one row | `query_row(...).optional()?` |
| Middleware for some routes | `.route_layer(middleware::from_fn_with_state(state, f))` |
| Test without a server | `app.oneshot(request).await` |
| Graceful shutdown | `axum::serve(l, app).with_graceful_shutdown(signal)` |

## Self-check

**Q1.** Why does `with_db` use `spawn_blocking` instead of locking the connection and querying directly in the handler?

:::answer
SQLite calls block the thread. tokio runs many requests on a few worker threads, so blocking one stalls every request scheduled on it. `spawn_blocking` runs the call on a separate pool of threads meant for blocking work, and the handler just awaits the result.
:::

**Q2.** What would `format!("SELECT ... WHERE title LIKE '%{search}%'")` allow?

:::answer
SQL injection: the search text becomes part of the SQL, so input like `' OR 1=1 --` changes the query (here, returning every note; with other statements, reading or deleting data). Parameters keep values separate from the SQL text, so input can never change the query.
:::

**Q3.** The middleware compares keys with a fold over XOR instead of `==`. What attack does that prevent?

:::answer
A timing attack. `==` returns as soon as a byte differs, so guesses with more correct leading bytes take slightly longer. An attacker who measures many responses can recover the key one byte at a time. A constant-time comparison takes the same time for any guess of the right length.
:::
