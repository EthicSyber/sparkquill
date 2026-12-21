---
title: "K5: SSH on Linux"
group: "Part 3: Endpoints and servers"
summary: Hunt through Linux syslog for an SSH brute force against a web server - parsing free-text messages with parse and parse-where, invalid users versus wrong passwords, the login that finally worked, and what the account did with sudo.
---
## What you'll investigate

The company's web server, `web-01`, runs Linux, and its logs go to the `Syslog` table. On the morning of 14 December an admin notices that `/etc/shadow`, the file that holds the server's password hashes, was read by `sudo` in the middle of the night. Nobody on the team was working then. In this module you'll find out who it was, how they got in, and whether it could have been spotted while it happened.

Windows logs come with an event ID and a column for each detail. Linux logs are mostly **free text**: one line of a message per event, written for people to read. Most of this module is about turning that text into columns you can count, group and join.

The project, **k5-ssh-on-linux**, is seven queries that go from "what's in these logs?" to a three-line timeline of the break-in.

## What you'll learn

- the `Syslog` table: `Computer`, `Facility`, `SeverityLevel`, `ProcessName` and `SyslogMessage`
- what `sshd` writes for a wrong password, a user that doesn't exist, and a successful login
- `parse` and `parse-where` for messages with a fixed shape, and `extract()` for the rest
- `parse kind=regex`, and the one mistake that silently breaks it
- success after failures with a time-bounded `join`, and a **first-seen** check: a login method an account had never used
- `sudo` lines, and joining them to the login that came before

## Step 1: what's in the Linux logs?

Before searching for anything, look at what the table holds. One row per server, facility, program and severity:

```kql
Syslog
| summarize Rows = count(), First = min(TimeGenerated), Last = max(TimeGenerated)
    by Computer, Facility, ProcessName, SeverityLevel
| sort by Rows desc
```

```text
Computer | Facility | ProcessName | SeverityLevel | Rows | First                | Last
---------+----------+-------------+---------------+------+----------------------+---------------------
web-01   | auth     | sshd        | info          |  202 | 2026-12-01T01:19:34Z | 2026-12-14T22:10:46Z
web-01   | daemon   | systemd     | info          |   14 | 2026-12-01T06:25:00Z | 2026-12-14T06:25:00Z
web-01   | authpriv | sudo        | notice        |    1 | 2026-12-13T02:18:39Z | 2026-12-13T02:18:39Z
(3 rows)
```

Three programs on one server:

- **`sshd`**, the SSH server, logs every login attempt to the `auth` facility.
- **`systemd`** starts the daily update job at 06:25.
- **`sudo`** logs each command run with someone else's rights, to `authpriv`. There's exactly **one** in two weeks, at 02:18 on 13 December. That's the one the admin found.

`Facility` says which part of the system wrote the line, and `SeverityLevel` how serious it thought it was. Neither tells you much here: a successful attack is logged at `info`, like everything else.

## Step 2: reading sshd's messages

Group the `sshd` messages by their first two words to see every kind there is:

```kql
Syslog
| where ProcessName == "sshd"
| summarize Count = count(), Example = take_any(SyslogMessage) by Kind = extract(@"^(\w+ \w+)", 1, SyslogMessage)
```

```text
Kind               | Count | Example
-------------------+-------+------------------------------------------------------------------------------------------------------------------------
Accepted publickey |    61 | Accepted publickey for omar from 192.0.2.52 port 50095 ssh2: ED25519 SHA256:NqZMhK1XDscP1B2y7DLlG2H5GUWStjnhkYal2bIjbgo
Invalid user       |    86 | Invalid user ubuntu from 203.0.113.119 port 42239
Failed password    |    54 | Failed password for root from 198.51.100.66 port 59556 ssh2
Accepted password  |     1 | Accepted password for deploy from 198.51.100.66 port 51122 ssh2
(4 rows)
```

Four kinds, and each means something different:

| Message | Means |
|---|---|
| `Accepted publickey for omar from ...` | a login with an SSH key: the normal way in |
| `Accepted password for ...` | a login with a password |
| `Failed password for root from ...` | the account exists, the password was wrong |
| `Invalid user admin from ...` | there's no such account; whoever it was is **guessing names** |

