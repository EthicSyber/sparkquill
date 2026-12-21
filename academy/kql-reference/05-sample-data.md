---
title: The sample data
group: Start here
summary: Six tables shaped like the real Microsoft Sentinel and Defender tables - sign-ins, Windows security events, process starts, network connections, registry changes and Linux syslog - covering two weeks at a small company, and how to load them.
---
Every example on this shelf and in the [KQL threat hunting](/tracks/kql-hunting) track runs against the same data: two weeks of logs (from 1 December 2026 to the early hours of 15 December, in UTC) from a small, made-up company whose domain is `example.org`. The tables have the names and the most useful columns of the real ones, so a query you write here runs in Sentinel or Defender with little or no change.

```kql
union withsource = Table SigninLogs, SecurityEvent, DeviceProcessEvents, DeviceNetworkEvents, DeviceRegistryEvents, Syslog
| summarize Rows = count() by Table
| sort by Table asc
```

```text
Table                | Rows
---------------------+-----
DeviceNetworkEvents  | 2341
DeviceProcessEvents  |  763
DeviceRegistryEvents |   13
SecurityEvent        | 1011
SigninLogs           | 1469
Syslog               |  217
(6 rows)
```

Most of it is ordinary work: people signing in to email and Teams, admins logging on to servers, browsers and Office starting up. A few attacks are hidden in it too. The [threat hunting](/kql-reference/hunting-sign-in-attacks) pages and the track find them, so try not to go looking for the answers here.

> [!NOTE]
> Every IP address in the data is either a private address (`10.x.x.x`) or one of the documentation ranges set aside by RFC 5737 (`192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`), and every domain ends in `example.org`, `example.com` or `example.net`. None of them belong to anyone real.

## The tables

### SigninLogs

Microsoft Entra ID (Azure AD) sign-ins: who signed in, to which app, from where, and whether it worked. 25 users, `ana@example.org` to `zane@example.org`.

```kql
SigninLogs
| getschema
| project ColumnName, ColumnType
```

```text
ColumnName                | ColumnType
--------------------------+-----------
TimeGenerated             | datetime
UserPrincipalName         | string
AppDisplayName            | string
IPAddress                 | string
Location                  | string
ResultType                | string
ResultDescription         | string
ClientAppUsed             | string
UserAgent                 | string
ConditionalAccessStatus   | string
AuthenticationRequirement | string
DeviceDetail              | dynamic
LocationDetails           | dynamic
(13 rows)
```

`ResultType` is a **string**: `"0"` means success, and anything else is an error code. The ones in this data:

```kql
SigninLogs
| summarize Count = count() by ResultType, ResultDescription
| sort by Count desc
```

```text
ResultType | ResultDescription                                                                                    | Count
-----------+------------------------------------------------------------------------------------------------------+------
0          |                                                                                                      |  1307
50126      | Error validating credentials due to invalid username or password.                                    |   117
50140      | This error occurred due to 'Keep me signed in' interrupt when the user was signing in.               |    36
50053      | The account is locked, you've tried to sign in too many times with an incorrect user ID or password. |     8
50057      | The user account is disabled.                                                                        |     1
(5 rows)
```

`DeviceDetail` and `LocationDetails` are `dynamic` (JSON) columns, as in the real table. See [dynamic and JSON](/kql-reference/dynamic-and-json).

### SecurityEvent

The Windows Security event log from three servers (`SRV-DC01`, `SRV-DB01`, `SRV-FILE01`). The real table has more than 200 columns; this one keeps the 16 that hunting queries use most.

| EventID | Means |
|---|---|
| 4624 | an account logged on (`LogonType` 3 = network, 10 = remote desktop) |
| 4625 | a logon failed |
| 4634 | an account logged off |
| 4688 | a process was created (`NewProcessName`, `CommandLine`, `ParentProcessName`) |
| 4698 | a scheduled task was created (`TaskName`) |
| 4720 | a user account was created (`TargetAccount`) |
| 4732 | a member was added to a local group (`MemberName`, `TargetAccount`) |
| 1102 | the audit log was cleared |

```kql
SecurityEvent
| summarize Count = count() by EventID, Activity
| sort by EventID asc
```

