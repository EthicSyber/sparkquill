---
title: "K1: Password spray and brute force"
group: "Part 2: Identity attacks"
summary: Investigate two password attacks in Microsoft Entra sign-in logs - a slow spray across every account and a fast brute force against one - by reading error codes, counting distinct users per source, measuring speed, finding the one success, and writing thresholds that ignore ordinary typos.
---
## What you'll investigate

Somebody on the help desk mentions that two people got "your account is locked" messages last week. That's all you have. In this module you'll go through two weeks of sign-in logs and find out that two different attacks hit the company:

- a **password spray**: one address trying a single password against every account
- a **brute force**: one address hammering a single account until it locked

and that one of them worked.

The project, **k1-spray-and-brute-force**, is five hunting queries that tell the whole story, checked by `check.sh`.

## What you'll learn

- the `SigninLogs` columns that matter, and the error codes that tell attacks from typos
- `dcount()`: the difference between "many failures" and "many users"
- `make_set()` to see *which* values without listing every row
- time windows with `bin()` and the speed of an attack with `datetime_diff()`
- `join kind=inner` to connect a spray to the success that followed
- thresholds and `let`: writing a hunt that ignores the normal noise

## Step 1: when did things go wrong?

Start wide. Real failures per day (leaving out `50140`, the harmless "Stay signed in?" prompt):

```kql
SigninLogs
| where ResultType !in ("0", "50140")
| summarize Failures = count(), Users = dcount(UserPrincipalName), IPs = dcount(IPAddress) by Day = startofday(TimeGenerated)
| sort by Day asc
```

```text
Day                  | Failures | Users | IPs
---------------------+----------+-------+----
2026-12-01T00:00:00Z |        7 |     7 |   4
2026-12-02T00:00:00Z |        5 |     5 |   4
2026-12-03T00:00:00Z |        8 |     7 |   5
2026-12-04T00:00:00Z |        6 |     6 |   5
2026-12-05T00:00:00Z |        1 |     1 |   1
2026-12-07T00:00:00Z |        3 |     3 |   2
2026-12-08T00:00:00Z |        8 |     7 |   4
2026-12-09T00:00:00Z |       29 |    25 |   5
2026-12-10T00:00:00Z |        5 |     5 |   4
2026-12-11T00:00:00Z |       48 |     8 |   7
2026-12-14T00:00:00Z |        6 |     5 |   5
(11 rows)
```

Most days have a handful of failures: people mistype passwords. Two days stand out:

- **9 December**: 29 failures across **25 users**. Nearly the whole company failed on one day.
- **11 December**: 48 failures, but across only 8 users. Something failed a lot for a few people.

Two different shapes, two different attacks. Notice that 6, 12 and 13 December are missing: `summarize` returns no row for a day with nothing in it.

## Step 2: who failed, from where?

Group the failures by source address, and count users as well as failures:

```kql
SigninLogs
| where ResultType !in ("0", "50140")
| summarize Failures = count(), Users = dcount(UserPrincipalName) by IPAddress
| sort by Failures desc
| take 6
```

```text
IPAddress     | Failures | Users
--------------+----------+------
198.51.100.23 |       38 |     1
203.0.113.45  |       24 |    24
198.51.100.10 |       22 |     8
198.51.100.20 |       16 |     8
198.51.100.30 |        6 |     4
192.0.2.25    |        3 |     1
(6 rows)
```

Read the two columns together:

| Shape | Failures | Users | Means |
|---|---|---|---|
| `198.51.100.23` | 38 | 1 | lots of tries at **one account**: brute force |
| `203.0.113.45` | 24 | 24 | **one try per account**, everybody: a spray |
| `198.51.100.10`, `.20`, `.30` | 6 to 22 | 4 to 8 | spread across many people and days: the three offices |

`dcount()` (distinct count) is what makes the difference visible. Failures alone would rank the London office next to the attackers.

## Step 3: the spray

Look at everything from `203.0.113.45`:

