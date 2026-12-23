"""Make the data dashboard's practice files in web/assets/data/.

Everything is invented: made-up people, games and servers, and only documentation
or private addresses. The same seed gives the same rows every time.

    pip install pyarrow openpyxl
    python scripts/make_data_samples.py

pyarrow and openpyxl are needed only here, to write the Parquet and Excel files.
After a change, run ``npm test``: it opens every file and checks each practice
question's answer in catalog.json against the real rows.
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import math
import random
import sqlite3
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from xml.sax.saxutils import quoteattr

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "web" / "assets" / "data"
FIXTURES = ROOT / "tests" / "fixtures" / "data"
UTC = timezone.utc


def by_weight(rng: random.Random, weights: dict) -> object:
    return rng.choices(list(weights), weights=list(weights.values()))[0]


def at_hour(rng: random.Random, day: datetime, hours: dict[int, float]) -> datetime:
    return day + timedelta(hours=by_weight(rng, hours), seconds=rng.randrange(3600))


OFFICE = {h: (8 if 8 <= h <= 17 else 2 if h in (7, 18, 19, 20) else 0.3) for h in range(24)}


def auth_log() -> None:
    """An SSH server's week: normal sign-ins, background noise and one night-time attack that works."""
    rng = random.Random(1201)
    start = datetime(2026, 11, 9, tzinfo=UTC)
    events: list[tuple[datetime, str, str]] = []
    staff = {"maya": "10.0.4.21", "omar": "10.0.4.35", "lena": "10.0.4.48", "deploy": "10.0.2.10"}

    def sshd(when: datetime, text: str) -> None:
        events.append((when, f"sshd[{rng.randrange(1200, 32000)}]", text))

    for d in range(7):
        day = start + timedelta(days=d)
        for user, ip in staff.items():
            for _ in range(rng.randrange(3, 7) if d < 5 else rng.randrange(0, 2)):
                when = at_hour(rng, day, OFFICE)
                if rng.random() < 0.12:
                    sshd(when - timedelta(seconds=8), f"Failed password for {user} from {ip} port {rng.randrange(40000, 65000)} ssh2")
                method = "publickey" if user == "deploy" or rng.random() < 0.6 else "password"
                sshd(when, f"Accepted {method} for {user} from {ip} port {rng.randrange(40000, 65000)} ssh2")
                if user != "deploy" and rng.random() < 0.4:
                    events.append((when + timedelta(seconds=rng.randrange(20, 600)), "sudo",
                                   f"{user} : TTY=pts/{rng.randrange(4)} ; PWD=/home/{user} ; USER=root ; COMMAND=/usr/bin/{rng.choice(['systemctl status nginx', 'apt update', 'journalctl -u ssh'])}"))
        for h in range(0, 24):
            events.append((day + timedelta(hours=h, minutes=17), f"CRON[{rng.randrange(1200, 32000)}]", "pam_unix(cron:session): session opened for user root(uid=0) by (uid=0)"))
        for _ in range(rng.randrange(8, 16)):
            ip = f"198.51.100.{rng.choice([7, 23, 88, 140, 201])}"
            sshd(day + timedelta(seconds=rng.randrange(86400)), f"Failed password for invalid user {rng.choice(['admin', 'test', 'oracle', 'ubuntu', 'pi'])} from {ip} port {rng.randrange(30000, 65000)} ssh2")
    when = datetime(2026, 11, 13, 2, 41, 6, tzinfo=UTC)
    names = ["root", "admin", "deploy", "backup", "postgres", "git", "maya", "jenkins"]
    for i in range(386):
        user = names[i % len(names)] if i < 300 else "backup"
        known = user in ("root", "deploy", "backup", "maya")
        sshd(when, f"Failed password for {'' if known else 'invalid user '}{user} from 203.0.113.45 port {rng.randrange(30000, 65000)} ssh2")
        when += timedelta(seconds=rng.choice([5, 8, 9, 12, 14]))
    sshd(when, "Accepted password for backup from 203.0.113.45 port 51514 ssh2")
    events.append((when + timedelta(seconds=74), "sudo", "backup : TTY=pts/2 ; PWD=/home/backup ; USER=root ; COMMAND=/usr/bin/tar czf /tmp/.cache.tgz /etc"))
    events.sort(key=lambda e: e[0])
    lines = [f"{t:%b} {t.day:>2} {t:%H:%M:%S} web01 {proc}: {text}" for t, proc, text in events]
    (OUT / "auth.log").write_text("\n".join(lines) + "\n", encoding="utf-8")


