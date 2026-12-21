---
title: From hunt to detection rule
group: Threat hunting
summary: Turn a hunting query into a scheduled detection - run frequency and lookback, thresholds, one row per alert, entity columns, custom details, de-duplication, testing against history, and the differences between Sentinel analytics rules and Defender custom detections.
---
A hunt answers a question once. A **detection rule** asks it again on a schedule and raises an alert whenever the answer isn't empty. Microsoft Sentinel calls them **analytics rules** (the scheduled kind); Defender XDR calls them **custom detection rules**. Both run KQL.

## What changes when a hunt becomes a rule

| Hunting query | Detection rule |
|---|---|
| any time range you like | a **lookback** that matches the schedule |
| you read every row | **every row is an alert** (or rows are grouped into one) |
| exploratory columns | **entity** columns: account, host, IP, file, URL |
| thresholds by eye | thresholds written into the query |
| runs once | runs every N minutes, forever, so it must be cheap |

## Schedule and lookback

A rule runs every **query frequency** (say, 1 hour) and looks back over a **lookback period** (say, 1 hour). If the lookback is shorter than the frequency, events fall into the gap and are never checked; if it's much longer, the same events alert again and again. Make them equal, or make the lookback slightly longer and de-duplicate.

Data also arrives late: a log written at 10:59 can reach the workspace at 11:03. Rules that look at `TimeGenerated > ago(1h)` can miss it. Sentinel handles some of this for you; for high-value rules, look back a few extra minutes and accept the occasional duplicate.

In the rule, the time filter is relative (`ago()`); here, with the sample data, a fixed window plays the role of "the last hour".

## A spray rule

Start from the hunting query (see [hunting sign-in attacks](/kql-reference/hunting-sign-in-attacks)) and make each part explicit:

```kql
let lookbackStart = datetime(2026-12-09 03:00);   // in a rule: ago(1h)
let lookbackEnd = datetime(2026-12-09 04:00);     // in a rule: now()
let minUsers = 10;
let trusted = dynamic(["198.51.100.10", "198.51.100.20", "198.51.100.30"]);
SigninLogs
| where TimeGenerated between (lookbackStart .. lookbackEnd)
| where ResultType in ("50126", "50053", "50057")
| where IPAddress !in (trusted)
| summarize Failures = count(),
            Users = dcount(UserPrincipalName),
            SampleUsers = make_set(UserPrincipalName, 10),
            FirstSeen = min(TimeGenerated),
            LastSeen = max(TimeGenerated),
            UserAgents = make_set(UserAgent, 5)
    by IPAddress
| where Users >= minUsers
| extend AlertDetail = strcat(Users, " accounts failed from ", IPAddress, " between ", format_datetime(FirstSeen, "HH:mm"), " and ", format_datetime(LastSeen, "HH:mm"), " UTC")
```

```text
IPAddress    | Failures | Users | SampleUsers                                                                                                                                                                                 | FirstSeen            | LastSeen             | UserAgents                 | AlertDetail
-------------+----------+-------+---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------+----------------------+----------------------+----------------------------+-----------------------------------------------------------------
203.0.113.45 |       24 |    24 | ["ana@example.org","ben@example.org","chloe@example.org","dev@example.org","elif@example.org","farah@example.org","gus@example.org","hana@example.org","ivan@example.org","jo@example.org"] | 2026-12-09T03:11:14Z | 2026-12-09T03:38:54Z | ["python-requests/2.32.5"] | 24 accounts failed from 203.0.113.45 between 03:11 and 03:38 UTC
(1 row)
```

What makes it a good rule:

- **One row per attacker**, not per sign-in, so one spray is one alert.
- **The threshold and the trusted list are `let`s** at the top, where the next person to tune it will look.
- **Entity columns** (`IPAddress`, and the users) are plain columns that the rule's **entity mapping** can point at, so incidents with the same IP get linked.
- **Custom details** (`SampleUsers`, `UserAgents`, `AlertDetail`) give the analyst who opens the alert something to read before they run anything.
- **`make_set(..., 10)`** caps the arrays, because alert payloads have size limits.

## Test it against history

Before you switch a rule on, run it over a long stretch of past data with the same window size. Here, a day at a time over the whole two weeks, to see how often it would have fired:

```kql
let minUsers = 10;
SigninLogs
| where ResultType in ("50126", "50053", "50057")
| summarize Users = dcount(UserPrincipalName) by IPAddress, Window = bin(TimeGenerated, 1h)
| where Users >= minUsers
| summarize WouldHaveFired = count(), Windows = make_list(Window) by IPAddress
```

```text
IPAddress    | WouldHaveFired | Windows
-------------+----------------+---------------------------------
203.0.113.45 |              1 | ["2026-12-09T03:00:00.0000000Z"]
(1 row)
```

Once in two weeks, for a real attack: a good rule. If it had fired 40 times, you'd tune it before turning it on, not after the team learns to ignore it.

## Rules that look for "first time"

Some of the best detections compare the last hour with a longer history: "a process this device has never run", "a country this user has never signed in from". The pattern is a `leftanti` join between a short window and a long one:

```kql
let recentStart = datetime(2026-12-10 14:00);
let recentEnd = datetime(2026-12-10 15:00);
let History = DeviceNetworkEvents
    | where Timestamp between (recentStart - 7d .. recentStart)
    | distinct DeviceName, InitiatingProcessFileName;
DeviceNetworkEvents
| where Timestamp between (recentStart .. recentEnd)
| distinct DeviceName, InitiatingProcessFileName, RemoteIP, RemoteUrl
| join kind=leftanti (History) on DeviceName, InitiatingProcessFileName
| sort by InitiatingProcessFileName asc
```

```text
DeviceName             | InitiatingProcessFileName | RemoteIP      | RemoteUrl
-----------------------+---------------------------+---------------+-----------------------
ws-07.corp.example.org | certutil.exe              | 198.51.100.77 | cdn-update.example.net
ws-07.corp.example.org | powershell.exe            | 198.51.100.77 | cdn-update.example.net
ws-07.corp.example.org | rundll32.exe              | 198.51.100.77 | cdn-update.example.net
(3 rows)
```

These rules read more data (seven days for every run), so keep the columns few and the long side `distinct`.

## Sentinel and Defender differences

| | Sentinel scheduled analytics rule | Defender XDR custom detection |
|---|---|---|
| Runs on | Sentinel (Log Analytics) tables | advanced hunting tables (and Sentinel tables in the unified portal) |
| Schedule | every 5 minutes to 14 days | near real-time, or every 1 to 24 hours |
| Lookback | up to 14 days | set by the schedule |
| Required columns | none, but entity mapping needs the right ones | `Timestamp`, a device or user column such as `DeviceId` or `AccountObjectId`, and `ReportId` for many tables |
| Response | automation rules and playbooks | built-in actions: isolate device, disable user, quarantine file |

Check the current limits in the product's documentation before you design around them; they change.

## Keep rules healthy

- **Name it after what it detects**, with the ATT&CK technique: "Password spray from a single IP (T1110.003)".
- **Write down the tuning**: why the threshold is 10, who owns the trusted list.
- **Watch its alert count.** A rule that never fires might be broken (a renamed column, a missing data source); one that fires constantly will be ignored.
- **Version-control your rules.** Sentinel rules can be exported as ARM or Bicep templates and deployed from a Git repository.