```kql
SigninLogs
| where IPAddress == "203.0.113.45"
| summarize Attempts = count(), Users = dcount(UserPrincipalName), First = min(TimeGenerated), Last = max(TimeGenerated)
    by ResultType, ResultDescription, ClientAppUsed, UserAgent
| sort by Attempts desc
```

```text
ResultType | ResultDescription                                                 | ClientAppUsed       | UserAgent              | Attempts | Users | First                | Last
-----------+-------------------------------------------------------------------+---------------------+------------------------+----------+-------+----------------------+---------------------
50126      | Error validating credentials due to invalid username or password. | Exchange ActiveSync | python-requests/2.32.5 |       23 |    23 | 2026-12-09T03:11:14Z | 2026-12-09T03:37:33Z
0          |                                                                   | Exchange ActiveSync | python-requests/2.32.5 |        5 |     1 | 2026-12-09T03:22:52Z | 2026-12-09T04:47:50Z
50057      | The user account is disabled.                                     | Exchange ActiveSync | python-requests/2.32.5 |        1 |     1 | 2026-12-09T03:38:54Z | 2026-12-09T03:38:54Z
(3 rows)
```

Everything about it says "tool":

- **One attempt per user**, 24 failures across 24 users, over about 27 minutes. A spray tries one common password slowly, to stay under the lockout limit.
- **`python-requests`**: a script, not a browser.
- **Exchange ActiveSync**: an old mail protocol that some tenants still allow, and that doesn't show MFA prompts. Attackers pick it on purpose.
- **`50057`, account disabled**: the spray even tried `zane`, who left the company. Attackers work from lists of addresses, not from your directory.

How fast was it? Line up the attempts in order and measure the gaps:

```kql
SigninLogs
| where IPAddress == "203.0.113.45" and TimeGenerated < datetime(2026-12-09 04:00)
| sort by TimeGenerated asc
| extend Gap = TimeGenerated - prev(TimeGenerated)
| summarize Attempts = count(), MinGap = min(Gap), MaxGap = max(Gap), Users = make_set(UserPrincipalName, 5)
```

```text
Attempts | MinGap   | MaxGap   | Users
---------+----------+----------+-----------------------------------------------------------------------------------------------
      25 | 00:00:52 | 00:01:25 | ["ana@example.org","ben@example.org","chloe@example.org","dev@example.org","elif@example.org"]
(1 row)
```

A try every minute or so, steady, in alphabetical order. `make_set(..., 5)` shows a sample of the accounts without printing all 25 rows.

## Step 4: did it work?

A spray that never succeeds is information. One that succeeds is an incident. Look for **successful** sign-ins from the same address:

```kql
SigninLogs
| where IPAddress == "203.0.113.45" and ResultType == "0"
| project TimeGenerated, UserPrincipalName, AppDisplayName, ClientAppUsed
| sort by TimeGenerated asc
```

```text
TimeGenerated        | UserPrincipalName | AppDisplayName             | ClientAppUsed
---------------------+-------------------+----------------------------+--------------------
2026-12-09T03:22:52Z | kai@example.org   | Office 365 Exchange Online | Exchange ActiveSync
2026-12-09T04:14:51Z | kai@example.org   | Office 365 Exchange Online | Exchange ActiveSync
2026-12-09T04:22:29Z | kai@example.org   | Office 365 Exchange Online | Exchange ActiveSync
2026-12-09T04:31:28Z | kai@example.org   | Office 365 Exchange Online | Exchange ActiveSync
2026-12-09T04:47:50Z | kai@example.org   | Office 365 Exchange Online | Exchange ActiveSync
(5 rows)
```

`kai@example.org` signed in at 03:22, in the middle of the spray: the password was guessed. Then the attacker came back four more times over the next hour and a half. K2 follows kai's account to see what else happened.

To find this without knowing the address in advance, find every spraying address first and join it to the successes. That's what the project's `03-spray-success.kql` does:

