---
title: HTTP with the standard library
group: Standard library
summary: Fetching URLs and JSON with urllib.request, building query strings, parsing URLs, and serving files with http.server, without installing anything.
---
For real projects, [requests or httpx](/python-reference/requests-and-httpx) are friendlier. But the standard library is enough for a quick script, and it works where you can't install packages.

## GET some JSON

```python
import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

req = Request(
    "https://api.github.com/repos/python/cpython",
    headers={"User-Agent": "my-script/1.0", "Accept": "application/json"},
)
try:
    with urlopen(req, timeout=10) as resp:
        data = json.load(resp)
        print(data["stargazers_count"])
except HTTPError as e:
    print("server said", e.code, e.reason)
except URLError as e:
    print("network problem:", e.reason)
```

> [!TIP]
> Always set a `timeout`. Without one, a stalled server can hang your script forever. Many APIs also reject requests that have no `User-Agent`.

## POST JSON

```python
body = json.dumps({"title": "hello"}).encode("utf-8")
req = Request("https://httpbin.org/post", data=body, method="POST",
              headers={"Content-Type": "application/json"})
with urlopen(req, timeout=10) as resp:
    print(resp.status, json.load(resp)["json"])
```

## URLs and query strings

```python
from urllib.parse import urlencode, urlparse, parse_qs, quote, urljoin

params = urlencode({"q": "python 3.15", "page": 2})   # 'q=python+3.15&page=2'
url = f"https://example.com/search?{params}"
parts = urlparse(url)
parts.netloc, parts.path, parse_qs(parts.query)       # ('example.com', '/search', {'q': ['python 3.15'], 'page': ['2']})
quote("a b/c")                                        # 'a%20b/c'
urljoin("https://example.com/docs/", "intro.html")    # 'https://example.com/docs/intro.html'
```

## Serve files

```bash
python -m http.server 8000                 # serve the current folder
python -m http.server 8000 -d _site        # serve another folder
```

It's for local testing only: no security hardening.

## Status codes to know

| Code | Means |
|---|---|
| 200 / 201 / 204 | OK / created / no content |
| 301 / 302 / 304 | moved / found (redirect) / not modified |
| 400 / 401 / 403 / 404 | bad request / not signed in / forbidden / not found |
| 409 / 422 / 429 | conflict / validation failed / too many requests (slow down) |
| 500 / 502 / 503 | server bug / bad gateway / unavailable (retry later) |

## Try it

```python
from urllib.parse import urlencode, urlparse, parse_qs, urljoin

base = "https://api.example.com/v1/"
url = urljoin(base, "search") + "?" + urlencode({"q": "spark quill", "limit": 5})
print(url)
parts = urlparse(url)
print(parts.netloc, parts.path, parse_qs(parts.query))
```
