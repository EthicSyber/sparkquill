---
title: "K2: The stolen account"
group: "Part 2: Identity attacks"
summary: Follow a compromised account through the sign-in logs - sessions, what the attacker used and from where, sign-ins from a country the user has never used, impossible travel with prev(), searching every table for the attacker's address - and turn the findings into a containment list.
---
## What you'll investigate

K1 ended with a guessed password: `kai@example.org` signed in from the spraying address. Now the questions every incident responder asks next:

- What exactly did the attacker do with the account, and when?
- Would we have spotted it without knowing about the spray?
- Is kai the only one? Has any other account signed in from somewhere it shouldn't?
- Does the attacker's address show up anywhere else?

On the way you'll find a second account that needs a phone call.

The project, **k2-the-stolen-account**, is five queries: kai's sessions, sign-ins from a new country, impossible travel, the attacker's address across every table, and the list of accounts to contain.

## What you'll learn

- reading one user's day as **sessions** with `row_window_session()`
- **baselines**: "new for this user" with a `leftanti` join against an earlier period
- comparing each row with the one before it using `sort` and `prev()`
- looking for one value across tables with different column names
- `arg_min()` to keep the first row per group with the columns you need
- what a baseline can hide

## Step 1: kai's day

Put kai's sign-ins on 9 December in order, and group them into sessions: a new session starts after a 30-minute gap:

```kql
SigninLogs
| where UserPrincipalName == "kai@example.org"
| where TimeGenerated between (datetime(2026-12-09) .. datetime(2026-12-10))
| sort by TimeGenerated asc
| extend Session = row_window_session(TimeGenerated, 8h, 30m)
| summarize Signins = count(), Start = min(TimeGenerated), End = max(TimeGenerated) by Session, IPAddress, Location, ClientAppUsed
| project Start, End, Signins, IPAddress, Location, ClientAppUsed
| sort by Start asc
```

```text
Start                | End                  | Signins | IPAddress     | Location | ClientAppUsed
---------------------+----------------------+---------+---------------+----------+--------------------
2026-12-09T01:26:54Z | 2026-12-09T01:26:54Z |       1 | 198.51.100.20 | US       | Browser
2026-12-09T01:45:44Z | 2026-12-09T01:45:44Z |       1 | 192.0.2.40    | US       | Browser
2026-12-09T03:22:52Z | 2026-12-09T03:22:52Z |       1 | 203.0.113.45  | NL       | Exchange ActiveSync
2026-12-09T04:14:51Z | 2026-12-09T04:47:50Z |       4 | 203.0.113.45  | NL       | Exchange ActiveSync
2026-12-09T16:54:38Z | 2026-12-09T17:28:43Z |       2 | 198.51.100.20 | US       | Browser
2026-12-09T17:17:30Z | 2026-12-09T17:23:42Z |       2 | 192.0.2.40    | US       | Browser
2026-12-09T23:20:33Z | 2026-12-09T23:20:33Z |       1 | 192.0.2.40    | US       | Browser
2026-12-09T23:51:42Z | 2026-12-09T23:51:42Z |       1 | 192.0.2.40    | US       | Browser
(8 rows)
```

Two different worlds in one account:

- **kai** signs in from Seattle (`198.51.100.20`, the office, and `192.0.2.40`, home) with a browser, in the late afternoon and evening, Pacific time. 01:26 and 01:45 UTC on 9 December are 17:26 and 17:45 on 8 December in Seattle.
- **the attacker** signs in from the Netherlands with Exchange ActiveSync at 03:22 UTC (19:22 in Seattle, when kai is at home on a different address), then comes back between 04:14 and 04:47.

Both carry on side by side: kai's normal sign-ins later that day go through, because nothing has reset the password. That's typical: a stolen password doesn't lock the owner out, so they don't notice.

## Step 2: what did the attacker use?

Compare the attacker's sign-ins with kai's usual ones, column by column:

```kql
SigninLogs
| where UserPrincipalName == "kai@example.org" and ResultType == "0"
| extend Who = iff(IPAddress == "203.0.113.45", "attacker", "kai")
| summarize Signins = count(), Apps = make_set(AppDisplayName), Clients = make_set(ClientAppUsed), OS = make_set(tostring(DeviceDetail.operatingSystem)), Auth = make_set(AuthenticationRequirement) by Who
```

