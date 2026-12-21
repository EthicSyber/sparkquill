---
title: "P4: Weather CLI"
group: "Part 2: Talking to the internet"
summary: A command-line weather report from a free web API, with requests, JSON, caching to disk, environment variables and friendly errors.
decks: [python]
labs: [python-data-drills]
---
## What you'll build

`weather`, a forecast in your terminal:

```text
$ weather Lisbon --days 3
Lisbon, Portugal  (38.72, -9.13)
Now: 17.4 °C, partly cloudy, wind 14.0 km/h

                       Forecast
┏━━━━━━━━━━━━┳━━━━━━━━━━━━━━━┳━━━━━━━━┳━━━━━━━━┳━━━━━━┓
┃ Day        ┃ Sky           ┃    Low ┃   High ┃ Rain ┃
┡━━━━━━━━━━━━╇━━━━━━━━━━━━━━━╇━━━━━━━━╇━━━━━━━━╇━━━━━━┩
│ Mon 21 Dec │ partly cloudy │ 11.2 ° │ 17.9 ° │  10% │
│ Tue 22 Dec │ rain showers  │ 12.0 ° │ 16.1 ° │  80% │
│ Wed 23 Dec │ clear sky     │  9.8 ° │ 15.5 ° │   0% │
└────────────┴───────────────┴────────┴────────┴──────┘
```