`Invalid user` is a strong sign of an automated attack: real users know their own user names.

## Step 3: parse and parse-where

The `Failed` and `Accepted` lines have the same shape: a result, a method, `for` a user, `from` an address, `port` a number. `parse` describes that shape as text and column names in turn, and takes each column from between the bits of text around it:

```kql
Syslog
| where ProcessName == "sshd"
| parse SyslogMessage with Result:string " " Method:string " for " User:string " from " SourceIP:string " port " Port:int " " Protocol:string
| summarize Events = count() by Result, Method
```

```text
Result   | Method    | Events
---------+-----------+-------
Accepted | publickey |     61
         |           |     86
Failed   | password  |     54
Accepted | password  |      1
(4 rows)
```

The 86 `Invalid user` lines don't have that shape, so `parse` gives them empty columns: the row with no `Result`. They're still there, which is easy to miss in a bigger query. **`parse-where`** keeps only the rows that match:

```kql
Syslog
| where ProcessName == "sshd"
| parse-where SyslogMessage with "Invalid user " User:string " from " SourceIP:string " port " Port:int
| summarize Attempts = count(), Sources = dcount(SourceIP) by User
| sort by Attempts desc
```

```text
User   | Attempts | Sources
-------+----------+--------
admin  |       31 |       9
git    |       18 |       1
pi     |       11 |       9
ubuntu |       10 |       8
oracle |        8 |       5
test   |        8 |       7
(6 rows)
```

`admin`, `pi`, `ubuntu`, `oracle` and `test` are the names every internet scanner tries. `git` is different: one source, 18 times. Keep that in mind.

> [!TIP]
> Use `parse` when every row has the shape and you want to keep them all, and `parse-where` when only some do and you want just those. See [parsing strings](/kql-reference/parsing-strings) for `parse` with `*` to skip text you don't need.

## Step 4: one query for every shape

`parse kind=regex` lets the text between the columns be a regular expression, so one pattern can cover both shapes. A tempting way to write "either `password for` or `user`" is with a group in brackets:

```kql
Syslog
| where ProcessName == "sshd"
| parse kind=regex flags=U SyslogMessage with Verb:string " (" Method:string " for |user )" User:string " from " SourceIP:string " port " Port:int "( |$)"
| summarize Events = count() by Verb, Method
```

```text
Verb | Method | Events
-----+--------+-------
     |        |    202
(1 row)
```

Every column is empty, for all 202 rows, and there's no error. `parse kind=regex` turns each **column** into a capturing group of its own, so extra brackets of yours shift every capture along, and nothing lines up. Use non-capturing groups `(?: ... )` for your own, or, simpler and clearer, take each field with `extract()` and decide the result with `case()`:

```kql
Syslog
| where ProcessName == "sshd"
| extend Result = case(SyslogMessage startswith "Accepted ", "success",
                       SyslogMessage startswith "Failed ", "failure",
                       SyslogMessage startswith "Invalid user ", "no such user",
                       "other"),
         Method = extract(@"^(?:Accepted|Failed) (\w+) for ", 1, SyslogMessage),
         User = extract(@" (?:for|user) (\S+) from ", 1, SyslogMessage),
         SourceIP = extract(@" from (\S+) port ", 1, SyslogMessage)
| summarize Events = count(), Sources = dcount(SourceIP), Users = array_sort_asc(make_set(User)) by Result, Method
| sort by Events desc
```

```text
Result       | Method    | Events | Sources | Users
-------------+-----------+--------+---------+----------------------------------------------
no such user |           |     86 |      19 | ["admin","git","oracle","pi","test","ubuntu"]
success      | publickey |     61 |       3 | ["ana","deploy","omar"]
failure      | password  |     54 |       1 | ["deploy","root","www-data"]
success      | password  |      1 |       1 | ["deploy"]
(4 rows)
```

Now every line has the same columns, whatever its shape. Notice two rows:

- 54 failed passwords, all from **one** source, against three real accounts.
- **One** successful password login, for `deploy`. Every other login in two weeks used a key.

> [!NOTE]
> `case()` ends with a default (`"other"`). If `sshd` starts writing a message you didn't expect, it shows up as `other` instead of disappearing, and you'll notice it in a summary like this one.