```text
Who      | Signins | Apps                                                                                                                   | Clients                 | OS          | Auth
---------+---------+------------------------------------------------------------------------------------------------------------------------+-------------------------+-------------+-----------------------------------------------------------
kai      |      64 | ["Azure Portal","Office 365 Exchange Online","Microsoft Teams","Office 365 SharePoint Online","Microsoft 365 Copilot"] | ["Browser"]             | ["Windows"] | ["multiFactorAuthentication","singleFactorAuthentication"]
attacker |       5 | ["Office 365 Exchange Online"]                                                                                         | ["Exchange ActiveSync"] | ["Linux"]   | ["singleFactorAuthentication"]
(2 rows)
```

The attacker only touched **Exchange Online**: kai's mailbox. With ActiveSync they can read and download mail, which is enough for invoice fraud, password resets sent by email, and phishing from a trusted address. In a real tenant the next step is the mailbox audit log (`OfficeActivity` or `CloudAppEvents` in Sentinel): new inbox rules, mail forwarding, messages sent. Those tables aren't in the sample data.

Notice `singleFactorAuthentication`: the attacker never met an MFA prompt.

## Step 3: would we have spotted it anyway?

Hunting shouldn't depend on catching the spray first. A good general hunt is "a successful sign-in from somewhere this user has **never** signed in from". Build a list of each user's known countries from the first week, then keep the second week's successes that aren't in it:

```kql
let baselineEnd = datetime(2026-12-08);
let Known = SigninLogs
    | where TimeGenerated < baselineEnd and ResultType == "0"
    | distinct UserPrincipalName, Location;
SigninLogs
| where TimeGenerated >= baselineEnd and ResultType == "0"
| join kind=leftanti (Known) on UserPrincipalName, Location
| summarize Signins = count(), First = min(TimeGenerated), IPs = make_set(IPAddress) by UserPrincipalName, Location
| sort by First asc
```

```text
UserPrincipalName | Location | Signins | First                | IPs
------------------+----------+---------+----------------------+-----------------
kai@example.org   | NL       |       5 | 2026-12-09T03:22:52Z | ["203.0.113.45"]
(1 row)
```

`leftanti` keeps the rows with **no** match on the right: user and country pairs that weren't seen before. It finds kai with no help from the spray.

Now the uncomfortable part. Look at the baseline itself. Are there any users with more than one country in the first week?

```kql
SigninLogs
| where TimeGenerated < datetime(2026-12-08) and ResultType == "0"
| summarize Countries = make_set(Location), Signins = count() by UserPrincipalName
| where array_length(Countries) > 1
```

```text
UserPrincipalName | Countries   | Signins
------------------+-------------+--------
mira@example.org  | ["GB","BR"] |      28
(1 row)
```

`mira@example.org` signed in from Brazil during the baseline week, so Brazil is now "known" for mira, and the new-country hunt will never flag it. **A baseline learns whatever happened in it, attacks included.** Look at what goes into a baseline before you trust it.

## Step 4: impossible travel

Baselines miss the first week; comparing each sign-in with the previous one doesn't. Sort each user's successful sign-ins by time, and use `prev()` to look at the row before:

```kql
SigninLogs
| where ResultType == "0"
| project TimeGenerated, UserPrincipalName, Location, IPAddress
| sort by UserPrincipalName asc, TimeGenerated asc
| extend PrevUser = prev(UserPrincipalName), PrevTime = prev(TimeGenerated), PrevLocation = prev(Location)
| where UserPrincipalName == PrevUser and Location != PrevLocation
| extend Minutes = datetime_diff("minute", TimeGenerated, PrevTime)
| where Minutes < 180
| project UserPrincipalName, PrevTime, PrevLocation, TimeGenerated, Location, IPAddress, Minutes
| sort by PrevTime asc
```

