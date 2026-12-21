---
title: Hunting sign-in attacks
group: Threat hunting
summary: Queries for password spraying, brute force, a success after many failures, sign-ins from two countries too close together, legacy protocols and scripted user agents - with what each one finds in the sample data and how to cut the false positives.
---
Stolen or guessed passwords are still the most common way in. Sign-in logs record every attempt, so they're where most hunts start. Each pattern on this page comes with the MITRE ATT&CK technique it maps to.

Microsoft Entra error codes you'll use: `50126` wrong username or password, `50053` account locked, `50057` account disabled, `50074` MFA required, and `"0"` success. `ResultType` is a string, so quote them.

## Password spraying (T1110.003)

A spray tries **one or two common passwords against many accounts**, slowly, to stay under lockout limits. The tell is one source failing against many different users:

```kql
SigninLogs
| where ResultType in ("50126", "50053", "50057")
| summarize Failures = count(), Users = dcount(UserPrincipalName), First = min(TimeGenerated), Last = max(TimeGenerated) by IPAddress
| where Users >= 10
| extend Minutes = datetime_diff("minute", Last, First)
```

```text
IPAddress    | Failures | Users | First                | Last                 | Minutes
-------------+----------+-------+----------------------+----------------------+--------
203.0.113.45 |       24 |    24 | 2026-12-09T03:11:14Z | 2026-12-09T03:38:54Z |      27
(1 row)
```

Twenty-odd accounts from one address in about half an hour is a spray. Next, check whether it worked: any success from the same address.

## A success after failures (T1078)

```kql
let Sprayers = SigninLogs
    | where ResultType == "50126"
    | summarize Users = dcount(UserPrincipalName) by IPAddress
    | where Users >= 10;
SigninLogs
| where ResultType == "0"
| join kind=inner (Sprayers) on IPAddress
| project TimeGenerated, UserPrincipalName, IPAddress, AppDisplayName, ClientAppUsed, UserAgent
| sort by TimeGenerated asc
```

```text
TimeGenerated        | UserPrincipalName | IPAddress    | AppDisplayName             | ClientAppUsed       | UserAgent
---------------------+-------------------+--------------+----------------------------+---------------------+-----------------------
2026-12-09T03:22:52Z | kai@example.org   | 203.0.113.45 | Office 365 Exchange Online | Exchange ActiveSync | python-requests/2.32.5
2026-12-09T04:14:51Z | kai@example.org   | 203.0.113.45 | Office 365 Exchange Online | Exchange ActiveSync | python-requests/2.32.5
2026-12-09T04:22:29Z | kai@example.org   | 203.0.113.45 | Office 365 Exchange Online | Exchange ActiveSync | python-requests/2.32.5
2026-12-09T04:31:28Z | kai@example.org   | 203.0.113.45 | Office 365 Exchange Online | Exchange ActiveSync | python-requests/2.32.5
2026-12-09T04:47:50Z | kai@example.org   | 203.0.113.45 | Office 365 Exchange Online | Exchange ActiveSync | python-requests/2.32.5
(5 rows)
```

This is the result that turns a "blocked attack" into an incident: an account the attacker now controls.

## Brute force against one account (T1110.001)

The opposite shape: **many failures against one user**, often fast, often ending in a lockout:

```kql
SigninLogs
| where ResultType in ("50126", "50053")
| summarize Failures = countif(ResultType == "50126"), Lockouts = countif(ResultType == "50053"), Start = min(TimeGenerated), End = max(TimeGenerated)
    by UserPrincipalName, IPAddress, Location
| where Failures >= 20
```

```text
UserPrincipalName | IPAddress     | Location | Failures | Lockouts | Start                | End
------------------+---------------+----------+----------+----------+----------------------+---------------------
farah@example.org | 198.51.100.23 | SG       |       30 |        8 | 2026-12-11T22:00:09Z | 2026-12-11T22:04:14Z
(1 row)
```

