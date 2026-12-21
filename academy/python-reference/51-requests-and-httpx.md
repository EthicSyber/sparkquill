---
title: requests and httpx
group: Libraries
summary: Calling web APIs the friendly way, with params, headers, JSON, auth, errors, timeouts, sessions, retries, and async requests with httpx.
---
`requests` is the classic HTTP library. `httpx` has almost the same API, plus async support and HTTP/2. Learn one and you know both.

```bash
uv add requests        # or: uv add httpx
```

## GET

```python
import requests

resp = requests.get(
    "https://api.github.com/search/repositories",
    params={"q": "language:python", "sort": "stars", "per_page": 5},   # builds ?q=...
    headers={"Accept": "application/vnd.github+json"},
    timeout=10,
)
resp.raise_for_status()                 # HTTPError on 4xx/5xx
for repo in resp.json()["items"]:
    print(repo["full_name"], repo["stargazers_count"])
```

| On the response | Gives |
|---|---|
| `resp.status_code` | 200, 404 … |
| `resp.ok` | `True` if below 400 |
| `resp.json()` | parsed JSON |
| `resp.text` / `resp.content` | body as str / bytes |
| `resp.headers` | case-insensitive dict |
| `resp.url` | final URL after redirects |

## POST, PUT, DELETE

```python
requests.post(url, json={"title": "Buy milk"}, timeout=10)     # sends JSON
requests.post(url, data={"user": "ada"}, timeout=10)           # form fields
requests.post(url, files={"file": open("a.png", "rb")}, timeout=30)
requests.put(url, json=item, timeout=10)
requests.delete(url, timeout=10)
```

## Auth

```python
import os
token = os.environ["GITHUB_TOKEN"]               # never hard-code secrets
requests.get(url, headers={"Authorization": f"Bearer {token}"}, timeout=10)
requests.get(url, auth=("user", "password"), timeout=10)   # basic auth
```

## Errors

```python
try:
    resp = requests.get(url, timeout=5)
    resp.raise_for_status()
except requests.Timeout:
    print("too slow")
except requests.HTTPError as e:
    print("bad status", e.response.status_code)
except requests.RequestException as e:          # base class of all of them
    print("request failed:", e)
```

> [!PITFALL]
> `requests` has **no default timeout**: a stalled server hangs your program forever. Always pass `timeout=`. (httpx defaults to 5 seconds.)

## Sessions and retries

A `Session` reuses connections (faster) and keeps headers and cookies.

```python
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

s = requests.Session()
s.headers.update({"User-Agent": "weather-cli/0.1"})
s.mount("https://", HTTPAdapter(max_retries=Retry(
    total=3, backoff_factor=0.5, status_forcelist=[429, 500, 502, 503, 504])))
resp = s.get("https://api.example.com/forecast", timeout=10)
```

## httpx, including async

```python
import httpx

with httpx.Client(base_url="https://api.github.com", timeout=10) as client:
    r = client.get("/repos/python/cpython")
    print(r.json()["description"])

import asyncio

async def main(urls):
    async with httpx.AsyncClient(timeout=10) as client:
        responses = await asyncio.gather(*(client.get(u) for u in urls))
    return [r.status_code for r in responses]
```

## Be a good API citizen

- Read the API's rate limits; on `429`, wait (`Retry-After` header) before retrying.
- Cache responses you'll ask for again.
- Set a `User-Agent` that names your tool.
- For scraping HTML pages, check `robots.txt` and the site's terms first.

## Test without the network

```python
from unittest.mock import patch

def test_status():
    with patch("requests.get") as fake:
        fake.return_value.status_code = 200
        fake.return_value.json.return_value = {"ok": True}
        assert requests.get("https://x", timeout=1).json() == {"ok": True}
```

`httpx.MockTransport` and the `respx` / `responses` libraries do this more neatly. See [pytest](/python-reference/pytest).