```text
UserPrincipalName | PrevTime             | PrevLocation | TimeGenerated        | Location | IPAddress     | Minutes
------------------+----------------------+--------------+----------------------+----------+---------------+--------
mira@example.org  | 2026-12-04T09:12:40Z | GB           | 2026-12-04T09:55:18Z | BR       | 203.0.113.200 |      43
mira@example.org  | 2026-12-04T09:55:18Z | BR           | 2026-12-04T10:30:17Z | GB       | 198.51.100.10 |      35
kai@example.org   | 2026-12-09T01:45:44Z | US           | 2026-12-09T03:22:52Z | NL       | 203.0.113.45  |      97
(3 rows)
```

The `UserPrincipalName == PrevUser` test matters: all users are sorted into one list, and the first row of each user must not be compared with the last row of the user before.

kai shows up again (Seattle, then the Netherlands 97 minutes later). And mira: London at 09:12, **São Paulo** at 09:55, London again at 10:30.

## Step 5: is mira's sign-in an attack?

Look at the Brazilian sign-in next to mira's usual ones:

```kql
SigninLogs
| where UserPrincipalName == "mira@example.org" and TimeGenerated between (datetime(2026-12-04 08:00) .. datetime(2026-12-04 12:00))
| project TimeGenerated, IPAddress, Location, AppDisplayName, Device = tostring(DeviceDetail.browser), AuthenticationRequirement
| sort by TimeGenerated asc
```

```text
TimeGenerated        | IPAddress     | Location | AppDisplayName               | Device      | AuthenticationRequirement
---------------------+---------------+----------+------------------------------+-------------+---------------------------
2026-12-04T09:12:40Z | 198.51.100.10 | GB       | Office 365 SharePoint Online | Safari 26.1 | singleFactorAuthentication
2026-12-04T09:55:18Z | 203.0.113.200 | BR       | Office 365 SharePoint Online | Safari 26.1 | singleFactorAuthentication
2026-12-04T10:30:17Z | 198.51.100.10 | GB       | Office 365 Exchange Online   | Safari 26.1 | multiFactorAuthentication
2026-12-04T11:38:49Z | 198.51.100.10 | GB       | Office 365 SharePoint Online | Safari 26.1 | singleFactorAuthentication
(4 rows)
```

Same browser, same kind of device, one app, one sign-in, and mira was clearly in London before and after. Two explanations fit:

- **a VPN** or a privacy service that exits in Brazil. Harmless, if company policy allows it.
- **a stolen session token** replayed from Brazil. Token theft (for example through an adversary-in-the-middle phishing page) copies the browser's session, so it looks like the same browser, and it skips the password and MFA altogether.

The logs can't tell these apart. **Ask mira.** That isn't a failure of the hunt; it's what hunting is for: finding the one sign-in worth a two-minute phone call.

## Step 6: where else is the attacker?

Search for the spraying address across every table. Each table calls the IP column something different, so give each part of the `union` its own filter and the same output columns:

```kql
let ip = "203.0.113.45";
union
    (SigninLogs | where IPAddress == ip | project Table = "SigninLogs", Time = TimeGenerated),
    (SecurityEvent | where IpAddress == ip | project Table = "SecurityEvent", Time = TimeGenerated),
    (DeviceNetworkEvents | where RemoteIP == ip | project Table = "DeviceNetworkEvents", Time = Timestamp),
    (Syslog | where SyslogMessage has ip | project Table = "Syslog", Time = TimeGenerated)
| summarize Rows = count(), First = min(Time), Last = max(Time) by Table
```

```text
Table      | Rows | First                | Last
-----------+------+----------------------+---------------------
SigninLogs |   29 | 2026-12-09T03:11:14Z | 2026-12-09T04:47:50Z
(1 row)
```

Only the sign-in logs. The attacker hasn't touched the servers, the laptops or the Linux box from that address. (It's worth searching for the other attackers' addresses the same way; the practice tasks do.)

## Step 7: the containment list

Responders need one row per affected account with what they need to act. `arg_min(TimeGenerated, ...)` keeps the earliest attacker sign-in per account with the columns you list. Here the list of attacker addresses includes mira's Brazilian address, on the assumption that mira says "that wasn't me":