def access_log() -> None:
    """Three days of a small shop's website, with a broken checkout and a scanner looking for secrets."""
    rng = random.Random(1202)
    start = datetime(2026, 11, 17, tzinfo=UTC)
    agents = ["Mozilla/5.0 (Windows NT 10.0; Win64; x64) Firefox/145.0", "Mozilla/5.0 (Macintosh; Intel Mac OS X 15_1) Safari/605.1.15",
              "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) Mobile/15E148", "Mozilla/5.0 (X11; Linux x86_64) Chrome/142.0.0.0"]
    pages = {"/": 20, "/games": 14, "/games/ember-tactics": 9, "/games/void-harbor": 7, "/games/circuit-saints": 5, "/cart": 6,
             "/checkout": 4, "/static/site.css": 12, "/static/app.js": 12, "/about": 2, "/favicon.ico": 5}
    rows: list[tuple[datetime, str]] = []

    def add(when: datetime, ip: str, method: str, path: str, status: int, size: int, ref: str, agent: str) -> None:
        rows.append((when, f'{ip} - - [{when:%d/%b/%Y:%H:%M:%S} +0000] "{method} {path} HTTP/1.1" {status} {size or "-"} "{ref}" "{agent}"'))

    evening = {h: (9 if 18 <= h <= 22 else 5 if 9 <= h <= 17 else 1) for h in range(24)}
    evening[20] = 13
    for d in range(3):
        for _ in range(520):
            when = at_hour(rng, start + timedelta(days=d), evening)
            path = by_weight(rng, pages)
            method = "POST" if path == "/checkout" else "GET"
            status = 200
            if path == "/checkout" and d == 1 and when.hour >= 12:
                status = 500 if rng.random() < 0.8 else 200
            elif path == "/favicon.ico" and rng.random() < 0.5:
                status = 304
            elif rng.random() < 0.02:
                status, path = 404, rng.choice(["/games/ember-tatics", "/sale", "/old-page"])
            add(when, f"192.0.2.{rng.randrange(10, 90)}", method, path, status, 0 if status == 304 else rng.randrange(400, 48000),
                rng.choice(["-", "https://shop.example/", "https://search.example/"]), rng.choice(agents))
    when = datetime(2026, 11, 18, 4, 12, 0, tzinfo=UTC)
    for path in ["/.env", "/.git/config", "/wp-login.php", "/admin", "/phpmyadmin/", "/backup.zip", "/config.php.bak", "/.aws/credentials", "/server-status", "/api/v1/users"] * 14:
        add(when, "203.0.113.99", "GET", path, 403 if path == "/server-status" else 404, 162, "-", "python-requests/2.32.3")
        when += timedelta(seconds=rng.randrange(1, 5))
    rows.sort(key=lambda r: r[0])
    text = "\n".join(line for _, line in rows) + "\n"
    buffer = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buffer, mtime=0) as f:
        f.write(text.encode())
    (OUT / "access.log.gz").write_bytes(buffer.getvalue())