It uses [Open-Meteo](https://open-meteo.com/), a free weather API that needs no account or key for personal, non-commercial use.

## What you'll learn

- Calling a JSON web API with `requests`: query parameters, timeouts, status codes
- Chaining two APIs: geocoding (place name → coordinates), then the forecast
- Reading nested JSON safely, and parallel arrays
- Caching responses on disk so repeated runs are instant and polite
- Configuration from environment variables, and where API keys belong
- Turning every network failure into one clear message
- Testing code that talks to the internet, without the internet

## Step 1: try the API by hand

Paste these into a browser first. Seeing the raw JSON makes the code obvious.

```text
https://geocoding-api.open-meteo.com/v1/search?name=Lisbon&count=1
https://api.open-meteo.com/v1/forecast?latitude=38.72&longitude=-9.13&current=temperature_2m,weather_code,wind_speed_10m&daily=weather_code,temperature_2m_min,temperature_2m_max,precipitation_probability_max&timezone=auto&forecast_days=3
```

The forecast comes back like this (trimmed):

```json
{
  "current": { "time": "2026-12-21T14:00", "temperature_2m": 17.4, "weather_code": 2, "wind_speed_10m": 14.0 },
  "current_units": { "temperature_2m": "°C", "wind_speed_10m": "km/h" },
  "daily": {
    "time": ["2026-12-21", "2026-12-22", "2026-12-23"],
    "weather_code": [2, 80, 0],
    "temperature_2m_min": [11.2, 12.0, 9.8],
    "temperature_2m_max": [17.9, 16.1, 15.5],
    "precipitation_probability_max": [10, 80, 0]
  }
}
```

Note that `daily` is **parallel arrays**: day *i* is `time[i]`, `weather_code[i]`, and so on. `zip` turns them into rows. The weather codes are the WMO standard: 0 is clear, 61 is rain, 95 is a thunderstorm.

## Step 2: requests, properly

```python
import requests

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"

resp = requests.get(GEOCODE_URL, params={"name": "Lisbon", "count": 1}, timeout=10)
resp.raise_for_status()
results = resp.json().get("results") or []
```

Three habits from [requests and httpx](/python-reference/requests-and-httpx):

- `params=` builds and escapes the query string for you (`São Paulo` just works).
- `timeout=` always; `requests` waits forever by default.
- `raise_for_status()` turns 4xx/5xx into an exception instead of parsing an error page as data.

> [!PITFALL]
> The geocoding API leaves out `results` entirely when nothing matches. `resp.json()["results"]` would raise `KeyError` for a typo like "Lsbon". `.get("results") or []` treats "missing" and "empty" the same way.

## Step 3: one error type for the user

Network code can fail in many ways: no connection, DNS, timeout, a 500, a JSON body that isn't JSON, an unknown city. The user doesn't care which; they want one clear sentence. Catch the library's exceptions at the edge and re-raise your own:

```python
class WeatherError(Exception):
    """Something the user should see, as a single line."""

def get_json(session, url, params):
    try:
        resp = session.get(url, params=params, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except requests.Timeout:
        raise WeatherError("the weather service took too long to answer; try again") from None
    except requests.HTTPError as e:
        raise WeatherError(f"the weather service answered {e.response.status_code}") from None
    except (requests.RequestException, ValueError) as e:
        raise WeatherError(f"couldn't reach the weather service ({type(e).__name__})") from None
```

`main()` catches `WeatherError`, prints it to stderr, and exits with code 1. Everything else is a bug and should show its traceback. See [exceptions](/python-reference/exceptions).

> [!NOTE]
> Taking `session` as a parameter (instead of calling `requests.get` directly) is a small design choice with a big payoff: tests can pass in a fake session that returns canned JSON, so they run offline and instantly.

## Step 4: a disk cache

Weather changes slowly. Asking the API again for the same city within ten minutes wastes its capacity and your time. Save each response as a JSON file named after the request:

```python
import hashlib, json, time
from pathlib import Path

class Cache:
    def __init__(self, folder: Path, ttl_seconds: int = 600):
        self.folder, self.ttl = folder, ttl_seconds

    def _path(self, url: str, params: dict) -> Path:
        key = json.dumps([url, sorted(params.items())])
        return self.folder / (hashlib.sha256(key.encode()).hexdigest()[:24] + ".json")

    def get(self, url, params):
        path = self._path(url, params)
        try:
            if time.time() - path.stat().st_mtime < self.ttl:
                return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass                     # missing or corrupt: treat as a miss
        return None

    def put(self, url, params, data) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        self._path(url, params).write_text(json.dumps(data), encoding="utf-8")
```

- Hashing `[url, sorted params]` gives a safe, fixed-length file name for any request.
- The file's modification time *is* the timestamp: no extra bookkeeping.
- A broken cache file must never break the program, so every cache error is a miss.

Where should the cache live? Follow each OS's convention: `~/Library/Caches` on macOS, `%LOCALAPPDATA%` on Windows, `$XDG_CACHE_HOME` or `~/.cache` on Linux. The solution has a small `default_cache_dir()` for that (the `platformdirs` package does it too).

## Step 5: configuration and secrets

The tool reads defaults from environment variables, so you can set them once in your shell profile:

```bash
export WEATHER_CITY="Lisbon"          # used when no city is given
export WEATHER_UNITS="fahrenheit"     # or celsius
```

```python
city = args.city or os.environ.get("WEATHER_CITY")
```

Open-Meteo needs no key, but most APIs do. The rule is the same: **keys come from the environment** (`os.environ["OPENWEATHER_KEY"]`), never from the source code, and never committed. A `.env` file listed in `.gitignore`, loaded with `python-dotenv`, is a common convenience.

## Step 6: show it

[`rich`](/python-reference/popular-libraries) draws the table:

```python
from rich.console import Console
from rich.table import Table

table = Table(title="Forecast")
for name, justify in [("Day", "left"), ("Sky", "left"), ("Low", "right"), ("High", "right"), ("Rain", "right")]:
    table.add_column(name, justify=justify)
for day in days:
    table.add_row(f"{day.date:%a %d %b}", day.sky, f"{day.low:.1f} °", f"{day.high:.1f} °", f"{day.rain}%")
Console().print(table)
```

## Practice

**1.** Write `describe(code: int) -> str` for the main WMO groups: 0 clear sky, 1–3 cloud, 45/48 fog, 51–57 drizzle, 61–67 rain, 71–77 snow, 80–82 rain showers, 85–86 snow showers, 95–99 thunderstorm.

:::solution
```python
def describe(code: int) -> str:
    if code == 0: return "clear sky"
    if code == 1: return "mainly clear"
    if code == 2: return "partly cloudy"
    if code == 3: return "overcast"
    groups = [((45, 48), "fog"), ((51, 57), "drizzle"), ((61, 67), "rain"), ((71, 77), "snow"),
              ((80, 82), "rain showers"), ((85, 86), "snow showers"), ((95, 99), "thunderstorm")]
    return next((name for (lo, hi), name in groups if lo <= code <= hi), f"code {code}")
```
:::

**2.** Turn the `daily` dict of parallel lists into a list of dicts, one per day, without knowing the key names in advance.

:::solution
```python
def rows(daily: dict[str, list]) -> list[dict]:
    keys = list(daily)
    return [dict(zip(keys, values)) for values in zip(*daily.values())]

rows({"time": ["d1", "d2"], "max": [10, 12]})   # [{'time': 'd1', 'max': 10}, {'time': 'd2', 'max': 12}]
```
:::

## Project solution

> [!PROJECT]
> Build `weather.py`:
> 1. `weather CITY [--days N] [--units celsius|fahrenheit]` looks up the city, then prints current conditions and an N-day table (1–16 days, default 3).
> 2. With no city, use `WEATHER_CITY`; with neither, print a usage error.
> 3. Cache every API response on disk for 10 minutes; `--fresh` skips the cache.
> 4. Unknown cities, timeouts, HTTP errors and bad JSON all end in one line on stderr and exit code 1.
> 5. Tests run without the network.

:::hint
Model the answer with two dataclasses, `Place(name, country, latitude, longitude)` and `Day(date, sky, low, high, rain)`, and keep three layers apart: fetching (`get_json`), interpreting (`geocode`, `forecast`) and showing (`render`). Each is then easy to test on its own.
:::

:::solution Project solution
```python
"""weather: a forecast in your terminal, from the free Open-Meteo API."""
import argparse
import hashlib
import json
import os
import sys
import time
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import requests
from rich.console import Console
from rich.table import Table

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
USER_AGENT = "weather-cli/0.1 (learning project)"
WMO = [((0, 0), "clear sky"), ((1, 1), "mainly clear"), ((2, 2), "partly cloudy"), ((3, 3), "overcast"),
       ((45, 48), "fog"), ((51, 57), "drizzle"), ((61, 67), "rain"), ((71, 77), "snow"),
       ((80, 82), "rain showers"), ((85, 86), "snow showers"), ((95, 99), "thunderstorm")]


class WeatherError(Exception):
    """A problem to show the user as one line."""


@dataclass(frozen=True)
class Place:
    name: str
    country: str
    latitude: float
    longitude: float


@dataclass(frozen=True)
class Day:
    date: date
    sky: str
    low: float
    high: float
    rain: int


def describe(code: int) -> str:
    return next((name for (lo, hi), name in WMO if lo <= code <= hi), f"code {code}")


def default_cache_dir() -> Path:
    if override := os.environ.get("WEATHER_CACHE_DIR"):
        return Path(override)
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Caches" / "weather-cli"
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA", Path.home())) / "weather-cli" / "Cache"
    return Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "weather-cli"


class Cache:
    def __init__(self, folder: Path, ttl_seconds: int = 600):
        self.folder, self.ttl = folder, ttl_seconds

    def _path(self, url: str, params: dict) -> Path:
        key = json.dumps([url, sorted(params.items())])
        return self.folder / (hashlib.sha256(key.encode()).hexdigest()[:24] + ".json")

    def get(self, url: str, params: dict):
        path = self._path(url, params)
        try:
            if time.time() - path.stat().st_mtime < self.ttl:
                return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
        return None

    def put(self, url: str, params: dict, data) -> None:
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            self._path(url, params).write_text(json.dumps(data), encoding="utf-8")
        except OSError:
            pass                                    # a cache that can't write is just slower


def get_json(session, url: str, params: dict, cache: Cache | None = None):
    if cache and (hit := cache.get(url, params)) is not None:
        return hit
    try:
        resp = session.get(url, params=params, timeout=10, headers={"User-Agent": USER_AGENT})
        resp.raise_for_status()
        data = resp.json()
    except requests.Timeout:
        raise WeatherError("the weather service took too long to answer; try again") from None
    except requests.HTTPError as e:
        raise WeatherError(f"the weather service answered {e.response.status_code}") from None
    except (requests.RequestException, ValueError) as e:
        raise WeatherError(f"couldn't reach the weather service ({type(e).__name__})") from None
    if cache:
        cache.put(url, params, data)
    return data


def geocode(session, name: str, cache: Cache | None = None) -> Place:
    data = get_json(session, GEOCODE_URL, {"name": name, "count": 1, "language": "en"}, cache)
    results = data.get("results") or []
    if not results:
        raise WeatherError(f"no place called {name!r} found")
    r = results[0]
    return Place(r["name"], r.get("country", ""), float(r["latitude"]), float(r["longitude"]))


def forecast(session, place: Place, days: int, units: str, cache: Cache | None = None):
    params = {
        "latitude": place.latitude, "longitude": place.longitude,
        "current": "temperature_2m,weather_code,wind_speed_10m",
        "daily": "weather_code,temperature_2m_min,temperature_2m_max,precipitation_probability_max",
        "timezone": "auto", "forecast_days": days, "temperature_unit": units,
    }
    data = get_json(session, FORECAST_URL, params, cache)
    try:
        cur, unit, daily = data["current"], data["current_units"], data["daily"]
        now = (f"{cur['temperature_2m']:.1f} {unit['temperature_2m']}, {describe(cur['weather_code'])}, "
               f"wind {cur['wind_speed_10m']:.1f} {unit['wind_speed_10m']}")
        rows = [Day(date.fromisoformat(t), describe(code), lo, hi, rain or 0)
                for t, code, lo, hi, rain in zip(daily["time"], daily["weather_code"], daily["temperature_2m_min"],
                                                 daily["temperature_2m_max"], daily["precipitation_probability_max"],
                                                 strict=True)]
    except (KeyError, TypeError, ValueError):
        raise WeatherError("the weather service sent an answer this tool doesn't understand") from None
    return now, rows


def render(place: Place, now: str, days: list[Day], console: Console) -> None:
    console.print(f"[bold]{place.name}, {place.country}[/]  ({place.latitude:.2f}, {place.longitude:.2f})")
    console.print(f"Now: {now}\n")
    table = Table(title="Forecast")
    for name, justify in [("Day", "left"), ("Sky", "left"), ("Low", "right"), ("High", "right"), ("Rain", "right")]:
        table.add_column(name, justify=justify)
    for d in days:
        table.add_row(f"{d.date:%a %d %b}", d.sky, f"{d.low:.1f} °", f"{d.high:.1f} °", f"{d.rain}%")
    console.print(table)


def main(argv: list[str] | None = None, session=None, console: Console | None = None) -> int:
    parser = argparse.ArgumentParser(prog="weather", description="Current weather and forecast for a place.")
    parser.add_argument("city", nargs="?", help="place name (default: $WEATHER_CITY)")
    parser.add_argument("-d", "--days", type=int, default=3, help="forecast days, 1-16 (default 3)")
    parser.add_argument("-u", "--units", choices=["celsius", "fahrenheit"],
                        default=os.environ.get("WEATHER_UNITS", "celsius"))
    parser.add_argument("--fresh", action="store_true", help="ignore the cache")
    args = parser.parse_args(argv)

    city = args.city or os.environ.get("WEATHER_CITY")
    if not city:
        parser.error("give a city, or set WEATHER_CITY")
    if not 1 <= args.days <= 16:
        parser.error("--days must be between 1 and 16")

    cache = None if args.fresh else Cache(default_cache_dir())
    console = console or Console()
    with (session or requests.Session()) as s:
        try:
            place = geocode(s, city, cache)
            now, days = forecast(s, place, args.days, args.units, cache)
        except WeatherError as e:
            print(f"weather: {e}", file=sys.stderr)
            return 1
    render(place, now, days, console)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

`test_weather.py`, with a fake session instead of the network:

```python
import io

import pytest
import requests
from rich.console import Console

import weather

GEO = {"results": [{"name": "Lisbon", "country": "Portugal", "latitude": 38.71667, "longitude": -9.13333}]}
FORECAST = {
    "current": {"time": "2026-12-21T14:00", "temperature_2m": 17.4, "weather_code": 2, "wind_speed_10m": 14.0},
    "current_units": {"temperature_2m": "°C", "wind_speed_10m": "km/h"},
    "daily": {"time": ["2026-12-21", "2026-12-22", "2026-12-23"], "weather_code": [2, 80, 0],
              "temperature_2m_min": [11.2, 12.0, 9.8], "temperature_2m_max": [17.9, 16.1, 15.5],
              "precipitation_probability_max": [10, 80, 0]},
}


class FakeResponse:
    def __init__(self, data, status=200):
        self.data, self.status_code = data, status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(response=self)

    def json(self):
        return self.data


class FakeSession:
    def __init__(self, *responses):
        self.responses, self.calls = list(responses), []

    def get(self, url, params=None, **kwargs):
        self.calls.append((url, params))
        answer = self.responses.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


@pytest.fixture(autouse=True)
def isolated_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("WEATHER_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.delenv("WEATHER_CITY", raising=False)


def run(argv, session):
    out = io.StringIO()
    code = weather.main(argv, session=session, console=Console(file=out, width=100))
    return code, out.getvalue()


def test_full_report():
    code, out = run(["Lisbon"], FakeSession(FakeResponse(GEO), FakeResponse(FORECAST)))
    assert code == 0
    assert "Lisbon, Portugal" in out and "17.4 °C, partly cloudy" in out
    assert "Tue 22 Dec" in out and "rain showers" in out and "80%" in out


def test_second_run_uses_the_cache():
    run(["Lisbon"], FakeSession(FakeResponse(GEO), FakeResponse(FORECAST)))
    empty = FakeSession()                       # would fail if it were asked anything
    code, out = run(["Lisbon"], empty)
    assert code == 0 and empty.calls == [] and "Lisbon" in out


def test_unknown_city(capsys):
    code, _ = run(["Nowhereville"], FakeSession(FakeResponse({})))
    assert code == 1 and "no place called 'Nowhereville'" in capsys.readouterr().err


def test_timeout_is_one_line(capsys):
    code, _ = run(["Lisbon", "--fresh"], FakeSession(requests.Timeout()))
    assert code == 1 and capsys.readouterr().err.strip() == "weather: the weather service took too long to answer; try again"


def test_server_error(capsys):
    code, _ = run(["Lisbon", "--fresh"], FakeSession(FakeResponse(GEO), FakeResponse({}, status=503)))
    assert code == 1 and "answered 503" in capsys.readouterr().err


def test_city_from_environment(monkeypatch):
    monkeypatch.setenv("WEATHER_CITY", "Lisbon")
    session = FakeSession(FakeResponse(GEO), FakeResponse(FORECAST))
    assert run([], session)[0] == 0
    assert session.calls[0][1]["name"] == "Lisbon"


def test_describe():
    assert [weather.describe(c) for c in (0, 3, 63, 96, 42)] == ["clear sky", "overcast", "rain", "thunderstorm", "code 42"]
```

Install the dependencies and run:

```bash
uv add requests rich
uv add --dev pytest
uv run pytest
uv run weather.py Lisbon --days 3
```
:::

> [!CHALLENGE]
> Add `--json` for machine-readable output, and a `--hourly` view for the next 12 hours (add `hourly=temperature_2m,precipitation_probability` to the request). Then make it an installed command with a `[project.scripts]` entry: see [how to build a command-line tool](/python-reference/how-to-cli-tool).

## Quick reference

| Need | Use |
|---|---|
| GET with query parameters | `session.get(url, params={...}, timeout=10)` |
| Fail on 4xx/5xx | `resp.raise_for_status()` |
| Parse JSON | `resp.json()` |
| A missing key, safely | `data.get("results") or []` |
| Parallel arrays → rows | `zip(a, b, c, strict=True)` |
| Hide library errors behind yours | `raise MyError("…") from None` |
| Config from the environment | `os.environ.get("NAME", default)` |
| A cache file name | `hashlib.sha256(key.encode()).hexdigest()` |

## Self-check

**Q1.** Why does `get_json` take a `session` argument instead of calling `requests.get`?

:::answer
So the caller decides how requests are made. In real use it's a `requests.Session` (which also reuses connections); in tests it's a fake that returns canned answers, so tests are fast, repeatable and work offline.
:::

**Q2.** Why does every cache error count as a miss?

:::answer
The cache is an optimisation. A missing, corrupt or unwritable cache file should make the tool slower, never broken, so the code falls back to asking the API.
:::

**Q3.** What does `from None` do in `raise WeatherError(...) from None`?

:::answer
It hides the original exception's traceback ("During handling of the above exception…"), because this error is meant for the user as a single message, and the library details aren't useful to them.
:::