```kql
let attackers = dynamic(["203.0.113.45", "198.51.100.23", "203.0.113.200"]);
SigninLogs
| where IPAddress in (attackers) and ResultType == "0"
| summarize FirstAttackerSignin = arg_min(TimeGenerated, IPAddress, AppDisplayName, ClientAppUsed, AuthenticationRequirement), Signins = count() by UserPrincipalName
| project UserPrincipalName, FirstAttackerSignin, IPAddress, AppDisplayName, ClientAppUsed, AuthenticationRequirement, Signins
| sort by FirstAttackerSignin asc
```

```text
UserPrincipalName | FirstAttackerSignin  | IPAddress     | AppDisplayName               | ClientAppUsed       | AuthenticationRequirement  | Signins
------------------+----------------------+---------------+------------------------------+---------------------+----------------------------+--------
mira@example.org  | 2026-12-04T09:55:18Z | 203.0.113.200 | Office 365 SharePoint Online | Browser             | singleFactorAuthentication |       1
kai@example.org   | 2026-12-09T03:22:52Z | 203.0.113.45  | Office 365 Exchange Online   | Exchange ActiveSync | singleFactorAuthentication |       5
(2 rows)
```

farah isn't on the list: the brute force never succeeded. For kai and (if confirmed) mira, containment in Microsoft Entra means: revoke sessions and refresh tokens, reset the password, check the registered MFA methods for anything the attacker added, review the mailbox for rules and forwarding, and block legacy authentication so ActiveSync can't be used this way again.

## Practice

**1.** Search every table for `198.51.100.23` (the brute-force address), the same way as Step 6.

:::solution
```kql
let ip = "198.51.100.23";
union
    (SigninLogs | where IPAddress == ip | project Table = "SigninLogs", Time = TimeGenerated),
    (SecurityEvent | where IpAddress == ip | project Table = "SecurityEvent", Time = TimeGenerated),
    (DeviceNetworkEvents | where RemoteIP == ip | project Table = "DeviceNetworkEvents", Time = Timestamp),
    (Syslog | where SyslogMessage has ip | project Table = "Syslog", Time = TimeGenerated)
| summarize Rows = count(), First = min(Time), Last = max(Time) by Table
```

```text
Table      | Rows | First                | Last
-----------+------+----------------------+---------------------
SigninLogs |   38 | 2026-12-11T22:00:09Z | 2026-12-11T22:04:14Z
(1 row)
```

Only `SigninLogs` again.
:::

**2.** For every user, count the IP addresses they've successfully signed in from. Which users have more than two?

:::solution
```kql
SigninLogs
| where ResultType == "0"
| summarize IPs = dcount(IPAddress), List = make_set(IPAddress) by UserPrincipalName
| where IPs > 2
| sort by UserPrincipalName asc
```

```text
UserPrincipalName | IPs | List
------------------+-----+-----------------------------------------------
kai@example.org   |   3 | ["192.0.2.40","198.51.100.20","203.0.113.45"]
mira@example.org  |   3 | ["192.0.2.46","198.51.100.10","203.0.113.200"]
(2 rows)
```

Everyone else has at most two: their office and their home. The third address of each of these is the one to explain.
:::

**3.** Find each user's home address: the address outside the three offices that they signed in from most often. (Hint: count per user and IP, then `arg_max()` per user.)

:::solution
```kql
let offices = dynamic(["198.51.100.10", "198.51.100.20", "198.51.100.30"]);
SigninLogs
| where ResultType == "0" and IPAddress !in (offices)
| summarize Signins = count() by UserPrincipalName, IPAddress
| summarize arg_max(Signins, IPAddress) by UserPrincipalName
| sort by UserPrincipalName asc
| take 5
```

```text
UserPrincipalName | Signins | IPAddress
------------------+---------+-----------
ana@example.org   |      17 | 192.0.2.10
ben@example.org   |      22 | 192.0.2.13
chloe@example.org |      21 | 192.0.2.16
dev@example.org   |      28 | 192.0.2.19
elif@example.org  |      15 | 192.0.2.22
(5 rows)
```
:::

**4.** Change the impossible-travel hunt to report the user's **own** local time for each sign-in, using `datetime_utc_to_local()`. Use `"America/Los_Angeles"` for everyone, to keep it simple.