```text
EventID | Activity                                                     | Count
--------+--------------------------------------------------------------+------
   1102 | 1102 - The audit log was cleared.                            |     1
   4624 | 4624 - An account was successfully logged on.                |   565
   4625 | 4625 - An account failed to log on.                          |   244
   4634 | 4634 - An account was logged off.                            |    96
   4688 | 4688 - A new process has been created.                       |   102
   4698 | 4698 - A scheduled task was created.                         |     1
   4720 | 4720 - A user account was created.                           |     1
   4732 | 4732 - A member was added to a security-enabled local group. |     1
(8 rows)
```

### DeviceProcessEvents, DeviceNetworkEvents, DeviceRegistryEvents

Microsoft Defender for Endpoint telemetry from twelve Windows laptops, `ws-01` to `ws-12`. These are Defender XDR tables, so their time column is `Timestamp`, not `TimeGenerated`.

- **DeviceProcessEvents**: every process start, with its command line and the process that started it (`InitiatingProcessFileName`).
- **DeviceNetworkEvents**: outgoing connections, with the remote IP, port and URL, and the process that made them.
- **DeviceRegistryEvents**: changes to the registry, such as programs set to start at sign-in.

```kql
DeviceProcessEvents
| getschema
| project ColumnName, ColumnType
```

```text
ColumnName                   | ColumnType
-----------------------------+-----------
Timestamp                    | datetime
DeviceName                   | string
AccountName                  | string
FileName                     | string
FolderPath                   | string
ProcessCommandLine           | string
ProcessId                    | long
SHA256                       | string
InitiatingProcessFileName    | string
InitiatingProcessCommandLine | string
InitiatingProcessId          | long
(11 rows)
```

### Syslog

Linux system logs from one web server, `web-01`: SSH logins and failures from `sshd`, `sudo` use, and `systemd` messages. The interesting part is free text in `SyslogMessage`, which you take apart with `parse` (see [parsing strings](/kql-reference/parsing-strings)).

```kql
Syslog
| summarize Count = count() by ProcessName, Facility
| sort by Count desc
```

```text
ProcessName | Facility | Count
------------+----------+------
sshd        | auth     |   202
systemd     | daemon   |    14
sudo        | authpriv |     1
(3 rows)
```

## Fixed dates, not `ago()`

In real hunting you write `where TimeGenerated > ago(7d)`: "the last seven days". The sample data doesn't move, so examples use fixed dates instead:

```kql
SigninLogs
| summarize First = min(TimeGenerated), Last = max(TimeGenerated)
```

```text
First                | Last
---------------------+---------------------
2026-12-01T07:11:13Z | 2026-12-15T01:54:25Z
(1 row)
```

When you take a query from here to a live workspace, swap the fixed `between (datetime(...) .. datetime(...))` for `ago()`.

## How results are shown

Each query is followed by its real result as a text table, with the row count at the end. The web UI shows the same values in a grid. Datetimes are UTC and are written the way Kusto writes them as text, such as `2026-12-09T03:10:04Z`.

## Load it

The data lives in the SparkQuill repository, in [`datasets/kql`](https://github.com/EthicSyber/sparkquill/tree/main/datasets/kql): one CSV file per table, `schema.kql` with the six `.create-merge table` commands, and `load_kql.py`.

### Into the free Azure Data Explorer cluster

1. Download the six CSV files and `schema.kql` from the repository.
2. In the web UI, open **Query**, select your database, and run each `.create-merge table` command from `schema.kql` on its own (put the cursor in it and press Shift+Enter).
3. For each table: right-click your database and choose **Get data**, then **Local file**. Pick the **existing** table with the same name, drop in its CSV, and select **Next**.
4. On the **Inspect** tab, open the advanced options, tick **First row header**, and choose to use the existing mapping, so columns are matched by position. Select **Finish**.
5. Check it worked: `SigninLogs | count` should say 1469.

### Into the Kusto emulator

With the emulator running (see [where KQL runs](/kql-reference/where-kql-runs)) and Python 3.10 or newer:

```bash
cd datasets/kql
python3 -m venv .venv && . .venv/bin/activate
pip install azure-kusto-data
python load_kql.py
```

```text
SigninLogs              1469 rows
SecurityEvent           1011 rows
DeviceProcessEvents      763 rows
DeviceNetworkEvents     2341 rows
DeviceRegistryEvents      13 rows
Syslog                   217 rows
```

The script drops and recreates the six tables in `NetDefaultDB`, so you can run it again whenever you want a clean copy.
