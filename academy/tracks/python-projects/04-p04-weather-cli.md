---
title: "P4: Weather CLI"
group: "Part 2: Talking to the internet"
summary: A command-line weather report from a free web API, with requests, JSON, caching to disk, environment variables and friendly errors.
status: outline
---
## What this module will cover

- Calling a JSON web API with `requests`: params, timeouts, status codes
- Reading nested JSON safely
- Geocoding a city name, then fetching a forecast
- Caching responses on disk for 10 minutes with `pathlib` and `json`
- Keeping API keys in environment variables
- Turning network errors into helpful messages

## Project

**`weather Lisbon --days 3`**: current conditions and a 3-day forecast as a coloured table (with `rich`), cached so repeated runs are instant and polite to the API.

References: [requests and httpx](/python-reference/requests-and-httpx), [JSON](/python-reference/json-csv-sqlite).