def signins() -> None:
    """Cloud sign-ins: a password spray from one address, and the one account it opens."""
    rng = random.Random(1203)
    start = datetime(2026, 11, 23, tzinfo=UTC)
    people = [f"{n}@emberworks.example" for n in ("aisha", "ben", "carla", "dmitri", "elena", "farid", "grace", "hiro", "ines", "jonas", "kemi", "liam",
                                                 "mina", "noah", "olga", "priya", "quinn", "rosa", "sam", "tariq", "uma", "viktor", "wren", "yusuf")]
    homes = {p: rng.choice([("United States", "Seattle"), ("United States", "Austin"), ("Canada", "Toronto"), ("Germany", "Berlin")]) for p in people}
    ips = {p: f"192.0.2.{i + 20}" for i, p in enumerate(people)}
    out = []

    def add(when: datetime, user: str, app: str, ok: bool, reason: str | None, ip: str, place: tuple[str, str], os: str, browser: str, mfa: bool) -> None:
        out.append({"time": when.strftime("%Y-%m-%dT%H:%M:%SZ"), "user": user, "app": app, "result": "success" if ok else "failure", "reason": reason,
                    "ip": ip, "location": {"country": place[0], "city": place[1]}, "device": {"os": os, "browser": browser}, "mfa": mfa})

    for d in range(7):
        for p in people:
            for _ in range(rng.randrange(2, 6) if d < 5 else rng.randrange(0, 2)):
                when = at_hour(rng, start + timedelta(days=d), OFFICE)
                ok = rng.random() > 0.06
                add(when, p, by_weight(rng, {"Mail": 6, "Files": 4, "Chat": 5, "Admin portal": 1, "VPN": 2}), ok, None if ok else "wrong password", ips[p], homes[p],
                    rng.choice(["Windows", "macOS", "iOS", "Android"]), rng.choice(["Chrome", "Edge", "Safari", "Firefox"]), ok and rng.random() < 0.8)
    when = datetime(2026, 11, 26, 1, 5, 0, tzinfo=UTC)
    for attempt in range(6):
        for p in people:
            win = attempt == 5 and p.startswith("priya")
            add(when, p, "Mail", win, None if win else "wrong password", "203.0.113.180", ("Netherlands", "Amsterdam"), "Linux", "Unknown", False)
            when += timedelta(seconds=rng.randrange(20, 70))
        when += timedelta(minutes=22)
    out.sort(key=lambda r: r["time"])
    (OUT / "signins.jsonl").write_text("".join(json.dumps(r, separators=(",", ":")) + "\n" for r in out), encoding="utf-8")


