---
title: "P6: Polite web scraper"
group: "Part 2: Talking to the internet"
summary: Collect data from web pages with httpx and BeautifulSoup, respecting robots.txt and rate limits, and save the results to CSV.
decks: [python, web-dev]
labs: [python-data-drills]
---
## What you'll build

`bookscrape`, a scraper for [books.toscrape.com](https://books.toscrape.com/), a fake bookshop built for people learning to scrape. It walks every catalogue page, collects each book's title, price, rating and stock, saves them to CSV, and answers a question:

```text
$ bookscrape --pages 50 --out books.csv
fetched page 1/50 (20 books)
fetched page 2/50 (20 books)
...
saved 1000 books to books.csv

Cheapest five-star books
```

followed by the five cheapest five-star titles, with their prices.

## What you'll learn

- How HTML is structured, and finding data with CSS selectors
- Fetching pages with `httpx`: a clear User-Agent, timeouts, retries
- Being polite: `robots.txt`, delays between requests, backing off on `429`
- Parsing with BeautifulSoup: `select`, `select_one`, attributes and text
- Following "next" links, resolving relative URLs, de-duplicating
- Testing a scraper against saved HTML instead of the live site
- When **not** to scrape: APIs, terms of service and personal data

## Before you scrape anything

> [!WARNING]
> Scraping is a privilege the site owner can withdraw. Before you point a scraper at a real site:
> 1. **Look for an API** first. It's faster, more stable and clearly allowed.
> 2. **Read the terms of service** and `robots.txt`. If they say no, don't.
> 3. **Go slowly**: one request at a time, with a delay. Never hammer a small site.
> 4. **Identify yourself** with an honest User-Agent and a way to contact you.
> 5. **Don't collect personal data** (names, emails, profiles) unless you have a lawful reason; privacy law (GDPR, CCPA) applies to scraped data too.
>
> books.toscrape.com exists so you can practise all of this safely.

## Step 1: read the HTML

Open the site, right-click a book and choose **Inspect**. Each book on a catalogue page looks like this (simplified):

```html
<article class="product_pod">
  <p class="star-rating Three"></p>
  <h3><a href="a-light-in-the-attic_1000/index.html" title="A Light in the Attic">A Light in the ...</a></h3>
  <div class="product_price">
    <p class="price_color">£51.77</p>
    <p class="instock availability">In stock</p>
  </div>
</article>
```

And the pager at the bottom:

```html
<li class="next"><a href="page-2.html">next</a></li>
```

What we learn:

- every book is an `article.product_pod`;
- the **full** title is in the link's `title` attribute (the visible text is cut off with "...");
- the rating is a *word* in a class name: `star-rating Three`;
- the next page's URL is **relative** (`page-2.html`), so we must resolve it against the current URL.

See the [HTML cheat sheet](/web-reference/html-cheat-sheet) and [CSS selectors](/web-reference/css-selectors-and-specificity) if those are new.

## Step 2: parse with BeautifulSoup

```python
from bs4 import BeautifulSoup

RATINGS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}

def parse_books(html: str, page_url: str) -> list[Book]:
    soup = BeautifulSoup(html, "html.parser")
    books = []
    for pod in soup.select("article.product_pod"):
        link = pod.select_one("h3 a")
        price = pod.select_one(".price_color").get_text(strip=True)
        rating_word = next(c for c in pod.select_one(".star-rating")["class"] if c != "star-rating")
        books.append(Book(
            title=link["title"],
            price=Decimal(price.lstrip("£Â")),
            rating=RATINGS[rating_word],
            in_stock="In stock" in pod.select_one(".availability").get_text(),
            url=urljoin(page_url, link["href"]),
        ))
    return books
```

| BeautifulSoup | Does |
|---|---|
| `soup.select("css selector")` | every matching element (a list) |
| `soup.select_one("css")` | the first match, or `None` |
| `el.get_text(strip=True)` | the text inside, trimmed |
| `el["href"]` / `el.get("href")` | an attribute (`KeyError` / `None` if missing) |
| `el["class"]` | a list of class names |

> [!PITFALL]
> Pages served with the wrong character encoding show `£` as `Â£`. `httpx` usually guesses right from the headers; the `.lstrip("£Â")` above is a belt-and-braces fix. If text looks garbled, check `response.encoding`.

## Step 3: fetch politely

```python
import httpx, time
from urllib import robotparser

USER_AGENT = "bookscrape/0.1 (learning project; you@example.com)"

client = httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=15, follow_redirects=True)

robots = robotparser.RobotFileParser()
resp = client.get("https://books.toscrape.com/robots.txt")
robots.parse(resp.text.splitlines() if resp.status_code == 200 else [])

if robots.can_fetch(USER_AGENT, url):
    page = client.get(url)
    time.sleep(1.0)                  # wait between requests
```

A missing `robots.txt` (404) means "no rules", so we parse an empty list. Retrying matters too: on `429 Too Many Requests` or `503`, wait (the `Retry-After` header says how long, in seconds) and try again a few times, waiting longer each time.

## Step 4: follow the pages

```python
url = "https://books.toscrape.com/catalogue/page-1.html"
seen: set[str] = set()
while url and pages < max_pages:
    html = fetch(url)
    books += [b for b in parse_books(html, url) if b.url not in seen]
    seen.update(b.url for b in books)
    next_link = BeautifulSoup(html, "html.parser").select_one("li.next a")
    url = urljoin(url, next_link["href"]) if next_link else None
```

`urljoin("https://…/catalogue/page-1.html", "page-2.html")` gives `https://…/catalogue/page-2.html`. Stopping when there's no "next" link, and capping the number of pages, means the loop can never run forever.

## Step 5: test without the network

Save one real page while developing (`curl -A "bookscrape" https://books.toscrape.com/catalogue/page-1.html > page-1.html`) and test the parser against it. For the fetching logic, `httpx.MockTransport` lets you answer requests with a function:

```python
def handler(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/robots.txt":
        return httpx.Response(404)
    return httpx.Response(200, text=PAGES[request.url.path])

client = httpx.Client(transport=httpx.MockTransport(handler))
```

The tests never touch the internet, never slow down a real site, and keep passing even if the site changes.

## Practice

**1.** Using `select_one`, write `price_of(pod)` that returns `None` (instead of crashing) when a pod has no price.

:::solution
```python
def price_of(pod) -> Decimal | None:
    el = pod.select_one(".price_color")
    return Decimal(el.get_text(strip=True).lstrip("£Â")) if el else None
```
:::

**2.** What does `urljoin` return for these? (a) `("https://a.com/x/page-1.html", "page-2.html")`, (b) `("https://a.com/x/page-1.html", "../index.html")`, (c) `("https://a.com/x/", "/about")`.

:::answer
(a) `https://a.com/x/page-2.html`, (b) `https://a.com/index.html`, (c) `https://a.com/about` (a leading `/` means "from the site root").
:::

## Project solution

> [!PROJECT]
> Build `bookscrape.py`:
> 1. Start at catalogue page 1 and follow "next" links, up to `--pages` pages (default 3).
> 2. Respect `robots.txt`, send an honest User-Agent, wait `--delay` seconds between requests (default 1), and retry `429`/`503` up to 3 times honouring `Retry-After`.
> 3. Parse title, price, rating (1–5), stock and absolute URL into a `Book` dataclass; skip duplicates.
> 4. Save to `--out` CSV and print the 5 cheapest five-star books.
> 5. Test it with `httpx.MockTransport`, no network.

:::hint
Give `scrape()` the `client` and a `sleep` function as parameters (defaulting to `time.sleep`). Tests pass `sleep=lambda s: None` so they run instantly, and can also record the delays to check you were polite.
:::

:::solution Project solution
```python
"""bookscrape: a polite scraper for books.toscrape.com."""
import argparse
import csv
import sys
import time
from dataclasses import asdict, dataclass
from decimal import Decimal
from pathlib import Path
from urllib import robotparser
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup

START_URL = "https://books.toscrape.com/catalogue/page-1.html"
USER_AGENT = "bookscrape/0.1 (learning project)"
RATINGS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


class ScrapeError(Exception):
    pass


@dataclass(frozen=True)
class Book:
    title: str
    price: Decimal
    rating: int
    in_stock: bool
    url: str


def parse_books(html: str, page_url: str) -> tuple[list[Book], str | None]:
    soup = BeautifulSoup(html, "html.parser")
    books = []
    for pod in soup.select("article.product_pod"):
        link, price, stars = pod.select_one("h3 a"), pod.select_one(".price_color"), pod.select_one(".star-rating")
        if not (link and price and stars):
            continue                                       # a malformed card: skip it, don't crash
        word = next((c for c in stars.get("class", []) if c in RATINGS), None)
        availability = pod.select_one(".availability")
        books.append(Book(
            title=link.get("title") or link.get_text(strip=True),
            price=Decimal(price.get_text(strip=True).lstrip("£Â")),
            rating=RATINGS.get(word, 0),
            in_stock=bool(availability and "In stock" in availability.get_text()),
            url=urljoin(page_url, link["href"]),
        ))
    next_link = soup.select_one("li.next a")
    return books, urljoin(page_url, next_link["href"]) if next_link else None


class PoliteClient:
    def __init__(self, client: httpx.Client, delay: float = 1.0, sleep=time.sleep, retries: int = 3):
        self.client, self.delay, self.sleep, self.retries = client, delay, sleep, retries
        self.robots: dict[str, robotparser.RobotFileParser] = {}
        self._last = 0.0

    def _allowed(self, url: str) -> bool:
        root = str(httpx.URL(url).copy_with(path="/", query=None, fragment=None))
        if root not in self.robots:
            rules = robotparser.RobotFileParser()
            resp = self.client.get(urljoin(root, "/robots.txt"))
            rules.parse(resp.text.splitlines() if resp.status_code == 200 else [])
            self.robots[root] = rules
        return self.robots[root].can_fetch(USER_AGENT, url)

    def get(self, url: str) -> str:
        if not self._allowed(url):
            raise ScrapeError(f"robots.txt asks us not to fetch {url}")
        for attempt in range(self.retries + 1):
            wait = self.delay - (time.monotonic() - self._last)
            if wait > 0:
                self.sleep(wait)
            try:
                resp = self.client.get(url)
            except httpx.HTTPError as e:
                raise ScrapeError(f"couldn't fetch {url}: {type(e).__name__}") from None
            finally:
                self._last = time.monotonic()
            if resp.status_code in (429, 503) and attempt < self.retries:
                retry_after = resp.headers.get("Retry-After", "")
                self.sleep(float(retry_after) if retry_after.isdigit() else 2 ** (attempt + 1))
                continue
            if resp.status_code >= 400:
                raise ScrapeError(f"{url} answered {resp.status_code}")
            return resp.text
        raise ScrapeError(f"{url} kept answering {resp.status_code}")


def scrape(polite: PoliteClient, max_pages: int, start: str = START_URL, log=print) -> list[Book]:
    books: list[Book] = []
    seen: set[str] = set()
    url: str | None = start
    for page in range(1, max_pages + 1):
        if url is None:
            break
        found, url = parse_books(polite.get(url), url)
        new = [b for b in found if b.url not in seen]
        seen.update(b.url for b in new)
        books += new
        log(f"fetched page {page}/{max_pages} ({len(new)} books)")
    return books


def save(books: list[Book], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["title", "price", "rating", "in_stock", "url"])
        w.writeheader()
        w.writerows(asdict(b) for b in books)


def cheapest_five_star(books: list[Book], n: int = 5) -> list[Book]:
    return sorted((b for b in books if b.rating == 5), key=lambda b: b.price)[:n]


def main(argv: list[str] | None = None, client: httpx.Client | None = None, sleep=time.sleep) -> int:
    parser = argparse.ArgumentParser(prog="bookscrape", description="Scrape books.toscrape.com politely.")
    parser.add_argument("--pages", type=int, default=3, help="catalogue pages to fetch (default 3, max 50)")
    parser.add_argument("--delay", type=float, default=1.0, help="seconds between requests (at least 0.5)")
    parser.add_argument("--out", type=Path, default=Path("books.csv"))
    args = parser.parse_args(argv)
    if not 1 <= args.pages <= 50:
        parser.error("--pages must be between 1 and 50")
    if args.delay < 0.5:
        parser.error("--delay must be at least 0.5 seconds; be kind to the server")

    client = client or httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=15, follow_redirects=True)
    with client:
        try:
            books = scrape(PoliteClient(client, args.delay, sleep), args.pages)
        except ScrapeError as e:
            print(f"bookscrape: {e}", file=sys.stderr)
            return 1
    save(books, args.out)
    print(f"saved {len(books)} books to {args.out}\n\nCheapest five-star books")
    for b in cheapest_five_star(books):
        print(f"  £{b.price:>6}  {b.title}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

`test_bookscrape.py`:

```python
import csv
from decimal import Decimal

import httpx
import pytest

import bookscrape


def pod(title, price, rating, href):
    return f"""<article class="product_pod"><p class="star-rating {rating}"></p>
      <h3><a href="{href}" title="{title}">{title[:10]}...</a></h3>
      <div class="product_price"><p class="price_color">£{price}</p>
      <p class="instock availability">In stock</p></div></article>"""


PAGES = {
    "/catalogue/page-1.html": pod("Sharp Objects", "47.82", "Four", "sharp_997/index.html")
    + pod("Soumission", "50.10", "Five", "soumission_998/index.html")
    + '<li class="next"><a href="page-2.html">next</a></li>',
    "/catalogue/page-2.html": pod("Tipping the Velvet", "53.74", "One", "tipping_999/index.html")
    + pod("The Ghost Who Loved Me", "10.01", "Five", "ghost_42/index.html")
    + pod("Soumission", "50.10", "Five", "soumission_998/index.html"),     # a duplicate
}


def make_client(robots: str | None = None, flaky: int = 0):
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text=robots) if robots else httpx.Response(404)
        if flaky and len([c for c in calls if c.url.path == request.url.path]) <= flaky:
            return httpx.Response(429, headers={"Retry-After": "3"})
        return httpx.Response(200, text=PAGES[request.url.path])

    return httpx.Client(transport=httpx.MockTransport(handler)), calls