## Step 5: the brute force

Count failures (wrong passwords and unknown users together) per source and ten-minute window, on every server:

```kql
let minFailures = 20;
Syslog
| where ProcessName == "sshd" and SyslogMessage has_any ("Failed password", "Invalid user")
| extend User = extract(@" (?:for|user) (\S+) from ", 1, SyslogMessage),
         SourceIP = extract(@" from (\S+) port ", 1, SyslogMessage),
         RealUser = SyslogMessage startswith "Failed"
| summarize Failures = count(), NoSuchUser = countif(not(RealUser)),
            RealUsers = array_sort_asc(make_set_if(User, RealUser)), FakeUsers = array_sort_asc(make_set_if(User, not(RealUser))),
            First = min(TimeGenerated), Last = max(TimeGenerated)
    by Computer, SourceIP, Window = bin(TimeGenerated, 10m)
| where Failures >= minFailures
| project Computer, SourceIP, Window, Failures, NoSuchUser, RealUsers, FakeUsers, First, Last
```

```text
Computer | SourceIP      | Window               | Failures | NoSuchUser | RealUsers                    | FakeUsers       | First                | Last
---------+---------------+----------------------+----------+------------+------------------------------+-----------------+----------------------+---------------------
web-01   | 198.51.100.66 | 2026-12-13T02:10:00Z |       90 |         36 | ["deploy","root","www-data"] | ["admin","git"] | 2026-12-13T02:14:02Z | 2026-12-13T02:17:56Z
(1 row)
```

`198.51.100.66`: 90 failures in under four minutes, cycling through five user names, a guess every two or three seconds. The 18 scanners in `203.0.113.0/24` never come close to the threshold: a couple of guesses each, spread over two weeks. That's background noise on any server with SSH open to the internet.

`make_set_if()` splits the names into ones that exist on the server and ones that don't. The attacker knew, or guessed well, that `deploy` and `www-data` exist: those are common names on web servers.

## Step 6: the login that worked

The question after any brute force: did it succeed? Join each successful login to failures from the same source on the same server in the hour before it:

```kql
let Logins = Syslog
    | where ProcessName == "sshd"
    | extend Result = case(SyslogMessage startswith "Accepted ", "success", "failure"),
             Method = extract(@"^Accepted (\w+) for ", 1, SyslogMessage),
             User = extract(@" (?:for|user) (\S+) from ", 1, SyslogMessage),
             SourceIP = extract(@" from (\S+) port ", 1, SyslogMessage);
Logins
| where Result == "success"
| join kind=inner (Logins | where Result == "failure") on Computer, SourceIP
| where TimeGenerated1 between (TimeGenerated - 1h .. TimeGenerated)
| summarize FailuresBefore = count(), FirstFailure = min(TimeGenerated1) by TimeGenerated, Computer, User, Method, SourceIP
| where FailuresBefore >= 20
```

```text
TimeGenerated        | Computer | User   | Method   | SourceIP      | FailuresBefore | FirstFailure
---------------------+----------+--------+----------+---------------+----------------+---------------------
2026-12-13T02:17:59Z | web-01   | deploy | password | 198.51.100.66 |             90 | 2026-12-13T02:14:02Z
(1 row)
```

At 02:17:59, three seconds after the last failure, `deploy` logged in **with a password** from the attacker's address. In a `join`, columns with the same name on both sides get a `1` added on the right, which is why the failure's time is `TimeGenerated1`.

There's a second way to see it, which doesn't need the failures at all. `deploy` had logged in 18 times in two weeks, always with a key. A method an account has never used before is worth a look whoever it is:

```kql
let Successes = Syslog
    | where ProcessName == "sshd" and SyslogMessage startswith "Accepted "
    | extend Method = extract(@"^Accepted (\w+) for ", 1, SyslogMessage),
             User = extract(@" for (\S+) from ", 1, SyslogMessage),
             SourceIP = extract(@" from (\S+) port ", 1, SyslogMessage);
Successes
| summarize FirstUse = min(TimeGenerated), Uses = count(), From = array_sort_asc(make_set(SourceIP)) by Computer, User, Method
| join kind=inner (Successes | summarize FirstLogin = min(TimeGenerated), Logins = count() by Computer, User) on Computer, User
| where FirstUse > FirstLogin + 7d
| project Computer, User, Method, FirstUse, Uses, From, FirstLogin, Logins
```

