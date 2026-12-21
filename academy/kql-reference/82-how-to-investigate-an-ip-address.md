---
title: How to investigate an IP address
group: How to
summary: Given one suspicious IP address, find every table it appears in, when it was first and last seen, which accounts and hosts it touched, whether anything succeeded, and what it is - with a reusable function at the end.
---
**The job:** an alert, a firewall log or a colleague hands you an IP address: `203.0.113.45`. What has it done here?

## 1. Where does it appear?

`search` is slow, but for one question across every table it's the right tool:

```kql
search "203.0.113.45"
| summarize Rows = count(), First = min(coalesce(TimeGenerated, Timestamp)), Last = max(coalesce(TimeGenerated, Timestamp)) by $table
```

```text
$table     | Rows | First                | Last
-----------+------+----------------------+---------------------
SigninLogs |   29 | 2026-12-09T03:11:14Z | 2026-12-09T04:47:50Z
(1 row)
```

Only `SigninLogs`. (`coalesce()` picks whichever time column the table has.)

## 2. What did it do?

Summarize its sign-ins by result and account:

```kql
SigninLogs
| where IPAddress == "203.0.113.45"
| summarize Attempts = count(), Accounts = dcount(UserPrincipalName), First = min(TimeGenerated), Last = max(TimeGenerated)
    by ResultType, ResultDescription
| sort by Attempts desc
```

```text
ResultType | ResultDescription                                                 | Attempts | Accounts | First                | Last
-----------+-------------------------------------------------------------------+----------+----------+----------------------+---------------------
50126      | Error validating credentials due to invalid username or password. |       23 |       23 | 2026-12-09T03:11:14Z | 2026-12-09T03:37:33Z
0          |                                                                   |        5 |        1 | 2026-12-09T03:22:52Z | 2026-12-09T04:47:50Z
50057      | The user account is disabled.                                     |        1 |        1 | 2026-12-09T03:38:54Z | 2026-12-09T03:38:54Z
(3 rows)
```

## 3. Did anything succeed?

Successes are what turn activity into an incident:

```kql
SigninLogs
| where IPAddress == "203.0.113.45" and ResultType == "0"
| summarize Signins = count(), First = min(TimeGenerated), Last = max(TimeGenerated), Apps = make_set(AppDisplayName) by UserPrincipalName
```

```text
UserPrincipalName | Signins | First                | Last                 | Apps
------------------+---------+----------------------+----------------------+-------------------------------
kai@example.org   |       5 | 2026-12-09T03:22:52Z | 2026-12-09T04:47:50Z | ["Office 365 Exchange Online"]
(1 row)
```

## 4. What does it look like?

The client, user agent and location tell you whether this is a person or a tool:

```kql
SigninLogs
| where IPAddress == "203.0.113.45"
| summarize Rows = count() by ClientAppUsed, UserAgent, Location, City = tostring(LocationDetails.city)
```

```text
ClientAppUsed       | UserAgent              | Location | City      | Rows
--------------------+------------------------+----------+-----------+-----
Exchange ActiveSync | python-requests/2.32.5 | NL       | Amsterdam |   29
(1 row)
```

## 5. What did the account do next?

If an account was compromised, follow it, both from this address and from anywhere else, from the first success onwards:

```kql
let firstSuccess = toscalar(
    SigninLogs
    | where IPAddress == "203.0.113.45" and ResultType == "0"
    | summarize min(TimeGenerated));
SigninLogs
| where UserPrincipalName == "kai@example.org" and TimeGenerated >= firstSuccess
| summarize Signins = count(), Last = max(TimeGenerated) by IPAddress, Location
| sort by Signins desc
```

```text
IPAddress     | Location | Signins | Last
--------------+----------+---------+---------------------
198.51.100.20 | US       |      19 | 2026-12-15T01:54:25Z
192.0.2.40    | US       |      12 | 2026-12-14T17:52:44Z
203.0.113.45  | NL       |       5 | 2026-12-09T04:47:50Z
(3 rows)
```

`toscalar()` turns a one-row, one-column result into a single value that the rest of the query can use.

In a real investigation you'd go on to the account's mailbox and file activity (`OfficeActivity`, `CloudAppEvents`), reset the password, revoke its sessions, and check its MFA methods.

## 6. Make it reusable

Wrap the first two steps in a function so the next investigation takes one line:

```kql
let IpSummary = (ip: string) {
    SigninLogs
    | where IPAddress == ip
    | summarize Attempts = count(), Succeeded = countif(ResultType == "0"), Accounts = dcount(UserPrincipalName),
                First = min(TimeGenerated), Last = max(TimeGenerated)
    | extend IP = ip
};
union IpSummary("203.0.113.45"), IpSummary("198.51.100.23"), IpSummary("192.0.2.200")
| project IP, Attempts, Succeeded, Accounts, First, Last
| sort by Attempts desc
```

```text
IP            | Attempts | Succeeded | Accounts | First                | Last
--------------+----------+-----------+----------+----------------------+---------------------
198.51.100.23 |       38 |         0 |        1 | 2026-12-11T22:00:09Z | 2026-12-11T22:04:14Z
203.0.113.45  |       29 |         5 |       25 | 2026-12-09T03:11:14Z | 2026-12-09T04:47:50Z
192.0.2.200   |        0 |         0 |        0 |                      |
(3 rows)
```

The third address never appears, so its row shows zero attempts and empty times, which is an answer too.

## Outside the logs

Your own logs only tell you what the address did **here**. Threat intelligence tells you what it's done elsewhere: in Sentinel, check the `ThreatIntelIndicators` table, and look the address up in your threat intelligence sources. Do that from your work tools, not by pasting a customer's indicators into random websites.