def test_parse_one_page():
    books, next_url = bookscrape.parse_books(PAGES["/catalogue/page-1.html"],
                                             "https://books.toscrape.com/catalogue/page-1.html")
    assert [b.title for b in books] == ["Sharp Objects", "Soumission"]
    assert books[1].price == Decimal("50.10") and books[1].rating == 5 and books[1].in_stock
    assert books[0].url == "https://books.toscrape.com/catalogue/sharp_997/index.html"
    assert next_url == "https://books.toscrape.com/catalogue/page-2.html"


def test_full_run_writes_csv_and_report(tmp_path, capsys):
    client, calls = make_client()
    delays = []
    out = tmp_path / "books.csv"
    assert bookscrape.main(["--pages", "5", "--out", str(out)], client=client, sleep=delays.append) == 0
    rows = list(csv.DictReader(out.open(encoding="utf-8")))
    assert len(rows) == 4                                   # duplicate skipped, stopped after page 2
    assert [c.url.path for c in calls] == ["/robots.txt", "/catalogue/page-1.html", "/catalogue/page-2.html"]
    assert delays and all(d <= 1.0 for d in delays)          # waited between page requests
    report = capsys.readouterr().out
    assert report.index("The Ghost Who Loved Me") < report.index("Soumission")


def test_robots_txt_is_respected(capsys):
    client, calls = make_client(robots="User-agent: *\nDisallow: /catalogue/")
    assert bookscrape.main(["--out", "unused.csv"], client=client, sleep=lambda s: None) == 1
    assert "robots.txt asks us not to fetch" in capsys.readouterr().err
    assert [c.url.path for c in calls] == ["/robots.txt"]