```text
Computer | User   | Method   | FirstUse             | Uses | From              | FirstLogin           | Logins
---------+--------+----------+----------------------+------+-------------------+----------------------+-------
web-01   | deploy | password | 2026-12-13T02:17:59Z |    1 | ["198.51.100.66"] | 2026-12-02T17:31:48Z |     19
(1 row)
```

This is a **first-seen** check: it learns what's normal from the data (here, a week of history before anything counts as new) instead of a fixed list. It would have caught a single lucky guess too, which no threshold can. [K8](/tracks/kql-hunting/k08-baselines-and-anomalies) builds a whole set of these.

## Step 7: what they did as root

`sudo` writes one line per command, with fields separated by ` ; `:

```kql
Syslog
| where ProcessName == "sudo"
| parse-where SyslogMessage with User:string " : TTY=" Tty:string " ; PWD=" Folder:string " ; USER=" RunAs:string " ; COMMAND=" Command:string
| project TimeGenerated, Computer, User, RunAs, Folder, Command
```

```text
TimeGenerated        | Computer | User   | RunAs | Folder       | Command
---------------------+----------+--------+-------+--------------+-------------------------
2026-12-13T02:18:39Z | web-01   | deploy | root  | /home/deploy | /usr/bin/cat /etc/shadow
(1 row)
```

Forty seconds after logging in, `deploy` ran `cat /etc/shadow` as `root`. So `deploy` could use `sudo`, and the attacker went straight for the password hashes, to crack them offline and get into more accounts, here and on any server where people reuse passwords.

Put the three steps into one timeline with `union`:

```kql
let host = "web-01";
let attacker = "198.51.100.66";
let Ssh = Syslog | where Computer == host and ProcessName == "sshd" and SyslogMessage has attacker;
union
    (Ssh | where SyslogMessage !startswith "Accepted"
        | summarize Time = min(TimeGenerated), N = count(), Last = max(TimeGenerated),
                    Users = array_sort_asc(make_set(extract(@" (?:for|user) (\S+) from ", 1, SyslogMessage)))
        | project Time, Step = "brute force",
                  Detail = strcat(N, " failures until ", format_datetime(Last, "HH:mm:ss"), ", users ", strcat_array(Users, ", "))),
    (Ssh | where SyslogMessage startswith "Accepted"
        | project Time = TimeGenerated, Step = "login", Detail = SyslogMessage),
    (Syslog | where Computer == host and ProcessName == "sudo" and TimeGenerated > datetime(2026-12-13 02:00)
        | project Time = TimeGenerated, Step = "sudo", Detail = SyslogMessage)
| sort by Time asc
```

```text
Time                 | Step        | Detail
---------------------+-------------+-------------------------------------------------------------------------------------
2026-12-13T02:14:02Z | brute force | 90 failures until 02:17:56, users admin, deploy, git, root, www-data
2026-12-13T02:17:59Z | login       | Accepted password for deploy from 198.51.100.66 port 51122 ssh2
2026-12-13T02:18:39Z | sudo        | deploy : TTY=pts/0 ; PWD=/home/deploy ; USER=root ; COMMAND=/usr/bin/cat /etc/shadow
(3 rows)
```

Four minutes from first guess to password hashes. The response: lock `deploy` and change its password, remove password logins from SSH altogether (`PasswordAuthentication no`, keys only), treat every password in `/etc/shadow` as stolen and change them all, check what else `deploy` could reach, and look for anything the attacker left behind, like a new SSH key in `~deploy/.ssh/authorized_keys` or a cron job. The logs show no more `sudo`, but a root shell can do a lot without it.

> [!WARNING]
> An attacker with root can edit the server's own logs. These rows were safe because they'd already been sent to the workspace, which is the reason to forward logs off a server as they're written, not once a day.

## Practice

**1.** How many different sources tried user names that don't exist, over the two weeks, and which source tried the most?