```kql
let Sprayers = SigninLogs
    | where ResultType in ("50126", "50053", "50057")
    | summarize Users = dcount(UserPrincipalName) by IPAddress
    | where Users >= 10;
SigninLogs
| where ResultType == "0"
| join kind=inner (Sprayers) on IPAddress
| summarize Successes = count(), First = min(TimeGenerated), Last = max(TimeGenerated) by UserPrincipalName, IPAddress, ClientAppUsed
```

```text
UserPrincipalName | IPAddress    | ClientAppUsed       | Successes | First                | Last
------------------+--------------+---------------------+-----------+----------------------+---------------------
kai@example.org   | 203.0.113.45 | Exchange ActiveSync |         5 | 2026-12-09T03:22:52Z | 2026-12-09T04:47:50Z
(1 row)
```

## Step 5: the brute force

Now `198.51.100.23`:

```kql
SigninLogs
| where IPAddress == "198.51.100.23"
| summarize Attempts = count(), First = min(TimeGenerated), Last = max(TimeGenerated) by UserPrincipalName, ResultType, AppDisplayName, Location
| sort by First asc
```

```text
UserPrincipalName | ResultType | AppDisplayName | Location | Attempts | First                | Last
------------------+------------+----------------+----------+----------+----------------------+---------------------
farah@example.org | 50126      | Azure Portal   | SG       |       30 | 2026-12-11T22:00:09Z | 2026-12-11T22:03:19Z
farah@example.org | 50053      | Azure Portal   | SG       |        8 | 2026-12-11T22:03:27Z | 2026-12-11T22:04:14Z
(2 rows)
```

One account, `farah@example.org`, from Singapore, against the Azure Portal: 30 wrong passwords and then 8 more attempts that only got "account locked". The lockout worked: there's no success. That explains the help-desk call, and it explains why the Azure Portal had such a high failure rate in K0.

How fast? `datetime_diff()` gives the length in seconds:

```kql
SigninLogs
| where IPAddress == "198.51.100.23"
| summarize Attempts = count(), Seconds = datetime_diff("second", max(TimeGenerated), min(TimeGenerated))
| extend PerMinute = round(Attempts * 60.0 / Seconds, 1)
```

```text
Attempts | Seconds | PerMinute
---------+---------+----------
      38 |     245 |       9.3
(1 row)
```

Nine tries a minute is far faster than a person typing. A brute force like this is noisy and usually stopped by lockout; a spray is quiet and often isn't. That's why sprays are so popular.

## Step 6: thresholds that ignore the noise

A hunt that fires on every typo is useless. Before you set a threshold, measure the normal. The office addresses have plenty of failures; how many does any one person have in an hour?

```kql
let offices = dynamic(["198.51.100.10", "198.51.100.20", "198.51.100.30"]);
SigninLogs
| where IPAddress in (offices) and ResultType == "50126"
| summarize Failures = count() by UserPrincipalName, Hour = bin(TimeGenerated, 1h)
| summarize Hours = count(), MostInOneHour = max(Failures), Total = sum(Failures)
```

```text
Hours | MostInOneHour | Total
------+---------------+------
   44 |             1 |    44
(1 row)
```

Never more than one failure per person per hour. So "20 failures for one account in ten minutes" (brute force) and "10 accounts from one address in an hour" (spray) are far above normal and won't fire on ordinary mistakes. Put them in `let`s at the top of the queries, so the next person can see and change them:

```kql
let minUsers = 10;
SigninLogs
| where ResultType in ("50126", "50053", "50057")
| summarize Failures = count(), Users = dcount(UserPrincipalName), First = min(TimeGenerated), Last = max(TimeGenerated)
    by IPAddress, Hour = bin(TimeGenerated, 1h)
| where Users >= minUsers
| project IPAddress, Hour, Failures, Users, First, Last
```

```text
IPAddress    | Hour                 | Failures | Users | First                | Last
-------------+----------------------+----------+-------+----------------------+---------------------
203.0.113.45 | 2026-12-09T03:00:00Z |       24 |    24 | 2026-12-09T03:11:14Z | 2026-12-09T03:38:54Z
(1 row)
```