:::solution
```kql
SigninLogs
| where ResultType == "0"
| project TimeGenerated, UserPrincipalName, Location
| sort by UserPrincipalName asc, TimeGenerated asc
| extend PrevUser = prev(UserPrincipalName), PrevTime = prev(TimeGenerated), PrevLocation = prev(Location)
| where UserPrincipalName == PrevUser and Location != PrevLocation and datetime_diff("minute", TimeGenerated, PrevTime) < 180
| extend Local = datetime_utc_to_local(TimeGenerated, "America/Los_Angeles")
| project UserPrincipalName, PrevLocation, Location, TimeGenerated, Local
```

```text
UserPrincipalName | PrevLocation | Location | TimeGenerated        | Local
------------------+--------------+----------+----------------------+---------------------
kai@example.org   | US           | NL       | 2026-12-09T03:22:52Z | 2026-12-08T19:22:52Z
mira@example.org  | GB           | BR       | 2026-12-04T09:55:18Z | 2026-12-04T01:55:18Z
mira@example.org  | BR           | GB       | 2026-12-04T10:30:17Z | 2026-12-04T02:30:17Z
(3 rows)
```
:::

## Project solution

> [!PROJECT]
> **k2-the-stolen-account**: five queries that follow the compromised accounts, with `expected.txt` and the same `check.sh` as before.

```text
k2-the-stolen-account/
├── check.sh
├── expected.txt
└── hunts/
    ├── 01-kai-sessions.kql
    ├── 02-new-country.kql
    ├── 03-impossible-travel.kql
    ├── 04-attacker-ip-everywhere.kql
    └── 05-compromised-accounts.kql
```

```kql
// kai's sign-ins on the day of the spray, grouped into sessions
SigninLogs
| where UserPrincipalName == "kai@example.org"
| where TimeGenerated between (datetime(2026-12-09) .. datetime(2026-12-10))
| sort by TimeGenerated asc
| extend Session = row_window_session(TimeGenerated, 8h, 30m)
| summarize Signins = count(), Start = min(TimeGenerated), End = max(TimeGenerated) by Session, IPAddress, Location, ClientAppUsed
| project Start, End, Signins, IPAddress, Location, ClientAppUsed
| sort by Start asc
```

```text
Start                | End                  | Signins | IPAddress     | Location | ClientAppUsed
---------------------+----------------------+---------+---------------+----------+--------------------
2026-12-09T01:26:54Z | 2026-12-09T01:26:54Z |       1 | 198.51.100.20 | US       | Browser
2026-12-09T01:45:44Z | 2026-12-09T01:45:44Z |       1 | 192.0.2.40    | US       | Browser
2026-12-09T03:22:52Z | 2026-12-09T03:22:52Z |       1 | 203.0.113.45  | NL       | Exchange ActiveSync
2026-12-09T04:14:51Z | 2026-12-09T04:47:50Z |       4 | 203.0.113.45  | NL       | Exchange ActiveSync
2026-12-09T16:54:38Z | 2026-12-09T17:28:43Z |       2 | 198.51.100.20 | US       | Browser
2026-12-09T17:17:30Z | 2026-12-09T17:23:42Z |       2 | 192.0.2.40    | US       | Browser
2026-12-09T23:20:33Z | 2026-12-09T23:20:33Z |       1 | 192.0.2.40    | US       | Browser
2026-12-09T23:51:42Z | 2026-12-09T23:51:42Z |       1 | 192.0.2.40    | US       | Browser
(8 rows)
```

```kql
// Successful sign-ins from a country the user had never used in the first week
let baselineEnd = datetime(2026-12-08);
let Known = SigninLogs
    | where TimeGenerated < baselineEnd and ResultType == "0"
    | distinct UserPrincipalName, Location;
SigninLogs
| where TimeGenerated >= baselineEnd and ResultType == "0"
| join kind=leftanti (Known) on UserPrincipalName, Location
| summarize Signins = count(), First = min(TimeGenerated), IPs = make_set(IPAddress) by UserPrincipalName, Location
| sort by First asc
```

```text
UserPrincipalName | Location | Signins | First                | IPs
------------------+----------+---------+----------------------+-----------------
kai@example.org   | NL       |       5 | 2026-12-09T03:22:52Z | ["203.0.113.45"]
(1 row)
```