:::solution
```kql
Syslog
| where ProcessName == "sshd"
| parse-where SyslogMessage with "Invalid user " User:string " from " SourceIP:string " port " *
| summarize Attempts = count(), Names = dcount(User) by SourceIP
| sort by Attempts desc
| take 3
```

```text
SourceIP      | Attempts | Names
--------------+----------+------
198.51.100.66 |       36 |     2
203.0.113.111 |        6 |     4
203.0.113.116 |        5 |     3
(3 rows)
```

19 sources (`dcount(SourceIP)` without the `by` would tell you). `198.51.100.66` tried 36 times, six times as many as the busiest scanner.
:::

**2.** Show the attack minute by minute: failures per minute from `198.51.100.66`. Was the pace steady?

:::solution
```kql
Syslog
| where ProcessName == "sshd" and SyslogMessage has "198.51.100.66" and SyslogMessage !startswith "Accepted"
| summarize Failures = count() by Minute = bin(TimeGenerated, 1m)
| sort by Minute asc
```

```text
Minute               | Failures
---------------------+---------
2026-12-13T02:14:00Z |       22
2026-12-13T02:15:00Z |       24
2026-12-13T02:16:00Z |       20
2026-12-13T02:17:00Z |       24
(4 rows)
```

Between 20 and 24 a minute, every minute: a script, not a person.
:::

**3.** For each account with SSH key logins, list the addresses it logged in from. Would a new address for `ana` stand out?

:::solution
```kql
Syslog
| where ProcessName == "sshd" and SyslogMessage startswith "Accepted publickey"
| parse SyslogMessage with "Accepted publickey for " User:string " from " SourceIP:string " port " *
| summarize Logins = count(), Sources = make_set(SourceIP) by User
```

```text
User   | Logins | Sources
-------+--------+---------------
omar   |     25 | ["192.0.2.52"]
ana    |     18 | ["192.0.2.10"]
deploy |     18 | ["192.0.2.50"]
(3 rows)
```

Each account always uses one address. Yes: the first-seen idea from Step 6 works for addresses as well as methods.
:::

## Project solution

> [!PROJECT]
> **k5-ssh-on-linux**: the break-in on `web-01` as seven queries, with `expected.txt` and `check.sh`.

```text
k5-ssh-on-linux/
├── check.sh
├── expected.txt
└── hunts/
    ├── 01-what-syslog-holds.kql
    ├── 02-sshd-outcomes.kql
    ├── 03-brute-force.kql
    ├── 04-success-after-failures.kql
    ├── 05-new-login-method.kql
    ├── 06-sudo-after-login.kql
    └── 07-timeline.kql
```

```kql
// What the Linux logs contain: one row per server, facility, program and severity
Syslog
| summarize Rows = count(), First = min(TimeGenerated), Last = max(TimeGenerated)
    by Computer, Facility, ProcessName, SeverityLevel
| sort by Rows desc
```

```text
Computer | Facility | ProcessName | SeverityLevel | Rows | First                | Last
---------+----------+-------------+---------------+------+----------------------+---------------------
web-01   | auth     | sshd        | info          |  202 | 2026-12-01T01:19:34Z | 2026-12-14T22:10:46Z
web-01   | daemon   | systemd     | info          |   14 | 2026-12-01T06:25:00Z | 2026-12-14T06:25:00Z
web-01   | authpriv | sudo        | notice        |    1 | 2026-12-13T02:18:39Z | 2026-12-13T02:18:39Z
(3 rows)
```

```kql
// Every sshd message as columns: what happened, how, to which user, from where
Syslog
| where ProcessName == "sshd"
| extend Result = case(SyslogMessage startswith "Accepted ", "success",
                       SyslogMessage startswith "Failed ", "failure",
                       SyslogMessage startswith "Invalid user ", "no such user",
                       "other"),
         Method = extract(@"^(?:Accepted|Failed) (\w+) for ", 1, SyslogMessage),
         User = extract(@" (?:for|user) (\S+) from ", 1, SyslogMessage),
         SourceIP = extract(@" from (\S+) port ", 1, SyslogMessage)
| summarize Events = count(), Sources = dcount(SourceIP), Users = array_sort_asc(make_set(User)) by Result, Method
| sort by Events desc
```