def game_sales() -> None:
    """A year of game sales by platform and region, with a few gaps to find."""
    rng = random.Random(1204)
    games = {"Ember Tactics": (39.99, 9), "Void Harbor": (24.99, 7), "Circuit Saints": (59.99, 5), "Lantern Keep": (14.99, 8), "Nightshift Courier": (9.99, 6)}
    platforms = {"PC": 9, "Switch": 7, "PlayStation": 6, "Xbox": 4}
    regions = {"North America": 9, "Europe": 8, "Asia": 5, "South America": 2}
    rows = []
    for n in range(365):
        day = date(2025, 12, 1) + timedelta(days=n)
        season = 1.0 + (0.9 if day.month == 12 else 0.5 if day.month == 11 else 0.3 if day.month == 7 else 0)
        for _ in range(rng.randrange(3, 7)):
            game = by_weight(rng, {g: w for g, (_, w) in games.items()})
            price = games[game][0]
            if day.month == 7 or (day.month == 12 and day.day > 20):
                price = round(price * 0.75, 2)
            units = max(1, round(rng.gauss(14, 6) * season))
            region = "" if rng.random() < 0.02 else by_weight(rng, regions)
            rows.append([day.isoformat(), game, by_weight(rng, platforms), region, units, f"{price:.2f}", f"{units * price:.2f}"])
    with (OUT / "game-sales.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["date", "game", "platform", "region", "units", "price", "revenue"])
        w.writerows(rows)


def server_metrics() -> None:
    """Five servers, one reading an hour for 30 days: one runs hot, one runs out of disk."""
    import pyarrow as pa
    import pyarrow.parquet as pq
    rng = random.Random(1205)
    start = datetime(2026, 11, 1, tzinfo=UTC)
    base = {"web01": (32, 55), "web02": (30, 52), "db01": (48, 78), "cache01": (18, 64), "build01": (22, 40)}
    cols: dict[str, list] = {k: [] for k in ("time", "server", "cpu_percent", "memory_percent", "disk_free_gb", "temperature_c", "healthy")}
    disk = {"web01": 120.0, "web02": 118.0, "db01": 310.0, "cache01": 60.0, "build01": 240.0}
    for h in range(30 * 24):
        when = start + timedelta(hours=h)
        busy = max(0.0, math.sin((when.hour - 6) / 24 * 2 * math.pi))
        for server, (cpu, mem) in base.items():
            load = cpu + 22 * busy + rng.gauss(0, 4)
            if server == "build01" and when.hour in (1, 2):
                load += 58
            if server == "db01":
                disk[server] -= 0.38 + rng.random() * 0.06
            else:
                disk[server] -= rng.random() * 0.02
            load = min(100.0, max(1.0, load))
            free = max(0.0, disk[server])
            temp = 34 + load * 0.28 + rng.gauss(0, 1) + (9 if server == "cache01" and when.day >= 20 else 0)
            for key, value in zip(cols, (when, server, round(load, 1), round(min(99, mem + load * 0.1 + rng.gauss(0, 2)), 1), round(free, 1), round(temp, 1), free > 20)):
                cols[key].append(value)
    schema = pa.schema([("time", pa.timestamp("ms", tz="UTC")), ("server", pa.string()), ("cpu_percent", pa.float64()), ("memory_percent", pa.float64()),
                        ("disk_free_gb", pa.float64()), ("temperature_c", pa.float64()), ("healthy", pa.bool_())])
    pq.write_table(pa.table(cols, schema=schema), OUT / "server-metrics.parquet", compression="snappy")


def guild_db() -> None:
    """A game guild's database: players, matches and who scored what."""
    rng = random.Random(1206)
    path = OUT / "guild.db"
    path.unlink(missing_ok=True)
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE players (id INTEGER PRIMARY KEY, name TEXT NOT NULL, class TEXT NOT NULL, level INTEGER NOT NULL, joined TEXT NOT NULL, last_seen TEXT);
        CREATE TABLE matches (id INTEGER PRIMARY KEY, played_at TEXT NOT NULL, map TEXT NOT NULL, minutes INTEGER NOT NULL, won INTEGER NOT NULL);
        CREATE TABLE scores (match_id INTEGER NOT NULL REFERENCES matches(id), player TEXT NOT NULL, kills INTEGER NOT NULL, deaths INTEGER NOT NULL, healing INTEGER NOT NULL,
                             PRIMARY KEY (match_id, player));
    """)
    names = ["Ashfall", "Brindle", "Cobaltine", "Dusk", "Emberlyn", "Fenwick", "Gale", "Hollow", "Iris", "Juniper", "Kestrel", "Lark", "Moss", "Nyx", "Orchid", "Pike",
             "Quill", "Rook", "Sable", "Thorn", "Umber", "Vesper", "Wisp", "Yarrow"]
    classes = ["Warden", "Ranger", "Mage", "Healer"]
    levels = {"Warden": 41, "Ranger": 36, "Mage": 47, "Healer": 39}
    roster = []
    for i, name in enumerate(names):
        cls = classes[i % 4]
        joined = date(2025, 1, 5) + timedelta(days=rng.randrange(600))
        seen = None if name in ("Moss", "Umber") else (datetime(2026, 11, 1) + timedelta(minutes=rng.randrange(43000))).strftime("%Y-%m-%d %H:%M:%S")
        roster.append((name, cls))
        db.execute("INSERT INTO players VALUES (?,?,?,?,?,?)", (i + 1, name, cls, levels[cls] + rng.randrange(-8, 9), joined.isoformat(), seen))
    active = [r for r in roster if r[0] not in ("Moss", "Umber")]
    for m in range(1, 181):
        where = by_weight(rng, {"Ashen Pass": 5, "Frost Hollow": 4, "Sunken Dock": 3, "Glass Desert": 3})
        when = datetime(2026, 9, 1, 18) + timedelta(hours=m * 12 + rng.randrange(5), minutes=rng.randrange(60))
        chance = {"Ashen Pass": 0.55, "Frost Hollow": 0.68, "Sunken Dock": 0.5, "Glass Desert": 0.3}[where]
        db.execute("INSERT INTO matches VALUES (?,?,?,?,?)", (m, when.strftime("%Y-%m-%d %H:%M:%S"), where, rng.randrange(14, 46), int(rng.random() < chance)))
        for name, cls in rng.sample(active, 5):
            kills = max(0, round(rng.gauss({"Warden": 5, "Ranger": 9, "Mage": 8, "Healer": 2}[cls] + (4 if name == "Kestrel" else 0), 2.5)))
            db.execute("INSERT INTO scores VALUES (?,?,?,?,?)", (m, name, kills, rng.randrange(0, 9), max(0, round(rng.gauss(5200, 900))) if cls == "Healer" else rng.randrange(0, 300)))
    db.commit()
    db.execute("VACUUM")
    db.close()


def home_lab() -> None:
    """A home lab budget in Excel: two sheets, a title row, real dates and currency."""
    from openpyxl import Workbook
    from openpyxl.styles import Font
    rng = random.Random(1207)
    stock = {"Networking": [("8-port managed switch", 89), ("Cat6 patch cables", 18), ("Wi-Fi 6 access point", 129), ("USB network adapter", 24), ("Firewall mini PC", 249)],
             "Compute": [("Raspberry Pi 5", 85), ("Used mini server", 310), ("32 GB memory kit", 96), ("GPU riser", 32)],
             "Storage": [("4 TB hard drive", 104), ("1 TB NVMe drive", 78), ("Drive enclosure", 45), ("USB stick", 12)],
             "Power": [("UPS battery backup", 169), ("Smart plug", 19), ("Power strip", 27)],
             "Tools": [("Crimping tool", 34), ("Label maker", 41), ("Screwdriver set", 29)]}
    wb = Workbook()
    wb.properties.creator = "SparkQuill"
    wb.properties.created = wb.properties.modified = datetime(2026, 11, 30)
    ws = wb.active
    ws.title = "Purchases"
    ws.append(["Home lab spending, 2026"])
    ws["A1"].font = Font(bold=True)
    ws.append(["Bought", "Item", "Category", "Quantity", "Price each", "Total", "Delivered"])
    days = sorted(rng.sample(range(330), 46))
    for i, n in enumerate(days):
        category = by_weight(rng, {"Networking": 5, "Compute": 3, "Storage": 4, "Power": 2, "Tools": 3})
        item, price = rng.choice(stock[category])
        quantity = rng.choice([1, 1, 1, 2, 3]) if price < 110 else 1
        ws.append([datetime(2026, 1, 1) + timedelta(days=n), item, category, quantity, price, price * quantity, "yes" if i < 42 else "no"])
    for row in ws.iter_rows(min_row=3):
        row[0].number_format = "yyyy-mm-dd"
        row[4].number_format = row[5].number_format = '"$"#,##0.00'
    ws2 = wb.create_sheet("Electricity")
    ws2.append(["Month", "kWh", "Cost"])
    for month in range(1, 12):
        kwh = round(62 + 14 * math.cos((month - 7) / 12 * 2 * math.pi) + rng.gauss(0, 3), 1)
        ws2.append([datetime(2026, month, 1), kwh, round(kwh * 0.17, 2)])
        ws2.cell(ws2.max_row, 1).number_format = "yyyy-mm-dd"
    wb.save(OUT / "home-lab.xlsx")


def network_scan() -> None:
    """A port scan of a small office in Nmap's XML layout."""
    rng = random.Random(1208)
    kinds = {
        "workstation": ("Windows", [(135, "msrpc", "open"), (445, "microsoft-ds", "open"), (3389, "ms-wbt-server", "filtered")]),
        "printer": ("Embedded", [(80, "http", "open"), (631, "ipp", "open"), (9100, "jetdirect", "open")]),
        "server": ("Linux", [(22, "ssh", "open"), (80, "http", "open"), (443, "https", "open")]),
        "camera": ("Embedded", [(80, "http", "open"), (554, "rtsp", "open")]),
    }
    hosts = [("server", f"srv-{n:02}") for n in range(1, 9)] + [("workstation", f"pc-{n:02}") for n in range(1, 17)] + [("printer", f"print-{n}") for n in range(1, 4)] + [("camera", f"cam-{n}") for n in range(1, 6)]
    extra = {"srv-03": (3306, "mysql", "open"), "srv-05": (5432, "postgresql", "filtered"), "cam-4": (23, "telnet", "open"), "pc-11": (4444, "krb524", "open"), "srv-07": (6379, "redis", "open")}
    out = ['<?xml version="1.0" encoding="UTF-8"?>', "<!-- Practice data in the layout of an Nmap XML report. No real network was scanned. -->",
           '<nmaprun scanner="nmap" args="nmap -sV -oX network-scan.xml 10.20.30.0/24" version="7.98">']
    for i, (kind, name) in enumerate(hosts):
        family, ports = kinds[kind]
        ports = sorted([*ports, *([extra[name]] if name in extra else [])])
        out.append(f'  <host starttime="{1795000000 + i * 7}">')
        out.append(f'    <status state="up"/>\n    <address addr="10.20.30.{10 + i}" addrtype="ipv4"/>\n    <hostname name={quoteattr(name)}/>\n    <os family={quoteattr(family)}/>\n    <ports>')
        for port, service, state in ports:
            out.append(f'      <port protocol="tcp" portid="{port}"><state state="{state}" reason="{"syn-ack" if state == "open" else "no-response"}"/><service name="{service}"/></port>')
        out.append(f'    </ports>\n    <times rtt="{rng.randrange(180, 4200)}"/>\n  </host>')
    out.append("</nmaprun>")
    (OUT / "network-scan.xml").write_text("\n".join(out) + "\n", encoding="utf-8")


def game_library() -> None:
    """One player's game library: nested JSON, with games that were never started."""
    rng = random.Random(1209)
    first = ["Ember", "Void", "Circuit", "Lantern", "Hollow", "Neon", "Iron", "Paper", "Glass", "Static", "Copper", "Velvet"]
    second = ["Tactics", "Harbor", "Saints", "Keep", "Courier", "Garden", "Protocol", "Run", "Orchard", "Signal"]
    titles = rng.sample([f"{a} {b}" for a in first for b in second], 64)
    genres = {"RPG": 40, "Strategy": 26, "Puzzle": 9, "Action": 17, "Racing": 11, "Simulation": 30}
    games = []
    for title in titles:
        genre = by_weight(rng, {"RPG": 4, "Strategy": 4, "Puzzle": 5, "Action": 6, "Racing": 2, "Simulation": 3})
        played = rng.random() > 0.3
        hours = round(max(0.3, rng.expovariate(1 / genres[genre])), 1) if played else 0
        games.append({"title": title, "genre": genre, "released": rng.randrange(2012, 2027), "price": rng.choice([4.99, 9.99, 14.99, 19.99, 29.99, 39.99, 59.99]),
                      "play": {"hours": hours, "last": (date(2026, 1, 1) + timedelta(days=rng.randrange(330))).isoformat() if played else None, "finished": played and hours > 12 and rng.random() < 0.6},
                      "tags": rng.sample(["co-op", "pixel art", "story", "roguelike", "relaxing", "hard", "moddable"], rng.randrange(1, 4))})
    data = {"owner": "player_one", "exported": "2026-11-30", "games": games}
    (OUT / "game-library.json").write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")


def fixtures() -> None:
    """Small files for tests/js/data.test.mjs: the same table in many Parquet layouts, and an awkward workbook."""
    import decimal

    import pyarrow as pa
    import pyarrow.parquet as pq
    from openpyxl import Workbook
    rng = random.Random(1210)
    n = 60
    epoch = datetime(1970, 1, 1, tzinfo=UTC)

    def some(make) -> list:
        return [None if rng.random() < 0.15 else make(i) for i in range(n)]

    columns = {
        "id": pa.array(range(n), pa.int64()),
        "small": pa.array(some(lambda i: rng.randrange(-2**31, 2**31)), pa.int32()),
        "unsigned": pa.array([4294967295 - i for i in range(n)], pa.uint32()),
        "score": pa.array(some(lambda i: rng.random() * 1000), pa.float64()),
        "ok": pa.array(some(lambda i: rng.random() < 0.4), pa.bool_()),
        "city": pa.array(some(lambda i: rng.choice(["Zürich", "Lima", "Oslo"]))),
        "code": pa.array([f"item-{i:05}" for i in range(n)]),
        "day": pa.array(some(lambda i: date(1969, 12, 1) + timedelta(days=i)), pa.date32()),
        "at": pa.array(some(lambda i: datetime(2026, 1, 1, tzinfo=UTC) + timedelta(minutes=i, milliseconds=7)), pa.timestamp("us", tz="UTC")),
        "price": pa.array(some(lambda i: decimal.Decimal(rng.randrange(-99999, 99999)) / 100), pa.decimal128(12, 2)),
        "tags": pa.array(some(lambda i: ["a", "b", "c"][:i % 4]), pa.list_(pa.string())),
        "place": pa.array(some(lambda i: {"x": i, "note": None if i % 5 == 0 else f"n{i}"}), pa.struct([("x", pa.int32()), ("note", pa.string())])),
    }
    table = pa.table(columns)

    def cell(v: object) -> object:
        if isinstance(v, datetime):
            return (v - epoch) // timedelta(milliseconds=1)
        if isinstance(v, date):
            return (v - epoch.date()).days * 86_400_000
        if isinstance(v, decimal.Decimal):
            return float(v)
        return (", ".join(v) or None) if isinstance(v, list) else v

    rows = []
    for record in table.to_pylist():
        place = record.pop("place") or {"x": None, "note": None}
        rows.append([*(cell(v) for v in record.values()), place["x"], place["note"]])
    FIXTURES.mkdir(parents=True, exist_ok=True)
    (FIXTURES / "expected.json").write_text(json.dumps({"columns": [c for c in columns if c != "place"] + ["place.x", "place.note"], "rows": rows}, ensure_ascii=False) + "\n", encoding="utf-8")
    delta = {"id": "DELTA_BINARY_PACKED", "small": "DELTA_BINARY_PACKED", "score": "BYTE_STREAM_SPLIT", "ok": "RLE", "city": "DELTA_LENGTH_BYTE_ARRAY", "code": "DELTA_BYTE_ARRAY"}
    for name, options in {
        "snappy": {"compression": "snappy"},
        "gzip-pages2": {"compression": "gzip", "data_page_version": "2.0"},
        "lz4-groups": {"compression": "lz4", "row_group_size": 17},
        "plain": {"compression": "none", "use_dictionary": False, "data_page_size": 64},
        "delta": {"compression": "snappy", "use_dictionary": False, "data_page_version": "2.0", "column_encoding": delta},
        "int96": {"compression": "none", "use_deprecated_int96_timestamps": True},
    }.items():
        pq.write_table(table, FIXTURES / f"{name}.parquet", **options)

    wb = Workbook()
    ws = wb.active
    ws.title = "Mixed"
    ws.append(["name", None, "when", "date", "yes?", "code", "share"])
    ws.append(["Ada & <b>", "x", datetime(2026, 3, 1, 14, 30), datetime(2026, 3, 1), True, "007", 0.25])
    ws.append([None, None, None, datetime(1999, 12, 31), False, "12", 1])
    ws.append([None] * 7)
    ws.append(["Zoë", None, datetime(2026, 3, 2, 0, 0), None, None, None, -3])
    for row in ws.iter_rows(min_row=2):
        row[2].number_format = "dd/mm/yyyy hh:mm"
        row[3].number_format = "d mmm yy"
        row[6].number_format = "0%"
    wb.create_sheet("Empty")
    wb.create_sheet("Grid").append([1, 2, 3])
    wb.save(FIXTURES / "mixed.xlsx")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fixtures()
    for make in (auth_log, access_log, signins, game_sales, server_metrics, guild_db, home_lab, network_scan, game_library):
        make()
    for path in sorted(OUT.iterdir()):
        print(f"{path.stat().st_size:>8,}  {path.name}")


if __name__ == "__main__":
    main()
