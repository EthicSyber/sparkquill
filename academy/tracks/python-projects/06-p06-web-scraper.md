---
title: "P6: Polite web scraper"
group: "Part 2: Talking to the internet"
summary: Collect data from web pages with httpx and BeautifulSoup, respecting robots.txt and rate limits, and save the results to CSV.
status: outline
---
## What this module will cover

- How HTML pages are structured, and CSS selectors for finding data
- Fetching pages with `httpx`, a clear User-Agent and timeouts
- Checking `robots.txt` with `urllib.robotparser`, and rate limiting
- Parsing with BeautifulSoup: `select`, `get_text`, attributes
- Following pagination, de-duplicating, saving to CSV
- When to use an API or Playwright instead, and the legal and ethical limits

## Project

**Book price watcher**: scrape a practice site built for scraping (books.toscrape.com), collect titles, prices and ratings across every page, and report the cheapest five-star books.

References: [popular libraries](/python-reference/popular-libraries), [requests and httpx](/python-reference/requests-and-httpx).