```text
Result       | Method    | Events | Sources | Users
-------------+-----------+--------+---------+----------------------------------------------
no such user |           |     86 |      19 | ["admin","git","oracle","pi","test","ubuntu"]
success      | publickey |     61 |       3 | ["ana","deploy","omar"]
failure      | password  |     54 |       1 | ["deploy","root","www-data"]
success      | password  |      1 |       1 | ["deploy"]
(4 rows)
```

```kql
// SSH brute force: one source with 20 or more failures in ten minutes, on any server
let minFailures = 20;
Syslog
| where ProcessName == "sshd" and SyslogMessage has_any ("Failed password", "Invalid user")
| extend User = extract(@" (?:for|user) (\S+) from ", 1, SyslogMessage),
         SourceIP = extract(@" from (\S+) port ", 1, SyslogMessage),
         RealUser = SyslogMessage startswith "Failed"
| summarize Failures = count(), NoSuchUser = countif(not(RealUser)),
            RealUsers = array_sort_asc(make_set_if(User, RealUser)), FakeUsers = array_sort_asc(make_set_if(User, not(RealUser))),
            First = min(TimeGenerated), Last = max(TimeGenerated)
    by Computer, SourceIP, Window = bin(TimeGenerated, 10m)
| where Failures >= minFailures
| project Computer, SourceIP, Window, Failures, NoSuchUser, RealUsers, FakeUsers, First, Last
| sort by First asc
```

```text
Computer | SourceIP      | Window               | Failures | NoSuchUser | RealUsers                    | FakeUsers       | First                | Last
---------+---------------+----------------------+----------+------------+------------------------------+-----------------+----------------------+---------------------
web-01   | 198.51.100.66 | 2026-12-13T02:10:00Z |       90 |         36 | ["deploy","root","www-data"] | ["admin","git"] | 2026-12-13T02:14:02Z | 2026-12-13T02:17:56Z
(1 row)
```

```kql
// A successful SSH login from a source that failed at least 20 times in the hour before
let Logins = Syslog
    | where ProcessName == "sshd"
    | extend Result = case(SyslogMessage startswith "Accepted ", "success", "failure"),
             Method = extract(@"^Accepted (\w+) for ", 1, SyslogMessage),
             User = extract(@" (?:for|user) (\S+) from ", 1, SyslogMessage),
             SourceIP = extract(@" from (\S+) port ", 1, SyslogMessage);
Logins
| where Result == "success"
| join kind=inner (Logins | where Result == "failure") on Computer, SourceIP
| where TimeGenerated1 between (TimeGenerated - 1h .. TimeGenerated)
| summarize FailuresBefore = count(), FirstFailure = min(TimeGenerated1) by TimeGenerated, Computer, User, Method, SourceIP
| where FailuresBefore >= 20
```

```text
TimeGenerated        | Computer | User   | Method   | SourceIP      | FailuresBefore | FirstFailure
---------------------+----------+--------+----------+---------------+----------------+---------------------
2026-12-13T02:17:59Z | web-01   | deploy | password | 198.51.100.66 |             90 | 2026-12-13T02:14:02Z
(1 row)
```

```kql
// An account signing in a way it had never used before, after a week of history
// (deploy always uses a key, until 13 December)
let Successes = Syslog
    | where ProcessName == "sshd" and SyslogMessage startswith "Accepted "
    | extend Method = extract(@"^Accepted (\w+) for ", 1, SyslogMessage),
             User = extract(@" for (\S+) from ", 1, SyslogMessage),
             SourceIP = extract(@" from (\S+) port ", 1, SyslogMessage);
Successes
| summarize FirstUse = min(TimeGenerated), Uses = count(), From = array_sort_asc(make_set(SourceIP)) by Computer, User, Method
| join kind=inner (Successes | summarize FirstLogin = min(TimeGenerated), Logins = count() by Computer, User) on Computer, User
| where FirstUse > FirstLogin + 7d
| project Computer, User, Method, FirstUse, Uses, From, FirstLogin, Logins
```

```text
Computer | User   | Method   | FirstUse             | Uses | From              | FirstLogin           | Logins
---------+--------+----------+----------------------+------+-------------------+----------------------+-------
web-01   | deploy | password | 2026-12-13T02:17:59Z |    1 | ["198.51.100.66"] | 2026-12-02T17:31:48Z |     19
(1 row)
```