> [!NOTE]
> A spray that runs for more than an hour can be split across two `bin()` buckets, each below the threshold. Real detections use a sliding window or a longer bucket; K6 comes back to this.

## Practice

**1.** Which users had at least one failure from `203.0.113.45` **and** at least one success from anywhere on 9 December? (They were sprayed, but they still use the account normally; their passwords weren't guessed unless the success came from the attacker.)

:::solution
```kql
let Sprayed = SigninLogs
    | where IPAddress == "203.0.113.45" and ResultType != "0"
    | distinct UserPrincipalName;
SigninLogs
| where TimeGenerated between (datetime(2026-12-09) .. datetime(2026-12-10)) and ResultType == "0"
| join kind=inner (Sprayed) on UserPrincipalName
| summarize Successes = count() by UserPrincipalName
| count
```

```text
Count
-----
   23
(1 row)
```

Everyone who was sprayed except zane, whose account is disabled. (kai isn't in the sprayed list at all: kai's attempt from that address succeeded.)
:::

**2.** List the lockouts (`50053`) per user and day. Are there any apart from farah's?

:::solution
```kql
SigninLogs
| where ResultType == "50053"
| summarize Lockouts = count() by UserPrincipalName, Day = startofday(TimeGenerated)
```

```text
UserPrincipalName | Day                  | Lockouts
------------------+----------------------+---------
farah@example.org | 2026-12-11T00:00:00Z |        8
(1 row)
```

Only farah's eight, all on 11 December.
:::

**3.** Which `ClientAppUsed` values appear in the data, and how many sign-ins and failures does each have?

:::solution
```kql
SigninLogs
| summarize Signins = count(), Failed = countif(ResultType !in ("0", "50140")) by ClientAppUsed
| sort by Signins desc
```

```text
ClientAppUsed       | Signins | Failed
--------------------+---------+-------
Browser             |    1440 |    102
Exchange ActiveSync |      29 |     24
(2 rows)
```

Only the spray used Exchange ActiveSync. Everyone else signs in with a browser.
:::

**4.** Write a hunt for "any sign-in, failed or not, with a user agent that isn't a browser". Hint: browsers all start with `Mozilla/`.

:::solution
```kql
SigninLogs
| where UserAgent !startswith "Mozilla/"
| summarize Attempts = count(), Users = dcount(UserPrincipalName) by UserAgent, IPAddress
```

```text
UserAgent              | IPAddress    | Attempts | Users
-----------------------+--------------+----------+------
python-requests/2.32.5 | 203.0.113.45 |       29 |    25
(1 row)
```
:::

## Project solution

> [!PROJECT]
> **k1-spray-and-brute-force**: five queries that tell the story of the two attacks, with `expected.txt` and `check.sh` (the same `check.sh` as K0).

```text
k1-spray-and-brute-force/
├── check.sh
├── expected.txt
└── hunts/
    ├── 01-failures-per-day.kql
    ├── 02-password-spray.kql
    ├── 03-spray-success.kql
    ├── 04-brute-force.kql
    └── 05-office-noise.kql
```

```kql
// Real failures per day (50140 is only the "Stay signed in?" prompt)
SigninLogs
| where ResultType !in ("0", "50140")
| summarize Failures = count(), Users = dcount(UserPrincipalName), IPs = dcount(IPAddress) by Day = startofday(TimeGenerated)
| sort by Day asc
```

```text
Day                  | Failures | Users | IPs
---------------------+----------+-------+----
2026-12-01T00:00:00Z |        7 |     7 |   4
2026-12-02T00:00:00Z |        5 |     5 |   4
2026-12-03T00:00:00Z |        8 |     7 |   5
2026-12-04T00:00:00Z |        6 |     6 |   5
2026-12-05T00:00:00Z |        1 |     1 |   1
2026-12-07T00:00:00Z |        3 |     3 |   2
2026-12-08T00:00:00Z |        8 |     7 |   4
2026-12-09T00:00:00Z |       29 |    25 |   5
2026-12-10T00:00:00Z |        5 |     5 |   4
2026-12-11T00:00:00Z |       48 |     8 |   7
2026-12-14T00:00:00Z |        6 |     5 |   5
(11 rows)
```

```kql
// Password spray: one source failing against many accounts within an hour (T1110.003)
let minUsers = 10;
SigninLogs
| where ResultType in ("50126", "50053", "50057")
| summarize Failures = count(),
            Users = dcount(UserPrincipalName),
            First = min(TimeGenerated),
            Last = max(TimeGenerated),
            UserAgents = make_set(UserAgent, 5)
    by IPAddress, Hour = bin(TimeGenerated, 1h)
| where Users >= minUsers
| project IPAddress, Hour, Failures, Users, First, Last, UserAgents
```

```text
IPAddress    | Hour                 | Failures | Users | First                | Last                 | UserAgents
-------------+----------------------+----------+-------+----------------------+----------------------+---------------------------
203.0.113.45 | 2026-12-09T03:00:00Z |       24 |    24 | 2026-12-09T03:11:14Z | 2026-12-09T03:38:54Z | ["python-requests/2.32.5"]
(1 row)
```

```kql
// Did any sprayed account sign in successfully from the spraying address?
let Sprayers = SigninLogs
    | where ResultType in ("50126", "50053", "50057")
    | summarize Users = dcount(UserPrincipalName) by IPAddress
    | where Users >= 10;
SigninLogs
| where ResultType == "0"
| join kind=inner (Sprayers) on IPAddress
| summarize Successes = count(), First = min(TimeGenerated), Last = max(TimeGenerated) by UserPrincipalName, IPAddress, ClientAppUsed
```

```text
UserPrincipalName | IPAddress    | ClientAppUsed       | Successes | First                | Last
------------------+--------------+---------------------+-----------+----------------------+---------------------
kai@example.org   | 203.0.113.45 | Exchange ActiveSync |         5 | 2026-12-09T03:22:52Z | 2026-12-09T04:47:50Z
(1 row)
```

`04-brute-force.kql` groups by ten-minute windows, so a slow brute force spread over hours wouldn't count as one. `Seconds` shows how fast it went:

```kql
// Brute force: many failures for one account from one source in ten minutes (T1110.001)
let minFailures = 20;
SigninLogs
| where ResultType in ("50126", "50053")
| summarize Failures = countif(ResultType == "50126"),
            Lockouts = countif(ResultType == "50053"),
            First = min(TimeGenerated),
            Last = max(TimeGenerated)
    by UserPrincipalName, IPAddress, Location, Window = bin(TimeGenerated, 10m)
| where Failures + Lockouts >= minFailures
| extend Seconds = datetime_diff("second", Last, First)
| project UserPrincipalName, IPAddress, Location, Failures, Lockouts, First, Seconds
| sort by First asc
```

```text
UserPrincipalName | IPAddress     | Location | Failures | Lockouts | First                | Seconds
------------------+---------------+----------+----------+----------+----------------------+--------
farah@example.org | 198.51.100.23 | SG       |       30 |        8 | 2026-12-11T22:00:09Z |     245
(1 row)
```

```kql
// The office addresses fail a lot too: is any one user failing many times in an hour?
let offices = dynamic(["198.51.100.10", "198.51.100.20", "198.51.100.30"]);
SigninLogs
| where IPAddress in (offices) and ResultType == "50126"
| summarize Failures = count() by UserPrincipalName, Hour = bin(TimeGenerated, 1h)
| summarize Hours = count(), MostInOneHour = max(Failures), Total = sum(Failures)
```

```text
Hours | MostInOneHour | Total
------+---------------+------
   44 |             1 |    44
(1 row)
```

`expected.txt`:

```text
== 01-failures-per-day.kql ==
Day                  | Failures | Users | IPs
---------------------+----------+-------+----
2026-12-01T00:00:00Z |        7 |     7 |   4
2026-12-02T00:00:00Z |        5 |     5 |   4
2026-12-03T00:00:00Z |        8 |     7 |   5
2026-12-04T00:00:00Z |        6 |     6 |   5
2026-12-05T00:00:00Z |        1 |     1 |   1
2026-12-07T00:00:00Z |        3 |     3 |   2
2026-12-08T00:00:00Z |        8 |     7 |   4
2026-12-09T00:00:00Z |       29 |    25 |   5
2026-12-10T00:00:00Z |        5 |     5 |   4
2026-12-11T00:00:00Z |       48 |     8 |   7
2026-12-14T00:00:00Z |        6 |     5 |   5
(11 rows)

== 02-password-spray.kql ==
IPAddress    | Hour                 | Failures | Users | First                | Last                 | UserAgents
-------------+----------------------+----------+-------+----------------------+----------------------+---------------------------
203.0.113.45 | 2026-12-09T03:00:00Z |       24 |    24 | 2026-12-09T03:11:14Z | 2026-12-09T03:38:54Z | ["python-requests/2.32.5"]
(1 row)

== 03-spray-success.kql ==
UserPrincipalName | IPAddress    | ClientAppUsed       | Successes | First                | Last
------------------+--------------+---------------------+-----------+----------------------+---------------------
kai@example.org   | 203.0.113.45 | Exchange ActiveSync |         5 | 2026-12-09T03:22:52Z | 2026-12-09T04:47:50Z
(1 row)

== 04-brute-force.kql ==
UserPrincipalName | IPAddress     | Location | Failures | Lockouts | First                | Seconds
------------------+---------------+----------+----------+----------+----------------------+--------
farah@example.org | 198.51.100.23 | SG       |       30 |        8 | 2026-12-11T22:00:09Z |     245
(1 row)

== 05-office-noise.kql ==
Hours | MostInOneHour | Total
------+---------------+------
   44 |             1 |    44
(1 row)
```

```bash
./check.sh
```

```text
✓ every hunt matches expected.txt
```

> [!CHALLENGE]
> A smarter attacker would spray from many addresses, two or three accounts each, so no single IP reaches the threshold. Write a hunt that would still catch it: count distinct users that failed with the same **user agent** in an hour, across all addresses. Does it find anything here, and what normal activity could it trip over?

## Quick reference

| Question | KQL |
|---|---|
| success / failure | `ResultType == "0"` / `ResultType != "0"` |
| wrong password, locked, disabled | `"50126"`, `"50053"`, `"50057"` |
| harmless prompt | `"50140"` |
| how many different users | `dcount(UserPrincipalName)` |
| a sample of which ones | `make_set(UserPrincipalName, 5)` |
| per hour, per ten minutes | `by bin(TimeGenerated, 1h)`, `10m` |
| how long it took | `datetime_diff("second", Last, First)` |
| spray shape | one IP, many users, one try each |
| brute force shape | one IP, one user, many tries, fast |
| did it work? | `join kind=inner` the attacker IPs to `ResultType == "0"` |

## Self-check

1. A source has 40 failures. What one extra number tells you whether it's a spray or a brute force?
2. Why do sprays try accounts slowly?
3. Why does the attacker's use of Exchange ActiveSync matter?
4. Why are 6, 12 and 13 December missing from the failures-per-day result, and how could you include them?
5. What should happen next to kai's account in a real incident?

:::answer
1. The number of distinct users (`dcount(UserPrincipalName)`): many users means a spray, one user means a brute force.
2. To stay under the lockout limit: one or two tries per account per lockout period never locks anyone out.
3. It's a legacy protocol that doesn't show MFA prompts, so a guessed password may be enough to get in. Blocking legacy authentication closes it.
4. `summarize` only returns groups that have rows, and those days had no real failures. `make-series ... default = 0` would include them as zeros.
5. Reset the password, revoke all sessions and refresh tokens, check and reset MFA methods, look at what the attacker did with the account (K2), and block legacy authentication.
:::