Group by user **and** source. A user who mistypes a password six times from the office isn't the same as forty attempts from an address they've never used.

## Sign-ins from two countries too close together

"Impossible travel": two successful sign-ins for one user from different countries, closer in time than any flight could manage. Sort each user's sign-ins and compare each one with the one before:

```kql
SigninLogs
| where ResultType == "0"
| project TimeGenerated, UserPrincipalName, Location, IPAddress
| sort by UserPrincipalName asc, TimeGenerated asc
| extend PrevUser = prev(UserPrincipalName), PrevTime = prev(TimeGenerated), PrevLocation = prev(Location), PrevIP = prev(IPAddress)
| where UserPrincipalName == PrevUser and Location != PrevLocation
| extend Minutes = datetime_diff("minute", TimeGenerated, PrevTime)
| where Minutes < 180
| project UserPrincipalName, PrevTime, PrevLocation, PrevIP, TimeGenerated, Location, IPAddress, Minutes
```

```text
UserPrincipalName | PrevTime             | PrevLocation | PrevIP        | TimeGenerated        | Location | IPAddress     | Minutes
------------------+----------------------+--------------+---------------+----------------------+----------+---------------+--------
kai@example.org   | 2026-12-09T01:45:44Z | US           | 192.0.2.40    | 2026-12-09T03:22:52Z | NL       | 203.0.113.45  |      97
mira@example.org  | 2026-12-04T09:12:40Z | GB           | 198.51.100.10 | 2026-12-04T09:55:18Z | BR       | 203.0.113.200 |      43
mira@example.org  | 2026-12-04T09:55:18Z | BR           | 203.0.113.200 | 2026-12-04T10:30:17Z | GB       | 198.51.100.10 |      35
(3 rows)
```

The kai row is the spray from earlier: kai works in Seattle, and the attacker's address is in the Netherlands. The two mira rows say London, then São Paulo 43 minutes later, then London again 35 minutes after that. Nobody flies that fast, so either mira used a VPN or someone else has their session, and only mira can tell you which. VPNs and mobile networks make honest sign-ins look like travel too, which is why real products add distances, known VPN ranges and the user's history.

## Legacy protocols and scripts

Older protocols such as Exchange ActiveSync, IMAP and POP don't support modern MFA prompts, which makes them a favourite for password attacks. Attack tools also tend to have unusual user agents:

```kql
SigninLogs
| summarize Attempts = count(), Failures = countif(ResultType != "0"), Users = dcount(UserPrincipalName) by ClientAppUsed, UserAgent
| where ClientAppUsed != "Browser" or UserAgent has_any ("python", "curl", "go-http-client")
```

```text
ClientAppUsed       | UserAgent              | Attempts | Failures | Users
--------------------+------------------------+----------+----------+------
Exchange ActiveSync | python-requests/2.32.5 |       29 |       24 |    25
(1 row)
```

In a real tenant, blocking legacy authentication with Conditional Access closes this door completely.

## Lockouts as a signal

A sudden wave of lockouts (`50053`) is worth an alert on its own, even when you can't yet see why:

```kql
SigninLogs
| where ResultType == "50053"
| summarize Lockouts = count(), Users = make_set(UserPrincipalName) by bin(TimeGenerated, 1h), IPAddress
```

```text
TimeGenerated        | IPAddress     | Lockouts | Users
---------------------+---------------+----------+----------------------
2026-12-11T22:00:00Z | 198.51.100.23 |        8 | ["farah@example.org"]
(1 row)
```

## Cutting the noise

- **Exclude your own egress addresses** (offices, VPN) with a `let` list and `!in`, but review the list: attackers love a trusted address.
- **Raise thresholds by context.** Ten failed users from one IP is a lot for a small company and nothing for a university proxy.
- **Look at successes too.** A spray that never succeeded is information; one that did is an incident.

To learn by investigating these attacks from start to finish, follow [K1: Password spray and brute force](/tracks/kql-hunting/k01-password-spray-and-brute-force) in the track.