```kql
// Two successful sign-ins for one user, from different countries, less than three hours apart
SigninLogs
| where ResultType == "0"
| project TimeGenerated, UserPrincipalName, Location, IPAddress
| sort by UserPrincipalName asc, TimeGenerated asc
| extend PrevUser = prev(UserPrincipalName), PrevTime = prev(TimeGenerated), PrevLocation = prev(Location)
| where UserPrincipalName == PrevUser and Location != PrevLocation
| extend Minutes = datetime_diff("minute", TimeGenerated, PrevTime)
| where Minutes < 180
| project UserPrincipalName, PrevTime, PrevLocation, TimeGenerated, Location, IPAddress, Minutes
| sort by PrevTime asc
```

```text
UserPrincipalName | PrevTime             | PrevLocation | TimeGenerated        | Location | IPAddress     | Minutes
------------------+----------------------+--------------+----------------------+----------+---------------+--------
mira@example.org  | 2026-12-04T09:12:40Z | GB           | 2026-12-04T09:55:18Z | BR       | 203.0.113.200 |      43
mira@example.org  | 2026-12-04T09:55:18Z | BR           | 2026-12-04T10:30:17Z | GB       | 198.51.100.10 |      35
kai@example.org   | 2026-12-09T01:45:44Z | US           | 2026-12-09T03:22:52Z | NL       | 203.0.113.45  |      97
(3 rows)
```

```kql
// Where else does the attacker's address appear?
let ip = "203.0.113.45";
union
    (SigninLogs | where IPAddress == ip | project Table = "SigninLogs", Time = TimeGenerated),
    (SecurityEvent | where IpAddress == ip | project Table = "SecurityEvent", Time = TimeGenerated),
    (DeviceNetworkEvents | where RemoteIP == ip | project Table = "DeviceNetworkEvents", Time = Timestamp),
    (Syslog | where SyslogMessage has ip | project Table = "Syslog", Time = TimeGenerated)
| summarize Rows = count(), First = min(Time), Last = max(Time) by Table
```

```text
Table      | Rows | First                | Last
-----------+------+----------------------+---------------------
SigninLogs |   29 | 2026-12-09T03:11:14Z | 2026-12-09T04:47:50Z
(1 row)
```

```kql
// One row per account that a known attacker address signed in to: what containment needs
let attackers = dynamic(["203.0.113.45", "198.51.100.23", "203.0.113.200"]);
SigninLogs
| where IPAddress in (attackers) and ResultType == "0"
| summarize FirstAttackerSignin = arg_min(TimeGenerated, IPAddress, AppDisplayName, ClientAppUsed, AuthenticationRequirement), Signins = count() by UserPrincipalName
| project UserPrincipalName, FirstAttackerSignin, IPAddress, AppDisplayName, ClientAppUsed, AuthenticationRequirement, Signins
| sort by FirstAttackerSignin asc
```

```text
UserPrincipalName | FirstAttackerSignin  | IPAddress     | AppDisplayName               | ClientAppUsed       | AuthenticationRequirement  | Signins
------------------+----------------------+---------------+------------------------------+---------------------+----------------------------+--------
mira@example.org  | 2026-12-04T09:55:18Z | 203.0.113.200 | Office 365 SharePoint Online | Browser             | singleFactorAuthentication |       1
kai@example.org   | 2026-12-09T03:22:52Z | 203.0.113.45  | Office 365 Exchange Online   | Exchange ActiveSync | singleFactorAuthentication |       5
(2 rows)
```

`expected.txt`:

```text
== 01-kai-sessions.kql ==
Start                | End                  | Signins | IPAddress     | Location | ClientAppUsed
---------------------+----------------------+---------+---------------+----------+--------------------
2026-12-09T01:26:54Z | 2026-12-09T01:26:54Z |       1 | 198.51.100.20 | US       | Browser
2026-12-09T01:45:44Z | 2026-12-09T01:45:44Z |       1 | 192.0.2.40    | US       | Browser
2026-12-09T03:22:52Z | 2026-12-09T03:22:52Z |       1 | 203.0.113.45  | NL       | Exchange ActiveSync
2026-12-09T04:14:51Z | 2026-12-09T04:47:50Z |       4 | 203.0.113.45  | NL       | Exchange ActiveSync
2026-12-09T16:54:38Z | 2026-12-09T17:28:43Z |       2 | 198.51.100.20 | US       | Browser
2026-12-09T17:17:30Z | 2026-12-09T17:23:42Z |       2 | 192.0.2.40    | US       | Browser
2026-12-09T23:20:33Z | 2026-12-09T23:20:33Z |       1 | 192.0.2.40    | US       | Browser
2026-12-09T23:51:42Z | 2026-12-09T23:51:42Z |       1 | 192.0.2.40    | US       | Browser
(8 rows)

== 02-new-country.kql ==
UserPrincipalName | Location | Signins | First                | IPs
------------------+----------+---------+----------------------+-----------------
kai@example.org   | NL       |       5 | 2026-12-09T03:22:52Z | ["203.0.113.45"]
(1 row)

== 03-impossible-travel.kql ==
UserPrincipalName | PrevTime             | PrevLocation | TimeGenerated        | Location | IPAddress     | Minutes
------------------+----------------------+--------------+----------------------+----------+---------------+--------
mira@example.org  | 2026-12-04T09:12:40Z | GB           | 2026-12-04T09:55:18Z | BR       | 203.0.113.200 |      43
mira@example.org  | 2026-12-04T09:55:18Z | BR           | 2026-12-04T10:30:17Z | GB       | 198.51.100.10 |      35
kai@example.org   | 2026-12-09T01:45:44Z | US           | 2026-12-09T03:22:52Z | NL       | 203.0.113.45  |      97
(3 rows)

== 04-attacker-ip-everywhere.kql ==
Table      | Rows | First                | Last
-----------+------+----------------------+---------------------
SigninLogs |   29 | 2026-12-09T03:11:14Z | 2026-12-09T04:47:50Z
(1 row)

== 05-compromised-accounts.kql ==
UserPrincipalName | FirstAttackerSignin  | IPAddress     | AppDisplayName               | ClientAppUsed       | AuthenticationRequirement  | Signins
------------------+----------------------+---------------+------------------------------+---------------------+----------------------------+--------
mira@example.org  | 2026-12-04T09:55:18Z | 203.0.113.200 | Office 365 SharePoint Online | Browser             | singleFactorAuthentication |       1
kai@example.org   | 2026-12-09T03:22:52Z | 203.0.113.45  | Office 365 Exchange Online   | Exchange ActiveSync | singleFactorAuthentication |       5
(2 rows)
```

> [!CHALLENGE]
> The new-country hunt missed mira because the baseline week contained the Brazilian sign-in. Make the baseline stricter: only count a country as "known" for a user if they signed in from it on **at least three different days**. Does mira's Brazil sign-in now count as new? What's the price of the stricter rule?

## Quick reference

| Question | KQL |
|---|---|
| one user's day as sessions | `sort by TimeGenerated asc \| extend S = row_window_session(TimeGenerated, 8h, 30m)` |
| new for this user | `join kind=leftanti (Baseline) on UserPrincipalName, Location` |
| compare with the previous row | `sort by User asc, Time asc \| extend P = prev(Location)` |
| don't compare across users | `where UserPrincipalName == prev(UserPrincipalName)` |
| first row per group, some columns | `summarize arg_min(TimeGenerated, A, B) by User` |
| one value in many tables | `union` of filtered parts with the same `project` |
| user's local time | `datetime_utc_to_local(TimeGenerated, "Europe/London")` |

## Self-check

1. Why didn't kai notice the attacker?
2. What does `join kind=leftanti` keep?
3. Why did the new-country hunt miss mira?
4. Why must the impossible-travel query check `UserPrincipalName == PrevUser`?
5. Why can a stolen session token look like the same browser as the real user?

:::answer
1. A stolen password doesn't lock the owner out. kai kept signing in normally, and the attacker used a different client (ActiveSync) that kai never sees.
2. The rows of the left table that have no matching row in the right table.
3. The baseline week included mira's Brazilian sign-in, so Brazil became a "known" country for mira.
4. Because all users are sorted into one list; without the check, the first sign-in of each user is compared with the last sign-in of the previous user.
5. The token is copied from the real browser's session, so whatever the service records about that session (browser, device) can match the user's own, and no password or MFA prompt is involved.
:::