def test_retries_after_429():
    client, calls = make_client(flaky=1)
    waits = []
    books = bookscrape.scrape(bookscrape.PoliteClient(client, delay=0.5, sleep=waits.append), 1, log=lambda m: None)
    assert len(books) == 2 and 3.0 in waits
    assert [c.url.path for c in calls].count("/catalogue/page-1.html") == 2


def test_impolite_delay_is_refused():
    with pytest.raises(SystemExit) as exit_info:
        bookscrape.main(["--delay", "0"])
    assert exit_info.value.code == 2
```

```bash
uv add httpx beautifulsoup4
uv add --dev pytest
uv run pytest
uv run bookscrape.py --pages 50 --out books.csv     # about a minute, at one page per second
```
:::

> [!CHALLENGE]
> Visit each book's own page to collect its UPC, category and description (that's 1,000 more requests: keep the delay). Then load `books.csv` with [pandas](/python-reference/pandas) and find the average price per rating. Some sites build their pages with JavaScript, so the HTML you fetch is empty; for those, look for the JSON API the page calls (DevTools → Network), or use Playwright.

## Quick reference

| Need | Use |
|---|---|
| Fetch with a User-Agent and timeout | `httpx.Client(headers={"User-Agent": UA}, timeout=15)` |
| Check robots.txt | `rp = robotparser.RobotFileParser(); rp.parse(lines); rp.can_fetch(UA, url)` |
| Parse HTML | `BeautifulSoup(html, "html.parser")` |
| Find elements | `soup.select("css")`, `soup.select_one("css")` |
| Text / attribute | `el.get_text(strip=True)`, `el["href"]`, `el.get("title")` |
| Relative → absolute URL | `urljoin(page_url, href)` |
| Fake HTTP in tests | `httpx.Client(transport=httpx.MockTransport(handler))` |

## Self-check

**Q1.** Why read the title from the link's `title` attribute instead of its text?

:::answer
The visible text is shortened with "..." for long titles; the `title` attribute holds the full title.
:::

**Q2.** What does a polite scraper do when it gets a `429 Too Many Requests`?

:::answer
It stops and waits (for the number of seconds in `Retry-After` if given, otherwise an increasing back-off), then retries a limited number of times, and gives up rather than retrying forever.
:::

**Q3.** Why test against saved HTML instead of the live site?

:::answer
Tests become fast, repeatable and offline, they don't put load on someone else's server, and they don't break when the site changes its content (only when its structure changes, which is what you want to know about).
:::