```kql
// sudo within an hour of a password login: who ran what as whom
let Logins = Syslog
    | where ProcessName == "sshd" and SyslogMessage startswith "Accepted password"
    | parse SyslogMessage with "Accepted password for " User:string " from " SourceIP:string " port " *
    | project LoginTime = TimeGenerated, Computer, User, SourceIP;
Syslog
| where ProcessName == "sudo"
| parse-where SyslogMessage with User:string " : TTY=" Tty:string " ; PWD=" Folder:string " ; USER=" RunAs:string " ; COMMAND=" Command:string
| join kind=inner (Logins) on Computer, User
| where TimeGenerated between (LoginTime .. LoginTime + 1h)
| project LoginTime, SourceIP, SudoTime = TimeGenerated, Computer, User, RunAs, Command
```

```text
LoginTime            | SourceIP      | SudoTime             | Computer | User   | RunAs | Command
---------------------+---------------+----------------------+----------+--------+-------+-------------------------
2026-12-13T02:17:59Z | 198.51.100.66 | 2026-12-13T02:18:39Z | web-01   | deploy | root  | /usr/bin/cat /etc/shadow
(1 row)
```

```kql
// The break-in on web-01 as one timeline
let host = "web-01";
let attacker = "198.51.100.66";
let Ssh = Syslog | where Computer == host and ProcessName == "sshd" and SyslogMessage has attacker;
union
    (Ssh | where SyslogMessage !startswith "Accepted"
        | summarize Time = min(TimeGenerated), N = count(), Last = max(TimeGenerated),
                    Users = array_sort_asc(make_set(extract(@" (?:for|user) (\S+) from ", 1, SyslogMessage)))
        | project Time, Step = "brute force",
                  Detail = strcat(N, " failures until ", format_datetime(Last, "HH:mm:ss"), ", users ", strcat_array(Users, ", "))),
    (Ssh | where SyslogMessage startswith "Accepted"
        | project Time = TimeGenerated, Step = "login", Detail = SyslogMessage),
    (Syslog | where Computer == host and ProcessName == "sudo" and TimeGenerated > datetime(2026-12-13 02:00)
        | project Time = TimeGenerated, Step = "sudo", Detail = SyslogMessage)
| sort by Time asc
```

```text
Time                 | Step        | Detail
---------------------+-------------+-------------------------------------------------------------------------------------
2026-12-13T02:14:02Z | brute force | 90 failures until 02:17:56, users admin, deploy, git, root, www-data
2026-12-13T02:17:59Z | login       | Accepted password for deploy from 198.51.100.66 port 51122 ssh2
2026-12-13T02:18:39Z | sudo        | deploy : TTY=pts/0 ; PWD=/home/deploy ; USER=root ; COMMAND=/usr/bin/cat /etc/shadow
(3 rows)
```

`expected.txt`:

