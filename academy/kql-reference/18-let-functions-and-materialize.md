---
title: let, functions and materialize
group: Querying
summary: Name values, lists, tables and time windows with let; write your own functions with parameters and defaults; save them as stored functions; reuse a result twice with materialize; and the semicolon rules.
---
`let` gives a name to something for the rest of the query. It's how you keep the parts you'll change (a time window, a threshold, a list of IPs) at the top, and how you break a long query into steps with names.

## Values

```kql
let start = datetime(2026-12-12 01:00);
let window = 1h;
let threshold = 50;
SecurityEvent
| where TimeGenerated between (start .. start + window)
| where EventID == 4625
| summarize Failures = count() by IpAddress
| where Failures > threshold
```

```text
IpAddress   | Failures
------------+---------
203.0.113.9 |      220
(1 row)
```

Every `let` ends with a semicolon. The last statement (the query itself) has none.

## Lists

A `dynamic` array works with `in`, `has_any` and friends:

```kql
let recon = dynamic(["whoami.exe", "nltest.exe", "net.exe", "ipconfig.exe", "systeminfo.exe"]);
DeviceProcessEvents
| where FileName in~ (recon)
| project Timestamp, DeviceName, AccountName, ProcessCommandLine
| sort by Timestamp asc
```

```text
Timestamp            | DeviceName             | AccountName | ProcessCommandLine
---------------------+------------------------+-------------+--------------------------
2026-12-10T14:23:07Z | ws-07.corp.example.org | hana        | whoami.exe /groups
2026-12-10T14:23:21Z | ws-07.corp.example.org | hana        | nltest.exe /domain_trusts
(2 rows)
```

## Tables

A `let` can hold a whole tabular expression. It's evaluated where you use it, so it doesn't cost anything until then:

```kql
let FailedRdp = SecurityEvent | where EventID == 4625 and LogonType == 10;
let GoodRdp = SecurityEvent | where EventID == 4624 and LogonType == 10;
FailedRdp
| summarize Failures = count() by IpAddress
| join kind=inner (GoodRdp | summarize Successes = count(), FirstSuccess = min(TimeGenerated) by IpAddress) on IpAddress
| project IpAddress, Failures, Successes, FirstSuccess
```

```text
IpAddress   | Failures | Successes | FirstSuccess
------------+----------+-----------+---------------------
203.0.113.9 |      146 |         1 | 2026-12-12T01:17:38Z
10.10.20.32 |        2 |        38 | 2026-12-01T06:44:25Z
10.10.20.31 |        1 |        32 | 2026-12-01T06:06:03Z
10.10.20.30 |        1 |        26 | 2026-12-01T12:07:23Z
(4 rows)
```

## Functions

`let name = (parameters) { body };` defines a function. Parameters have types, and can have defaults:

```kql
let FailedLogons = (startTime: datetime, endTime: datetime, minFailures: int = 20) {
    SecurityEvent
    | where TimeGenerated between (startTime .. endTime) and EventID == 4625
    | summarize Failures = count() by IpAddress, Computer
    | where Failures >= minFailures
};
FailedLogons(datetime(2026-12-01), datetime(2026-12-15))
```

```text
IpAddress   | Computer                  | Failures
------------+---------------------------+---------
203.0.113.9 | SRV-DB01.corp.example.org |      220
(1 row)
```

A function can also take scalar values and return one:

```kql
let LogonName = (t: int) {
    case(t == 2, "interactive", t == 3, "network", t == 10, "remote desktop", t == 5, "service", strcat("type ", t))
};
SecurityEvent
| where EventID == 4624
| summarize Logons = count() by How = LogonName(LogonType)
| sort by Logons desc
```

```text
How            | Logons
---------------+-------
network        |    468
remote desktop |     97
(2 rows)
```

## Stored functions

A function you'll use again and again can be saved in the database with a control command, after which anyone can call it like a table. In ADX or the emulator:

```kql
.create-or-alter function with (docstring = "Failed logons per IP and computer", folder = "Hunting")
FailedLogons(startTime: datetime, endTime: datetime, minFailures: int = 20) {
    SecurityEvent
    | where TimeGenerated between (startTime .. endTime) and EventID == 4625
    | summarize Failures = count() by IpAddress, Computer
    | where Failures >= minFailures
}
```

```kql
FailedLogons(datetime(2026-12-12), datetime(2026-12-13), 100)
```

```text
IpAddress   | Computer                  | Failures
------------+---------------------------+---------
203.0.113.9 | SRV-DB01.corp.example.org |      220
(1 row)
```

In Sentinel and Log Analytics you save a query as a function from the query window (**Save** then **Save as function**), and Sentinel's built-in parsers (such as the ASIM `_Im_` functions) are stored functions too.

## materialize: compute once, use twice

A `let` table is recomputed every time you use it. When you use the same expensive result twice, wrap it in `materialize()` so it runs once and is cached for the rest of the query:

```kql
let Fails = materialize(
    SigninLogs
    | where ResultType == "50126"
    | summarize Failures = count(), Users = dcount(UserPrincipalName) by IPAddress);
let Spray = Fails | where Users >= 10 | extend Pattern = "spray: many users";
let Brute = Fails | where Users == 1 and Failures >= 20 | extend Pattern = "brute force: one user";
union Spray, Brute
| project Pattern, IPAddress, Failures, Users
| sort by Users desc
```

```text
Pattern               | IPAddress     | Failures | Users
----------------------+---------------+----------+------
spray: many users     | 203.0.113.45  |       23 |    23
brute force: one user | 198.51.100.23 |       30 |     1
(2 rows)
```

## Semicolons and scope

- Each `let` is visible from the next statement to the end of the query.
- A `let` can refer to earlier ones, but not later ones.
- The query must end with a tabular expression: a query that is only `let` statements is an error.
- A few words are reserved by the language. Name a parameter `to` and the engine asks you to write it as `['to']`; it's simpler to pick another name, like `endTime`.
- Forgetting a `;` gives a syntax error that says what it expected, pointing at the end of the line that needs it:

```kql
let threshold = 50
SecurityEvent
| where EventID == 4625
| summarize Failures = count() by IpAddress
| where Failures > threshold
```

```text
Syntax error: SYN0002: Expected: ; [line:position=1:19]
```