```text
== 01-what-syslog-holds.kql ==
Computer | Facility | ProcessName | SeverityLevel | Rows | First                | Last
---------+----------+-------------+---------------+------+----------------------+---------------------
web-01   | auth     | sshd        | info          |  202 | 2026-12-01T01:19:34Z | 2026-12-14T22:10:46Z
web-01   | daemon   | systemd     | info          |   14 | 2026-12-01T06:25:00Z | 2026-12-14T06:25:00Z
web-01   | authpriv | sudo        | notice        |    1 | 2026-12-13T02:18:39Z | 2026-12-13T02:18:39Z
(3 rows)

== 02-sshd-outcomes.kql ==
Result       | Method    | Events | Sources | Users
-------------+-----------+--------+---------+----------------------------------------------
no such user |           |     86 |      19 | ["admin","git","oracle","pi","test","ubuntu"]
success      | publickey |     61 |       3 | ["ana","deploy","omar"]
failure      | password  |     54 |       1 | ["deploy","root","www-data"]
success      | password  |      1 |       1 | ["deploy"]
(4 rows)

== 03-brute-force.kql ==
Computer | SourceIP      | Window               | Failures | NoSuchUser | RealUsers                    | FakeUsers       | First                | Last
---------+---------------+----------------------+----------+------------+------------------------------+-----------------+----------------------+---------------------
web-01   | 198.51.100.66 | 2026-12-13T02:10:00Z |       90 |         36 | ["deploy","root","www-data"] | ["admin","git"] | 2026-12-13T02:14:02Z | 2026-12-13T02:17:56Z
(1 row)

== 04-success-after-failures.kql ==
TimeGenerated        | Computer | User   | Method   | SourceIP      | FailuresBefore | FirstFailure
---------------------+----------+--------+----------+---------------+----------------+---------------------
2026-12-13T02:17:59Z | web-01   | deploy | password | 198.51.100.66 |             90 | 2026-12-13T02:14:02Z
(1 row)

== 05-new-login-method.kql ==
Computer | User   | Method   | FirstUse             | Uses | From              | FirstLogin           | Logins
---------+--------+----------+----------------------+------+-------------------+----------------------+-------
web-01   | deploy | password | 2026-12-13T02:17:59Z |    1 | ["198.51.100.66"] | 2026-12-02T17:31:48Z |     19
(1 row)

== 06-sudo-after-login.kql ==
LoginTime            | SourceIP      | SudoTime             | Computer | User   | RunAs | Command
---------------------+---------------+----------------------+----------+--------+-------+-------------------------
2026-12-13T02:17:59Z | 198.51.100.66 | 2026-12-13T02:18:39Z | web-01   | deploy | root  | /usr/bin/cat /etc/shadow
(1 row)

== 07-timeline.kql ==
Time                 | Step        | Detail
---------------------+-------------+-------------------------------------------------------------------------------------
2026-12-13T02:14:02Z | brute force | 90 failures until 02:17:56, users admin, deploy, git, root, www-data
2026-12-13T02:17:59Z | login       | Accepted password for deploy from 198.51.100.66 port 51122 ssh2
2026-12-13T02:18:39Z | sudo        | deploy : TTY=pts/0 ; PWD=/home/deploy ; USER=root ; COMMAND=/usr/bin/cat /etc/shadow
(3 rows)
```

> [!CHALLENGE]
> The same attack, seen from the other side, is in [S4](/tracks/sql-foundations/s04-auth-log-hunt) (SQL) and [N4](/tracks/nosql-foundations/n04-ssh-log-hunt) (MongoDB). Pick one and compare: which steps were easier in KQL, and which were easier there?

## Quick reference

| Question | KQL |
|---|---|
| what's in the logs? | `summarize count() by Computer, Facility, ProcessName, SeverityLevel` |
| fixed-shape text to columns | `parse Msg with "text " Col:type " more text " Col2:type` |
| only the rows with that shape | `parse-where` |
| skip the rest of the line | end the pattern with `*` |
| one field by regex | `extract(@"from (\S+) port", 1, Msg)` |
| a label from several shapes | `case(Msg startswith "A", "a", Msg startswith "B", "b", "other")` |
| regex parse with your own groups | `(?: ... )`, never `( ... )` |
| failures and successes as sets | `make_set_if(User, Condition)` |
| something new for this account | first use per account and value, compared with the account's first event |

## Self-check

1. What's the difference between `Failed password for root` and `Invalid user admin`?
2. When do you choose `parse-where` over `parse`?
3. Why did the `parse kind=regex` query with `( ... | ... )` return empty columns?
4. Why does Step 6 show two different hunts for the same login?
5. Why does it matter that these logs left the server before the attacker became root?

:::answer
1. The first is a wrong password for an account that exists; the second is an attempt on an account that doesn't. Lots of the second kind means someone is guessing names, which real users never need to.
2. When only some rows have the shape you describe, and you want only those. `parse` keeps every row and leaves empty columns where the shape doesn't match.
3. `parse kind=regex` turns every column into a capturing group, so a capturing group of your own shifts which group goes to which column. Use `(?: ... )` for your own groups.
4. They catch different things. Success after failures needs a brute force first; the first-seen method check catches an account behaving unlike itself even after one lucky guess, or with a stolen password.
5. Root can change or delete the server's own log files. Logs already sent to the workspace are out of the attacker's reach, so they still tell the truth.
:::
