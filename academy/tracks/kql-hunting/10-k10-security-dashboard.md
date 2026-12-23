---
title: "K10: A security dashboard"
group: "Part 4: Detection engineering"
summary: Build a sign-in and alert dashboard that tells a team what changed, what is waiting and whether the data still arrives - nine panels as query files, turned into a Microsoft Sentinel workbook by a script, with a local preview and a check on every panel.
---
## What you'll build

Your rules from K6 raise alerts one at a time. Nobody can see the whole picture in a list of alerts: is this week worse than last week? Is somebody working on the server break-in? Did the logs stop coming in? A **dashboard** answers the questions a team asks every morning, on one page.

The project, **k10-dashboard**, has:

- **nine panels**, each a `.kql` file that answers one question
- **a layout file** and a script that turns them into a **Microsoft Sentinel workbook**
- **a local preview**: the same panels drawn as a web page from the sample data, so you need no Sentinel workspace to build or see it
- **a check** that runs every query in the finished workbook and compares the results

## What you'll learn

- choosing panels: one question each, and what someone does with the answer
- comparing with the period before, so a number means something
- `SecurityAlert` and `SecurityIncident`, where one alert or incident can be several rows
- parameters: a time range for the whole page, and a selected row that opens a detail panel
- why medians and quiet panels can mislead you
- workbooks as code: built from files, checked, deployed with an ARM template

## Step 1: questions before charts

It's tempting to start with charts: a map of sign-ins, a pie of operating systems. They look good and nobody acts on them. Start with the reader instead. Someone opens this page at 08:30 with a coffee. What do they need to know, and what will they do about it?

| Panel | The question | What you do with the answer |
|---|---|---|
| 1. Headlines | Is this week different? | look further down, or relax |
| 2. Open incidents | What's waiting, and for how long? | pick one up |
| 3. Failed logons | When, and on which system? | match a spike to an alert, or find one with no alert |
| 4. Alerts per day | More than usual? How serious? | ask for help, or tune a noisy rule |
| 5. Failing addresses | Who mostly fails, and did they get in? | block it, or start an investigation |
| 6. Address detail | What did this one do? | decide which accounts to reset |
| 7. New countries | Who signed in from somewhere new? | call them |
| 8. Response times | Are we keeping up? | change the on-call plan |
| 9. Data health | Are the logs still arriving? | fix the connector before trusting panels 1 to 8 |

If you can't fill in the last column for a panel, leave the panel out. The order matters too: what changed and what's waiting come first, explanations after that.

## Step 2: alerts and incidents as tables

In Sentinel, alerts and incidents are tables like any other. Every alert goes into `SecurityAlert`, and every incident (a case somebody works on, made of one or more alerts) into `SecurityIncident`. The sample data from K0 doesn't have them, so the project adds small ones, with the most useful of the real columns. They hold the alerts your K6 rules raise, a few from other Microsoft products, and what a small team did about them.

Make the project folder next to the others and save the two files from the [project solution](#project-solution) in `sample/`. Then load them:

```bash
python load_sample.py
```

```text
SecurityAlert       13 rows
SecurityIncident    16 rows
```

Now a simple question: how many incidents are waiting with status `New`?

```kql
SecurityIncident
| where Status == "New"
| count
```

```text
Count
-----
    8
(1 row)
```

Eight? Look at one of them:

```kql
SecurityIncident
| where IncidentNumber == 104
| project TimeGenerated, IncidentNumber, Severity, Status, Owner = tostring(Owner.assignedTo)
| sort by TimeGenerated asc
```

```text
TimeGenerated        | IncidentNumber | Severity | Status | Owner
---------------------+----------------+----------+--------+------
2026-12-09T04:06:00Z |            104 | Medium   | New    |
2026-12-09T08:31:00Z |            104 | High     | Active | Ana
2026-12-09T15:10:00Z |            104 | High     | Closed | Ana
(3 rows)
```

Incident 104 is closed. **Every change to an incident adds a row**; nothing is updated in place. The table is a history, and the current state is the last row for each incident. `arg_max(TimeGenerated, *)` keeps exactly that row:

```kql
SecurityIncident
| summarize arg_max(TimeGenerated, *) by IncidentNumber
| summarize Incidents = count() by Status
| sort by Status asc
```

```text
Status | Incidents
-------+----------
Active |         1
Closed |         5
New    |         2
(3 rows)
```

Two are new, not eight. `SecurityAlert` works the same way: a later version of an alert arrives as another row with the same `SystemAlertId`. In the sample, two alerts have two rows each, so counting rows says 13 alerts when there were 11.

> [!PITFALL]
> Filter on the status **after** `arg_max`, never before. `where Status == "New"` first throws away the newer rows, and then `arg_max` happily gives you the last row that said "New".

## Step 3: a panel with parameters

Here is the open incidents panel, `panels/02-open-incidents.kql`:

```kql
// What is waiting for someone, and for how long?
let end = {TimeRange:end};
SecurityIncident
| where TimeGenerated < end
| summarize arg_max(TimeGenerated, *) by IncidentNumber
| where Status != "Closed"
| extend Owner = coalesce(tostring(Owner.assignedTo), "nobody"), AgeHours = round((end - CreatedTime) / 1h, 1)
| extend Rank = case(Severity == "High", 1, Severity == "Medium", 2, Severity == "Low", 3, 4)
| sort by Rank asc, AgeHours desc
| project Incident = IncidentNumber, Severity, Status, Owner, AgeHours, Alerts = array_length(AlertIds), Title
```

```text
Incident | Severity | Status | Owner  | AgeHours | Alerts | Title
---------+----------+--------+--------+----------+--------+--------------------------------------------------------
     105 | High     | Active | Omar   |    105.6 |      4 | Suspicious PowerShell on ws-07
     107 | High     | New    | nobody |     69.9 |      1 | Windows logon after many failures from the same address
     108 | Medium   | New    | nobody |     44.9 |      1 | SSH brute force against a Linux server
(3 rows)
```

Two high incidents and a medium one. The break-in on the database server has waited almost 70 hours and belongs to **nobody**. That's the row this dashboard exists for, so the panel is near the top and sorted by severity, then age.

`{TimeRange:end}` isn't KQL. It's a **workbook parameter**: before the query is sent, the workbook replaces it with the end of the period chosen at the top of the page. Workbooks have three of these for a time range:

| Parameter | Replaced by | Used for |
|---|---|---|
| `{TimeRange:start}` | the start of the period | filters |
| `{TimeRange:end}` | the end of the period | filters, and "how old is this?" |
| `{TimeRange:grain}` | a step that suits its length, such as `1h` | charts |

Use `{TimeRange:end}` where you'd be tempted to write `now()`. Then the page also works for last month, and gives the same answer every time you look at last month.

## Step 4: one definition of a logon

Four panels need "every logon, on every system". Cloud sign-ins, Windows logons and SSH each write that down differently, and you've met all three. If each panel had its own version, they'd soon disagree about what counts as a failure. So the definition lives in one file, `panels/_logons.kql`:

```kql
// Every logon attempt on every system, in one shape. Used by several panels.
let Logons = (fromTime: datetime, toTime: datetime) {
    union
        (SigninLogs
            | where TimeGenerated >= fromTime and TimeGenerated < toTime and ResultType != "50140"
            | project Time = TimeGenerated, System = "Entra ID", Account = UserPrincipalName, IP = IPAddress, Failed = ResultType != "0"),
        (SecurityEvent
            | where TimeGenerated >= fromTime and TimeGenerated < toTime and EventID in (4624, 4625)
            | project Time = TimeGenerated, System = "Windows", Account = coalesce(TargetUserName, Account), IP = IpAddress, Failed = EventID == 4625),
        (Syslog
            | where TimeGenerated >= fromTime and TimeGenerated < toTime and ProcessName == "sshd"
            | where SyslogMessage startswith "Failed password for " or SyslogMessage startswith "Accepted "
            | project Time = TimeGenerated, System = "SSH",
                      Account = extract(@" for (?:invalid user )?(\S+) from ", 1, SyslogMessage),
                      IP = extract(@" from (\S+) port \d+ ssh2", 1, SyslogMessage),
                      Failed = SyslogMessage startswith "Failed")
};
```

It's a function inside the query, with the period as arguments. A panel gets it with the line `//include _logons.kql`, which the build script replaces with the file. To KQL that line is only a comment.

Two decisions are worth a look. Result `50140` is left out, because K0 showed it isn't a failure. And for SSH only `Failed password` counts. K5's hunt also counted `Invalid user` lines, but a guess at a name that doesn't exist writes both, so counting them together would count one attempt twice.

> [!TIP]
> If you deployed K7's library, this belongs there as a stored function. The file keeps the workbook self-contained, so it works in a workspace that doesn't have your functions.

## Step 5: a number needs something to compare with

"378 failed logons" tells you nothing. Is that a lot? The headline panel works out the same numbers for the period before, of the same length:

```kql
// Is this week different from the week before?
//include _logons.kql
let start = {TimeRange:start};
let end = {TimeRange:end};
let before = start - (end - start);
let Events = Logons(before, end) | extend Now = Time >= start;
let Alerts = SecurityAlert
    | where TimeGenerated >= before and TimeGenerated < end
    | summarize arg_max(TimeGenerated, AlertSeverity), Raised = min(TimeGenerated) by SystemAlertId
    | extend Now = Raised >= start;
union
    (Events | summarize Value = countif(Now), Before = countif(not(Now)) | extend Order = 1, Metric = "Logon attempts"),
    (Events | where Failed | summarize Value = countif(Now), Before = countif(not(Now)) | extend Order = 2, Metric = "Failed logons"),
    (Events | where Failed | summarize Value = dcountif(IP, Now), Before = dcountif(IP, not(Now)) | extend Order = 3, Metric = "Addresses that failed"),
    (Alerts | summarize Value = countif(Now), Before = countif(not(Now)) | extend Order = 4, Metric = "Alerts"),
    (Alerts | where AlertSeverity == "High" | summarize Value = countif(Now), Before = countif(not(Now)) | extend Order = 5, Metric = "High alerts")
| extend Compared = strcat(Before, " the period before")
| sort by Order asc
| project Metric, Value, Compared
```

```text
Metric                | Value | Compared
----------------------+-------+----------------------
Logon attempts        |  1375 | 973 the period before
Failed logons         |   378 | 46 the period before
Addresses that failed |    20 | 16 the period before
Alerts                |     8 | 3 the period before
High alerts           |     5 | 0 the period before
(5 rows)
```

Now it says something: failures went from 46 to 378, and there were five high alerts where there were none. The addresses that failed barely changed, from 16 to 20. So it's not that everyone is mistyping more. A few addresses are doing a lot.

`dcountif(IP, Now)` counts different addresses where a condition holds, so both periods come out of one pass over the data.

## Step 6: when did it happen?

```kql
// When did logons fail, and on which system?
//include _logons.kql
Logons({TimeRange:start}, {TimeRange:end})
| where Failed
| make-series Failed = count() default = 0 on Time from {TimeRange:start} to {TimeRange:end} step {TimeRange:grain} by System
| mv-expand Time to typeof(datetime), Failed to typeof(long)
| project Time, System, Failed
| sort by Time asc, System asc
```

`make-series` fills the quiet hours with zero, as in K8. Without `default = 0`, a chart would draw a straight line from one spike to the next, and it would look as if failures rose slowly all night. The step comes from `{TimeRange:grain}`, so a day is drawn in small steps and a month in large ones.

The spikes, from the 504 rows it returns:

```text
Time                 | System   | Failed
---------------------+----------+-------
2026-12-09T03:00:00Z | Entra ID |     24
2026-12-11T22:00:00Z | Entra ID |     39
2026-12-12T01:00:00Z | Windows  |    220
2026-12-13T02:00:00Z | SSH      |     54
(4 rows)
```

Alerts per day works the same way, with one column per day and the severities stacked:

```kql
// Are we getting more alerts, and how serious are they?
SecurityAlert
| where TimeGenerated >= {TimeRange:start} and TimeGenerated < {TimeRange:end}
| summarize arg_max(TimeGenerated, AlertSeverity), Raised = min(TimeGenerated) by SystemAlertId
| make-series Alerts = count() default = 0 on Raised from startofday({TimeRange:start}) to {TimeRange:end} step 1d by AlertSeverity
| mv-expand Raised to typeof(datetime), Alerts to typeof(long)
| project Day = Raised, Severity = AlertSeverity, Alerts
| sort by Day asc, Severity asc
```

An alert's severity can change, so the panel takes the **latest severity** and the **first time**: the alert belongs to the day it was raised, not the day someone edited it.

## Step 7: from a chart to a name

A spike makes you ask "who?". This panel lists addresses that fail more than they succeed:

```kql
// Which addresses mostly fail, and did any of them get in?
//include _logons.kql
Logons({TimeRange:start}, {TimeRange:end})
| summarize Failed = countif(Failed), GotIn = countif(not(Failed)), Accounts = dcount(Account),
            Systems = strcat_array(array_sort_asc(make_set(System)), ", "), First = min(Time), Last = max(Time) by IP
| where Failed >= 5 and Failed > GotIn
| sort by Failed desc, IP asc
| take 20
| project Address = IP, Systems, Failed, GotIn, Accounts, First, Last
```

```text
Address       | Systems  | Failed | GotIn | Accounts | First                | Last
--------------+----------+--------+-------+----------+----------------------+---------------------
203.0.113.9   | Windows  |    220 |     1 |        8 | 2026-12-12T01:03:05Z | 2026-12-12T01:17:38Z
198.51.100.66 | SSH      |     54 |     1 |        3 | 2026-12-13T02:14:02Z | 2026-12-13T02:17:59Z
198.51.100.23 | Entra ID |     38 |     0 |        1 | 2026-12-11T22:00:09Z | 2026-12-11T22:04:14Z
203.0.113.45  | Entra ID |     24 |     5 |       25 | 2026-12-09T03:11:14Z | 2026-12-09T04:47:50Z
(4 rows)
```

Four rows, four attacks. `GotIn` is the column to read first: 220 failures and **1** success is a break-in, 38 failures and 0 successes is a locked door. The office addresses aren't in the list. They have plenty of failures, but far more successes, which is what `Failed > GotIn` is for.

> [!NOTE]
> It's a dashboard, not a detection. An attacker who tries four passwords stays under `Failed >= 5`, and one who hides behind the office address looks like the office. Your K6 rules and K8 hunts are still what catches people.

In the workbook, **selecting a row fills a parameter** called `Address`, and panel 6 appears below with that address in its title:

```kql
// Everything one address did, hour by hour. Opens when you select a row above.
//include _logons.kql
let address = tostring(parse_ipv4("{Address}"));
Logons({TimeRange:start}, {TimeRange:end})
| where isnotempty(address) and tostring(parse_ipv4(IP)) == address
| summarize Attempts = count(), Accounts = dcount(Account), Examples = strcat_array(array_sort_asc(make_set(Account, 3)), ", ")
    by Hour = bin(Time, 1h), System, Result = iff(Failed, "failed", "got in")
| sort by Hour asc, System asc, Result asc
```

```text
Hour                 | System   | Result | Attempts | Accounts | Examples
---------------------+----------+--------+----------+----------+----------------------------------------------------
2026-12-09T03:00:00Z | Entra ID | failed |       24 |       24 | ana@example.org, ben@example.org, chloe@example.org
2026-12-09T03:00:00Z | Entra ID | got in |        1 |        1 | kai@example.org
2026-12-09T04:00:00Z | Entra ID | got in |        4 |        1 | kai@example.org
(3 rows)
```

This is what a dashboard can do that a report can't: one click from "something's wrong" to "24 accounts tried, kai's worked, reset kai".

> [!WARNING]
> Parameters are pasted into the query **as text**. If a value can contain a quote, it can change the query. An attacker can't choose their own IP address freely, but they can choose the user name they type at an SSH prompt, and that name ends up in your logs. KQL queries can't change data, but a changed query can hide a row. So the workbook passes on only the address, and the query puts it through `parse_ipv4()`, which turns anything that isn't an address into nothing.

## Step 8: numbers that flatter

```kql
// How quickly do we look at an incident, and how quickly do we close it?
SecurityIncident
| where TimeGenerated < {TimeRange:end}
| summarize arg_max(TimeGenerated, *) by IncidentNumber
| where CreatedTime >= {TimeRange:start}
// The middle value: half were quicker, half slower. Incidents nobody touched have no value and are not in it.
| extend Look = (FirstModifiedTime - CreatedTime) / 1h, Close = (ClosedTime - CreatedTime) / 1h
| summarize Incidents = count(), NotLookedAt = countif(isnull(FirstModifiedTime)), StillOpen = countif(isnull(ClosedTime)),
            HoursToLook = round(percentile(Look, 50), 1), HoursToClose = round(percentile(Close, 50), 1)
    by Severity
| sort by Severity asc
```

```text
Severity | Incidents | NotLookedAt | StillOpen | HoursToLook | HoursToClose
---------+-----------+-------------+-----------+-------------+-------------
High     |         3 |           1 |         2 |         1.4 |         11.1
Medium   |         2 |           1 |         1 |        10.1 |         10.6
(2 rows)
```

High incidents are looked at within a median of 1.4 hours. Good? One of the three has **never been looked at**. It has no time to look, so it isn't in the median at all. The longer you ignore an incident, the better this number looks, and that's why `NotLookedAt` and `StillOpen` stand next to it.

> [!PITFALL]
> Any average of "time until done" leaves out everything that isn't done. Always show how many are missing from it.

`{TimeRange:start}` filters on `CreatedTime`, after `arg_max`. Filter on `TimeGenerated` first and you'd lose the start of older incidents.

The new countries panel looks further back than the page does. To know that a country is new for kai, it needs days from **before** the chosen period:

```kql
// Who signed in from a country they had never used before?
// Looks at 14 days before the chosen period too, so it can tell new from usual.
let start = {TimeRange:start};
let end = {TimeRange:end};
let learn = 3d;
let Signins = SigninLogs | where TimeGenerated >= start - 14d and TimeGenerated < end and ResultType == "0";
Signins
| summarize FirstSeen = min(TimeGenerated), Signins = count(), Address = take_any(IPAddress) by User = UserPrincipalName, Country = Location
| join kind = inner (Signins | summarize UserFirst = min(TimeGenerated) by User = UserPrincipalName) on User
| where FirstSeen >= start and FirstSeen > UserFirst + learn
| sort by FirstSeen asc
| project FirstSeen, User, Country, Address, Signins
```

```text
FirstSeen            | User            | Country | Address      | Signins
---------------------+-----------------+---------+--------------+--------
2026-12-09T03:22:52Z | kai@example.org | NL      | 203.0.113.45 |       5
(1 row)
```

Keep this one in mind for the next section: a workbook can apply its own time filter on top of the query's, and that would quietly break it.

## Step 9: is the data still arriving?

If the connector for Windows events breaks tonight, tomorrow's dashboard shows no failed Windows logons. It looks like the best day of the year. Every dashboard needs one panel that tells "nothing happened" from "nothing arrived":

```kql
// Is every log still arriving? A quiet panel can mean a quiet week or a broken connector.
let end = {TimeRange:end};
union
    (SigninLogs | where TimeGenerated between (end - 14d .. end) | project Table = "SigninLogs", Time = TimeGenerated),
    (SecurityEvent | where TimeGenerated between (end - 14d .. end) | project Table = strcat("SecurityEvent: ", tostring(split(Computer, ".")[0])), Time = TimeGenerated),
    (Syslog | where TimeGenerated between (end - 14d .. end) | project Table = strcat("Syslog: ", Computer), Time = TimeGenerated),
    (DeviceProcessEvents | where Timestamp between (end - 14d .. end) | project Table = "DeviceProcessEvents", Time = Timestamp),
    (DeviceNetworkEvents | where Timestamp between (end - 14d .. end) | project Table = "DeviceNetworkEvents", Time = Timestamp)
| sort by Table asc, Time asc
| extend Gap = iff(prev(Table) == Table, (Time - prev(Time)) / 1h, real(null))
| summarize LastEvent = max(Time), LongestGapHours = round(max(Gap), 1) by Table
| extend QuietHours = round((end - LastEvent) / 1h, 1)
| extend State = iff(QuietHours > LongestGapHours, "CHECK", "ok")
| sort by State asc, Table asc
| project Table, State, LastEvent, QuietHours, LongestGapHours
```

```text
Table                     | State | LastEvent            | QuietHours | LongestGapHours
--------------------------+-------+----------------------+------------+----------------
DeviceNetworkEvents       | ok    | 2026-12-14T23:57:24Z |          0 |            53.6
DeviceProcessEvents       | ok    | 2026-12-14T23:53:50Z |        0.1 |            54.2
SecurityEvent: SRV-DB01   | ok    | 2026-12-14T23:35:21Z |        0.4 |             8.4
SecurityEvent: SRV-DC01   | ok    | 2026-12-14T22:57:29Z |          1 |            10.1
SecurityEvent: SRV-FILE01 | ok    | 2026-12-14T23:57:10Z |          0 |            10.5
SigninLogs                | ok    | 2026-12-14T23:49:45Z |        0.2 |             9.4
Syslog: web-01            | ok    | 2026-12-14T22:10:46Z |        1.8 |            12.1
(7 rows)
```

A fixed limit such as "24 hours" doesn't work for every log. Laptops are off all weekend, and a small server can be quiet for 12 hours. So each source is compared with **its own longest silence** in the last 14 days. Windows events are listed per server, because one silent server disappears in a table that three servers write to. And silence from a server isn't always a fault: turning off the logs is on the attacker's list too.

> [!TIP]
> Turn this one into a K6 rule as well. A panel only helps when someone is looking.

## Step 10: build the workbook

A Sentinel **workbook** is a JSON document: a list of items, each a text, a set of parameters or a query with its chart settings. You can click one together in the portal, and that's a good way to learn what's possible. But then the queries live inside a web page, with no history and no tests. Here the queries stay in files, the order and titles are in `dashboard.yaml`, and `build_workbook.py` puts them together:

```yaml
  - query: 05-failing-addresses
    title: Addresses that mostly fail (select a row for detail)
    chart: table
    width: 100
    select: Address
    empty: No address failed five times or more.
  - query: 06-address-detail
    title: What {Address} did
    chart: table
    width: 100
    needs: Address
    empty: Nothing from this address in the chosen period.
```

The heart of the script turns one entry into one workbook item:

```python
def panel_item(panel):
    content = {
        "version": "KqlItem/1.0",
        "query": read_query(panel["query"]),
        "size": 4 if panel["chart"] == "tiles" else 0,
        "title": panel["title"],
        "noDataMessage": panel.get("empty", "No data for this period."),
        # No "timeContext" here, which means "set in query": every query states its own period.
        # A period set here would be applied on top, and would cut off the panels that look further back.
        **LOGS,
        "visualization": CHARTS[panel["chart"]],
    }
    if panel["chart"] == "tiles":
        content["tileSettings"] = {
            "titleContent": {"columnMatch": "Metric", "formatter": 1},
            "leftContent": {"columnMatch": "Value", "formatter": 12, "formatOptions": {"palette": "auto"}},
            "secondaryContent": {"columnMatch": "Compared", "formatter": 1},
            "showBorder": True,
        }
    if panel["chart"] == "line":
        content["chartSettings"] = {"xAxis": "Time", "yAxis": ["Failed"], "group": "System", "showLegend": True}
    if panel["chart"] == "columns":
        content["chartSettings"] = {"xAxis": "Day", "yAxis": ["Alerts"], "group": "Severity", "showLegend": True}
    if panel["chart"] == "table":
        content["gridSettings"] = {"formatters": [icon_column(name, rules) for name, rules in ICONS.items()]}
    if "select" in panel:
        content["exportFieldName"] = panel["select"]
        content["exportParameterName"] = panel["select"]
    item = {"type": 3, "name": panel["query"], "customWidth": str(panel["width"]), "content": content}
    if "needs" in panel:
        item["conditionalVisibility"] = {"parameterName": panel["needs"], "comparison": "isNotEqualTo", "value": ""}
    return item
```

Four details would take you a while to find by hand:

- **No `timeContext`.** That's the "Set in query" choice in the portal. If you bind the page's time range here **as well**, the workbook filters each table to the period before your query runs, and the headlines have nothing to compare with.
- **`exportFieldName` and `exportParameterName`** make a selected row fill the parameter.
- **`conditionalVisibility`** hides the detail panel until the parameter has a value.
- **`noDataMessage`** says what an empty panel means. "No new countries" is an answer. A blank box is a question.

```bash
python build_workbook.py
```

```text
built build/workbook.json
built build/workbook-arm.json
9 panels
```

## Step 11: see it without Sentinel

`fill_queries.py` does the workbook's job on your machine: it takes the queries **out of the built workbook** and fills in the parameters. `preview.py` runs them and draws a page:

```bash
python fill_queries.py
python preview.py
```

```text
filled 9 queries: datetime(2026-12-08T00:00:00Z) to datetime(2026-12-15T00:00:00Z), grain 1h, address 203.0.113.45
drew build/preview.html with 9 panels
```

Open `build/preview.html` in your browser. All nine panels are there: five big numbers, two charts with the four spikes of the week, and the tables. It isn't Sentinel, and you can't click a row, but you can see whether the order works and whether a title makes sense. Pass a period and an address to look at another week:

```bash
python fill_queries.py 2026-12-01 2026-12-08 203.0.113.200
python preview.py
```

> [!NOTE]
> Everything in the logs is written by someone else, so `preview.py` puts every value through `html.escape()`. A user name like `<script>...` must appear on the page as text and nothing more.

### On the free cluster

Azure Data Explorer has dashboards of its own, and they work on the free cluster. Run a query, choose **Pin to dashboard**, and pick a dashboard. Its page-wide time range is called `_startTime` and `_endTime`, so change `{TimeRange:start}` and `{TimeRange:end}` to those names, and `{TimeRange:grain}` to a step such as `1h`. Start with panels 2, 3 and 5. Leave out panel 6, which needs the address from a selected row.

## Step 12: check it

`check.sh` builds the workbook, takes the queries out again, runs them all and compares:

```bash
sh check.sh
```

```text
SecurityAlert       13 rows
SecurityIncident    16 rows
built build/workbook.json
built build/workbook-arm.json
9 panels
filled 9 queries: datetime(2026-12-08T00:00:00Z) to datetime(2026-12-15T00:00:00Z), grain 1h, address 203.0.113.45
✓ every panel in the workbook returns what expected.txt says
```

It checks the queries **in the workbook**, not the files, so a mistake in the build script shows up too. What it can't check is how Sentinel draws the charts. For that you have to look, once, in a real workspace.

## Step 13: put it in Sentinel

> [!NOTE]
> This step needs a Microsoft Sentinel workspace. The workbook's queries are tested against the sample data, and both files match Microsoft's published schemas, but this lesson's workbook wasn't deployed to a live workspace. Try it in a practice workspace first.

By hand: in Sentinel, choose **Workbooks**, **Add workbook**, **Edit**, then open the **Advanced Editor** (`</>`), paste `build/workbook.json` over what's there and apply. Save it with a name.

From a file, like K9's rules:

```bash
az deployment group what-if --resource-group RG --template-file build/workbook-arm.json \
    --parameters workspaceName=WORKSPACE
az deployment group create --resource-group RG --template-file build/workbook-arm.json \
    --parameters workspaceName=WORKSPACE
```

The `id` in `dashboard.yaml` becomes the resource name, so deploying again updates the same workbook. Make your own with `python -c "import uuid; print(uuid.uuid4())"`.

Things that differ in a live workspace:

- **Table names.** `DeviceProcessEvents` and `DeviceNetworkEvents` are only there if Defender sends its data to Sentinel, and Sentinel's copies have a `TimeGenerated` column too. A panel that names a table you don't have shows an error, so delete the lines for tables you don't collect.
- **Permissions.** Readers need the Workbook Reader role, and they also need to be allowed to read the logs. The queries run as the person looking.
- **Refresh.** Auto refresh is off until someone turns it on, and off again when they close the page. For a screen on a wall, that matters.
- **Cost.** Every panel runs again on each refresh. Nine queries over 14 days every five minutes add up. An hour is often enough for this page.

## Practice

**1.** Look at the week of 1 to 8 December. The response times for medium incidents are excellent: 0.1 hours to close. Find the incident behind that number. Would you be happy with it?

:::solution
```kql
SecurityIncident
| summarize arg_max(TimeGenerated, *) by IncidentNumber
| where CreatedTime < datetime(2026-12-08) and Severity == "Medium"
| project IncidentNumber, Title, Classification, Owner = tostring(Owner.assignedTo), Minutes = (ClosedTime - CreatedTime) / 1m
```

```text
IncidentNumber | Title           | Classification | Owner | Minutes
---------------+-----------------+----------------+-------+--------
           102 | Atypical travel | Undetermined   | Ben   |       8
(1 row)
```

It's the odd trip from London to Brazil that you found in K2. Ben closed it after eight minutes as `Undetermined`: nobody asked mira. Meanwhile, the new countries panel for that week shows the same sign-in. Fast isn't the same as finished. A panel of incidents closed as `Undetermined` would be a useful tenth one.
:::

**2.** Move the period forward: `python fill_queries.py 2026-12-09 2026-12-16`, then run the preview. The sample data ends on 15 December at about 02:00. What does the data panel say, and what would you think without it?

:::solution
```text
Table                     | State | LastEvent            | QuietHours | LongestGapHours
--------------------------+-------+----------------------+------------+----------------
SecurityEvent: SRV-DB01   | CHECK | 2026-12-14T23:35:21Z |       24.4 |             8.4
SecurityEvent: SRV-DC01   | CHECK | 2026-12-14T22:57:29Z |         25 |            10.1
SecurityEvent: SRV-FILE01 | CHECK | 2026-12-14T23:57:10Z |         24 |            10.5
SigninLogs                | CHECK | 2026-12-15T01:54:25Z |       22.1 |             9.4
Syslog: web-01            | CHECK | 2026-12-14T22:10:46Z |       25.8 |            12.1
DeviceNetworkEvents       | ok    | 2026-12-15T01:35:57Z |       22.4 |            53.6
DeviceProcessEvents       | ok    | 2026-12-15T01:29:52Z |       22.5 |            54.2
(7 rows)
```

Everything that normally writes at least twice a day is marked `CHECK`. The laptop tables are still `ok`, because they've been quiet for more than two days before, over the weekend. Without this panel, 15 December looks like a perfect day: no failures, no alerts.
:::

**3.** Add a panel that shows who still signs in with old protocols that can't ask for a second factor. The column is `ClientAppUsed`, and modern values are `Browser` and `Mobile Apps and Desktop clients`.

:::solution
Save this as `panels/10-old-protocols.kql`:

```kql
// Who signs in with a protocol that can't do multifactor authentication?
SigninLogs
| where TimeGenerated >= {TimeRange:start} and TimeGenerated < {TimeRange:end} and ResultType == "0"
| where ClientAppUsed !in ("Browser", "Mobile Apps and Desktop clients")
| summarize Signins = count(), Addresses = dcount(IPAddress), Last = max(TimeGenerated) by User = UserPrincipalName, Protocol = ClientAppUsed
| sort by Signins desc, User asc
```

Then add an entry to `dashboard.yaml`:

```yaml
  - query: 10-old-protocols
    title: Sign-ins with old protocols
    chart: table
    width: 100
    empty: Nobody uses an old protocol. Block them.
```

For the week in the check, it finds:

```kql
SigninLogs
| where TimeGenerated >= datetime(2026-12-08) and TimeGenerated < datetime(2026-12-15) and ResultType == "0"
| where ClientAppUsed !in ("Browser", "Mobile Apps and Desktop clients")
| summarize Signins = count(), Addresses = dcount(IPAddress), Last = max(TimeGenerated) by User = UserPrincipalName, Protocol = ClientAppUsed
| sort by Signins desc, User asc
```

```text
User            | Protocol            | Signins | Addresses | Last
----------------+---------------------+---------+-----------+---------------------
kai@example.org | Exchange ActiveSync |       5 |         1 | 2026-12-09T04:47:50Z
(1 row)
```

One user, and it's the attacker using kai's account. Since nobody else needs the protocol, blocking it costs nothing and would have stopped this. `check.sh` now fails, because `expected.txt` doesn't know the new panel. Read the new output, then save it on purpose: `python ../kqlcheck.py build/queries > expected.txt`.
:::

**4.** Your manager asks for a map of the world with all sign-ins on it. What do you say?

:::answer
Ask what they'd do after looking at it. If the answer is "see whether someone signs in from a strange place", panel 7 answers that with a name and an address, and a map doesn't: one sign-in from Brazil is a small dot next to a thousand from London. If the map is for a presentation, that's fine, and it can live in another workbook. Keep the morning page for things somebody acts on.
:::

## Project solution

> [!PROJECT]
> **k10-dashboard**: nine panels, a layout file, a builder for the Sentinel workbook and its ARM template, a local preview, and a `check.sh` that tests the queries in the finished workbook.

```text
kql-hunting/
├── kqlcheck.py
└── k10-dashboard/
    ├── build_workbook.py
    ├── check.sh
    ├── dashboard.yaml
    ├── expected.txt
    ├── fill_queries.py
    ├── load_sample.py
    ├── preview.py
    ├── panels/
    │   ├── _logons.kql
    │   └── 01-headlines.kql ... 09-data-health.kql
    └── sample/
        ├── SecurityAlert.kql
        └── SecurityIncident.kql
```

It needs `pip install azure-kusto-data pyyaml` and the sample data from K0. The panels are in the steps above. `.gitignore` keeps `build/` out of Git.

`sample/SecurityAlert.kql`:

```kql
.set-or-replace SecurityAlert <| datatable(TimeGenerated:datetime, SystemAlertId:string, AlertName:string, AlertSeverity:string, Status:string, ProductName:string, CompromisedEntity:string, Tactics:string)
[
datetime(2026-12-02T11:20:41Z), "a-01", "Unfamiliar sign-in properties", "Low", "New", "Azure Active Directory Identity Protection", "omar@example.org", "InitialAccess",
datetime(2026-12-04T10:01:12Z), "a-02", "Atypical travel", "Medium", "New", "Azure Active Directory Identity Protection", "mira@example.org", "InitialAccess",
datetime(2026-12-07T18:49:05Z), "a-03", "Suspicious PowerShell command line", "Medium", "New", "Microsoft Defender Advanced Threat Protection", "ws-05.corp.example.org", "Execution",
datetime(2026-12-07T19:30:22Z), "a-03", "Suspicious PowerShell command line", "Low", "Resolved", "Microsoft Defender Advanced Threat Protection", "ws-05.corp.example.org", "Execution",
datetime(2026-12-09T04:05:10Z), "a-04", "Password spray from one address", "Medium", "New", "Azure Sentinel", "", "CredentialAccess",
datetime(2026-12-10T14:22:50Z), "a-05", "Suspicious PowerShell command line", "Medium", "New", "Microsoft Defender Advanced Threat Protection", "ws-07.corp.example.org", "Execution",
datetime(2026-12-10T15:05:08Z), "a-06", "Office application started a shell", "High", "New", "Azure Sentinel", "ws-07.corp.example.org", "Execution, InitialAccess",
datetime(2026-12-10T15:48:31Z), "a-05", "Suspicious PowerShell command line", "High", "InProgress", "Microsoft Defender Advanced Threat Protection", "ws-07.corp.example.org", "Execution",
datetime(2026-12-10T17:05:09Z), "a-07", "Beaconing to one address", "High", "New", "Azure Sentinel", "ws-07.corp.example.org", "CommandAndControl",
datetime(2026-12-11T18:05:09Z), "a-08", "Beaconing to one address", "High", "New", "Azure Sentinel", "ws-07.corp.example.org", "CommandAndControl",
datetime(2026-12-11T23:05:11Z), "a-09", "Brute force against one account", "Medium", "New", "Azure Sentinel", "farah@example.org", "CredentialAccess",
datetime(2026-12-12T02:05:07Z), "a-10", "Windows logon after many failures from the same address", "High", "New", "Azure Sentinel", "SRV-DB01.corp.example.org", "CredentialAccess, InitialAccess",
datetime(2026-12-13T03:05:12Z), "a-11", "SSH brute force against a Linux server", "Medium", "New", "Azure Sentinel", "web-01", "CredentialAccess",
]
```

`sample/SecurityIncident.kql`:

```kql
.set-or-replace SecurityIncident <| datatable(TimeGenerated:datetime, IncidentNumber:int, Title:string, Severity:string, Status:string, Classification:string, Owner:dynamic, CreatedTime:datetime, FirstModifiedTime:datetime, ClosedTime:datetime, AlertIds:dynamic)
[
datetime(2026-12-02T11:21:00Z), 101, "Unfamiliar sign-in properties", "Low", "New", "", dynamic({"assignedTo": null}), datetime(2026-12-02T11:21:00Z), datetime(null), datetime(null), dynamic(["a-01"]),
datetime(2026-12-02T13:02:00Z), 101, "Unfamiliar sign-in properties", "Low", "Closed", "BenignPositive", dynamic({"assignedTo": "Ana"}), datetime(2026-12-02T11:21:00Z), datetime(2026-12-02T12:40:00Z), datetime(2026-12-02T13:02:00Z), dynamic(["a-01"]),
datetime(2026-12-04T10:02:00Z), 102, "Atypical travel", "Medium", "New", "", dynamic({"assignedTo": null}), datetime(2026-12-04T10:02:00Z), datetime(null), datetime(null), dynamic(["a-02"]),
datetime(2026-12-04T10:10:00Z), 102, "Atypical travel", "Medium", "Closed", "Undetermined", dynamic({"assignedTo": "Ben"}), datetime(2026-12-04T10:02:00Z), datetime(2026-12-04T10:09:00Z), datetime(2026-12-04T10:10:00Z), dynamic(["a-02"]),
datetime(2026-12-07T18:50:00Z), 103, "Suspicious PowerShell command line", "Medium", "New", "", dynamic({"assignedTo": null}), datetime(2026-12-07T18:50:00Z), datetime(null), datetime(null), dynamic(["a-03"]),
datetime(2026-12-07T19:30:00Z), 103, "Suspicious PowerShell command line", "Low", "Closed", "FalsePositive", dynamic({"assignedTo": "Ana"}), datetime(2026-12-07T18:50:00Z), datetime(2026-12-07T19:05:00Z), datetime(2026-12-07T19:30:00Z), dynamic(["a-03"]),
datetime(2026-12-09T04:06:00Z), 104, "Password spray from one address", "Medium", "New", "", dynamic({"assignedTo": null}), datetime(2026-12-09T04:06:00Z), datetime(null), datetime(null), dynamic(["a-04"]),
datetime(2026-12-09T08:31:00Z), 104, "Password spray from one address", "High", "Active", "", dynamic({"assignedTo": "Ana"}), datetime(2026-12-09T04:06:00Z), datetime(2026-12-09T08:31:00Z), datetime(null), dynamic(["a-04"]),
datetime(2026-12-09T15:10:00Z), 104, "Password spray from one address", "High", "Closed", "TruePositive", dynamic({"assignedTo": "Ana"}), datetime(2026-12-09T04:06:00Z), datetime(2026-12-09T08:31:00Z), datetime(2026-12-09T15:10:00Z), dynamic(["a-04"]),
datetime(2026-12-10T14:23:30Z), 105, "Suspicious PowerShell on ws-07", "Medium", "New", "", dynamic({"assignedTo": null}), datetime(2026-12-10T14:23:30Z), datetime(null), datetime(null), dynamic(["a-05"]),
datetime(2026-12-10T15:48:00Z), 105, "Suspicious PowerShell on ws-07", "High", "Active", "", dynamic({"assignedTo": "Omar"}), datetime(2026-12-10T14:23:30Z), datetime(2026-12-10T15:48:00Z), datetime(null), dynamic(["a-05","a-06"]),
datetime(2026-12-11T18:06:00Z), 105, "Suspicious PowerShell on ws-07", "High", "Active", "", dynamic({"assignedTo": "Omar"}), datetime(2026-12-10T14:23:30Z), datetime(2026-12-10T15:48:00Z), datetime(null), dynamic(["a-05","a-06","a-07","a-08"]),
datetime(2026-12-11T23:06:00Z), 106, "Brute force against one account", "Medium", "New", "", dynamic({"assignedTo": null}), datetime(2026-12-11T23:06:00Z), datetime(null), datetime(null), dynamic(["a-09"]),
datetime(2026-12-12T09:40:00Z), 106, "Brute force against one account", "Medium", "Closed", "TruePositive", dynamic({"assignedTo": "Ben"}), datetime(2026-12-11T23:06:00Z), datetime(2026-12-12T09:12:00Z), datetime(2026-12-12T09:40:00Z), dynamic(["a-09"]),
datetime(2026-12-12T02:06:00Z), 107, "Windows logon after many failures from the same address", "High", "New", "", dynamic({"assignedTo": null}), datetime(2026-12-12T02:06:00Z), datetime(null), datetime(null), dynamic(["a-10"]),
datetime(2026-12-13T03:06:00Z), 108, "SSH brute force against a Linux server", "Medium", "New", "", dynamic({"assignedTo": null}), datetime(2026-12-13T03:06:00Z), datetime(null), datetime(null), dynamic(["a-11"]),
]
```

`load_sample.py`:

```python
"""Load the sample alerts and incidents next to the six tables from K0.

    python load_sample.py                       # the Kusto emulator at http://localhost:8080
    python load_sample.py CLUSTER_URL DATABASE  # a real cluster, signed in with `az login`

Needs: pip install azure-kusto-data
"""
import sys
from pathlib import Path

from azure.kusto.data import KustoClient, KustoConnectionStringBuilder


def connect(url):
    if url.startswith(("http://localhost", "http://127.0.0.1")):
        return KustoClient(KustoConnectionStringBuilder.with_no_authentication(url))
    return KustoClient(KustoConnectionStringBuilder.with_az_cli_authentication(url))


def main():
    url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080"
    database = sys.argv[2] if len(sys.argv) > 2 else "NetDefaultDB"
    with connect(url) as client:
        for path in sorted((Path(__file__).resolve().parent / "sample").glob("*.kql")):
            client.execute_mgmt(database, path.read_text(encoding="utf-8"))
            count = client.execute(database, f"{path.stem} | count").primary_results[0][0][0]
            print(f"{path.stem:<18}{count:>4} rows")


if __name__ == "__main__":
    main()
```

`dashboard.yaml`:

```yaml
# The dashboard, top to bottom. One entry per panel; its query is in panels/.
#   chart    tiles, line, columns or table
#   width    percent of the page
#   select   clicking a row stores this column's value under the same name
#   needs    the panel stays hidden until that value is set
#   empty    what to say when the query returns nothing
title: Sign-ins and alerts
# A fixed GUID: deploying again updates this workbook instead of adding a copy.
id: 3d0c5a52-7a0e-4a53-9c1b-0e4f6a2b9d10
panels:
  - query: 01-headlines
    title: This period against the one before
    chart: tiles
    width: 100
  - query: 02-open-incidents
    title: Open incidents
    chart: table
    width: 100
    empty: Nothing is waiting. Check the data panel at the bottom before you celebrate.
  - query: 03-failed-logons
    title: Failed logons
    chart: line
    width: 50
  - query: 04-alerts-per-day
    title: Alerts per day
    chart: columns
    width: 50
  - query: 05-failing-addresses
    title: Addresses that mostly fail (select a row for detail)
    chart: table
    width: 100
    select: Address
    empty: No address failed five times or more.
  - query: 06-address-detail
    title: What {Address} did
    chart: table
    width: 100
    needs: Address
    empty: Nothing from this address in the chosen period.
  - query: 07-new-countries
    title: First sign-in from a new country
    chart: table
    width: 50
    empty: No new countries.
  - query: 08-response-times
    title: Response times
    chart: table
    width: 50
    empty: No incidents were created in this period.
  - query: 09-data-health
    title: Is the data still arriving?
    chart: table
    width: 100
```

`build_workbook.py`:

```python
"""Build a Microsoft Sentinel workbook from dashboard.yaml and the queries in panels/.

    python build_workbook.py

Writes build/workbook.json (paste it into a workbook's Advanced Editor) and
build/workbook-arm.json (deploy it with the Azure CLI).
Needs: pip install pyyaml
"""
import json
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
LOGS = {"queryType": 0, "resourceType": "microsoft.operationalinsights/workspaces"}
DAY_MS = 24 * 60 * 60 * 1000
CHARTS = {"tiles": "tiles", "line": "timechart", "columns": "categoricalbar", "table": "table"}
# Formatter 18 shows an icon chosen by the first rule that matches the cell.
ICONS = {
    "Severity": [("High", "Sev0"), ("Medium", "Sev1"), ("Low", "Sev2")],
    "State": [("CHECK", "2"), ("ok", "success")],
}


def read_query(name):
    """A panel's query, with each `//include FILE` line replaced by that file."""
    lines = []
    for line in (HERE / "panels" / f"{name}.kql").read_text(encoding="utf-8").splitlines():
        if line.startswith("//include "):
            line = (HERE / "panels" / line.split()[1]).read_text(encoding="utf-8").rstrip()
        lines.append(line)
    return "\n".join(lines) + "\n"


def icon_column(column, rules):
    grid = [{"operator": "==", "thresholdValue": value, "representation": icon, "text": "{0}{1}"} for value, icon in rules]
    grid.append({"operator": "Default", "thresholdValue": None, "representation": "Blank", "text": "{0}{1}"})
    return {"columnMatch": f"^{column}$", "formatter": 18, "formatOptions": {"thresholdsOptions": "icons", "thresholdsGrid": grid}}


def time_picker(days):
    choices = [{"durationMs": n * DAY_MS} for n in (1, 2, 7, 14, 30)]
    return {
        "type": 9,
        "name": "parameters",
        "content": {
            "version": "KqlParameterItem/1.0",
            "style": "pills",
            **LOGS,
            "parameters": [{
                "id": "b1d5f0a4-6d5b-4a55-8a0b-6a1f0f3f7c01",
                "version": "KqlParameterItem/1.0",
                "name": "TimeRange",
                "label": "Time range",
                "type": 4,
                "isRequired": True,
                "value": {"durationMs": days * DAY_MS},
                "typeSettings": {"selectableValues": choices, "allowCustom": True},
            }],
        },
    }


def panel_item(panel):
    content = {
        "version": "KqlItem/1.0",
        "query": read_query(panel["query"]),
        "size": 4 if panel["chart"] == "tiles" else 0,
        "title": panel["title"],
        "noDataMessage": panel.get("empty", "No data for this period."),
        # No "timeContext" here, which means "set in query": every query states its own period.
        # A period set here would be applied on top, and would cut off the panels that look further back.
        **LOGS,
        "visualization": CHARTS[panel["chart"]],
    }
    if panel["chart"] == "tiles":
        content["tileSettings"] = {
            "titleContent": {"columnMatch": "Metric", "formatter": 1},
            "leftContent": {"columnMatch": "Value", "formatter": 12, "formatOptions": {"palette": "auto"}},
            "secondaryContent": {"columnMatch": "Compared", "formatter": 1},
            "showBorder": True,
        }
    if panel["chart"] == "line":
        content["chartSettings"] = {"xAxis": "Time", "yAxis": ["Failed"], "group": "System", "showLegend": True}
    if panel["chart"] == "columns":
        content["chartSettings"] = {"xAxis": "Day", "yAxis": ["Alerts"], "group": "Severity", "showLegend": True}
    if panel["chart"] == "table":
        content["gridSettings"] = {"formatters": [icon_column(name, rules) for name, rules in ICONS.items()]}
    if "select" in panel:
        content["exportFieldName"] = panel["select"]
        content["exportParameterName"] = panel["select"]
    item = {"type": 3, "name": panel["query"], "customWidth": str(panel["width"]), "content": content}
    if "needs" in panel:
        item["conditionalVisibility"] = {"parameterName": panel["needs"], "comparison": "isNotEqualTo", "value": ""}
    return item


def arm_template(config, workbook):
    return {
        "$schema": "https://schema.management.azure.com/schemas/2019-04-01/deploymentTemplate.json#",
        "contentVersion": "1.0.0.0",
        "parameters": {"workspaceName": {"type": "string",
                                         "metadata": {"description": "The Log Analytics workspace that Sentinel runs on"}}},
        "resources": [{
            "type": "Microsoft.Insights/workbooks",
            "apiVersion": "2022-04-01",
            "name": config["id"],
            "location": "[resourceGroup().location]",
            "kind": "shared",
            "properties": {
                "displayName": config["title"],
                "serializedData": json.dumps(workbook, ensure_ascii=False),
                "version": "1.0",
                "sourceId": "[resourceId('Microsoft.OperationalInsights/workspaces', parameters('workspaceName'))]",
                "category": "sentinel",
            },
        }],
    }


def main():
    config = yaml.safe_load((HERE / "dashboard.yaml").read_text(encoding="utf-8"))
    intro = {"type": 1, "name": "intro", "content": {"json": f"## {config['title']}\nTimes are UTC. Read from the top: what changed, what is waiting, then why."}}
    workbook = {
        "version": "Notebook/1.0",
        "items": [intro, time_picker(7), *(panel_item(p) for p in config["panels"])],
        "$schema": "https://github.com/Microsoft/Application-Insights-Workbooks/blob/master/schema/workbook.json",
    }
    build = HERE / "build"
    build.mkdir(exist_ok=True)
    for name, data in (("workbook.json", workbook), ("workbook-arm.json", arm_template(config, workbook))):
        (build / name).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"built build/{name}")
    print(f"{len(config['panels'])} panels")


if __name__ == "__main__":
    main()
```

`fill_queries.py`:

```python
"""Take the queries out of the built workbook and fill in the parameters, as the workbook does.

    python fill_queries.py                                      # 8 to 15 December 2026
    python fill_queries.py 2026-12-01 2026-12-08 198.51.100.7   # another period and address

Writes build/queries/*.kql, ready for kqlcheck.py or preview.py.
"""
import ipaddress
import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
GRAINS = [(1, "5m"), (2, "15m"), (7, "1h"), (30, "6h")]


def checked_address(text):
    try:
        return str(ipaddress.ip_address(text))
    except ValueError:
        raise SystemExit(f"{text!r} is not an IP address") from None


def values(start="2026-12-08", end="2026-12-15", address="203.0.113.45"):
    first, last = datetime.fromisoformat(start), datetime.fromisoformat(end)
    if first >= last:
        raise SystemExit("the start must be before the end")
    grain = next((g for days, g in GRAINS if last - first <= timedelta(days=days)), "1d")
    return {
        "TimeRange:start": f"datetime({first.isoformat()}Z)",
        "TimeRange:end": f"datetime({last.isoformat()}Z)",
        "TimeRange:grain": grain,
        "Address": checked_address(address),
    }


def fill(text, params):
    """Replace each {Name}. A name nobody set is an error, not an empty string."""
    def value(match):
        if match[1] not in params:
            raise SystemExit(f"no value for {match[0]}")
        return params[match[1]]
    return re.sub(r"\{([A-Z][A-Za-z]*(?::[a-z]+)?)\}", value, text)


def main():
    params = values(*sys.argv[1:4])
    workbook = json.loads((HERE / "build" / "workbook.json").read_text(encoding="utf-8"))
    out = HERE / "build" / "queries"
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.kql"):
        old.unlink()
    panels = [item for item in workbook["items"] if item["type"] == 3]
    for item in panels:
        (out / f"{item['name']}.kql").write_text(fill(item["content"]["query"], params), encoding="utf-8")
    print(f"filled {len(panels)} queries: {params['TimeRange:start']} to {params['TimeRange:end']}, "
          f"grain {params['TimeRange:grain']}, address {params['Address']}")


if __name__ == "__main__":
    main()
```

`preview.py`:

```python
"""Draw the dashboard as one web page, so you can see it without a Sentinel workspace.

    python preview.py                       # the Kusto emulator at http://localhost:8080
    python preview.py CLUSTER_URL DATABASE  # a real cluster, signed in with `az login`

Runs build/queries/*.kql (see fill_queries.py) and writes build/preview.html.
Needs: pip install azure-kusto-data pyyaml
"""
import re
import sys
from html import escape
from pathlib import Path

import yaml

from load_sample import connect

HERE = Path(__file__).resolve().parent
COLOURS = {"Entra ID": "#009fc0", "SSH": "#d95926", "Windows": "#8a78f0",
           "High": "#ff4d5e", "Medium": "#ffb020", "Low": "#7f8ea6"}
MARKS = {"High": "▲", "Medium": "◆", "Low": "●", "CHECK": "▲", "ok": "✓"}
STYLE = """
body { margin: 0; padding: 1.5rem; background: #05060a; color: #d6e2f2; font: 15px/1.5 system-ui, sans-serif; }
h1 { font-size: 1.4rem; } h2 { font-size: 1rem; margin: 0 0 .75rem; }
main { display: grid; grid-template-columns: repeat(20, 1fr); gap: 1rem; }
section { background: #0c111c; border: 1px solid #223; border-radius: 8px; padding: 1rem; min-width: 0; overflow-x: auto; }
.tiles { display: flex; flex-wrap: wrap; gap: 1rem; } .tile { flex: 1 1 9rem; }
.tile b { display: block; font-size: 2rem; line-height: 1.2; } small, .key, text { color: #9fb0c8; fill: #9fb0c8; }
table { border-collapse: collapse; width: 100%; font-size: .9rem; } th { font-size: .8rem; } th, td { text-align: left; padding: .3rem 1rem .3rem 0; border-top: 1px solid #223; }
.n { text-align: right; } svg { width: 100%; height: auto; display: block; } text { font-size: 11px; }
.key span { margin-right: 1rem; } .key i { display: inline-block; width: .7rem; height: .7rem; border-radius: 2px; margin-right: .3rem; }
@media (max-width: 800px) { main { display: block; } section { margin-bottom: 1rem; } }
"""
W, H, LEFT, BOTTOM, TOP = 640, 220, 36, 22, 10


def cell(value):
    text = "" if value is None else f"{value:%Y-%m-%d %H:%M}" if hasattr(value, "strftime") else f"{value:g}" if isinstance(value, float) else str(value)
    colour = COLOURS.get(text) if text in ("High", "Medium", "Low") else "#ff4d5e" if text == "CHECK" else "#3dff9a"
    mark = f'<span style="color:{colour}">{MARKS[text]}</span> ' if text in MARKS else ""
    return mark + escape(text)


def table(columns, rows):
    kind = [' class="n"' if rows and all(isinstance(r[i], (int, float)) for r in rows) else "" for i in range(len(columns))]
    head = "".join(f"<th{kind[i]}>{escape(c)}</th>" for i, c in enumerate(columns))
    body = "".join("<tr>" + "".join(f"<td{kind[i]}>{cell(v)}</td>" for i, v in enumerate(r)) + "</tr>" for r in rows)
    return f"<table><tr>{head}</tr>{body}</table>"


def tiles(_, rows):
    return '<div class="tiles">' + "".join(
        f'<div class="tile">{escape(name)}<b>{value:,}</b><small>{escape(note)}</small></div>' for name, value, note in rows) + "</div>"


def frame(top, times, marks, names):
    """The parts both charts share: a scale from zero, dates below, and a key."""
    y = H - BOTTOM
    lines = "".join(f'<line x1="{LEFT}" x2="{W}" y1="{y - f * (y - TOP):.1f}" y2="{y - f * (y - TOP):.1f}" stroke="#223"/>'
                    f'<text x="{LEFT - 6}" y="{y - f * (y - TOP) + 4:.1f}" text-anchor="end">{top * f:g}</text>' for f in (0, .5, 1))
    days = sorted({t.replace(hour=0, minute=0, second=0) for t in times})
    step = (W - LEFT) / len(days)
    dates = "".join(f'<text x="{LEFT + (i + .5) * step:.1f}" y="{H - 6}" text-anchor="middle">{d.day} {d:%b}</text>' for i, d in enumerate(days))
    key = "".join(f'<span><i style="background:{COLOURS.get(n, "#7f8ea6")}"></i>{escape(n)}</span>' for n in names)
    return f'<svg viewBox="0 0 {W} {H}" role="img">{lines}{marks}{dates}</svg><div class="key">{key}</div>'


def nice_top(highest):
    return next(n * 10 ** p for p in range(9) for n in (2, 4, 10) if n * 10 ** p >= highest)


def line(columns, rows):
    times, names = sorted({r[0] for r in rows}), sorted({r[1] for r in rows})
    top, y = nice_top(max(r[2] for r in rows)), H - BOTTOM
    place = {t: LEFT + (i + .5) * (W - LEFT) / len(times) for i, t in enumerate(times)}
    marks = ""
    for name in names:
        mine = [(t, n) for t, system, n in rows if system == name]
        points = " ".join(f"{place[t]:.1f},{y - n / top * (y - TOP):.1f}" for t, n in mine)
        marks += f'<polyline points="{points}" fill="none" stroke="{COLOURS.get(name, "#7f8ea6")}" stroke-width="2"/>'
        peak, most = max(mine, key=lambda p: p[1])
        label_y = max(y - most / top * (y - TOP) - 5, TOP + 8)
        marks += f'<text x="{place[peak] - 5:.1f}" y="{label_y:.1f}" text-anchor="end">{most}</text>'
    return frame(top, times, marks, names)


def columns_chart(columns, rows):
    days = sorted({r[0] for r in rows})
    names = [n for n in ("High", "Medium", "Low", "Informational") if any(r[1] == n for r in rows)]
    counts = {(r[0], r[1]): r[2] for r in rows}
    top, y = nice_top(max(sum(counts.get((d, n), 0) for n in names) for d in days)), H - BOTTOM
    step, marks = (W - LEFT) / len(days), ""
    for i, day in enumerate(days):
        base = y
        for name in names:
            tall = counts.get((day, name), 0) / top * (y - TOP)
            if tall:
                marks += (f'<rect x="{LEFT + (i + .25) * step:.1f}" y="{base - tall:.1f}" width="{step / 2:.1f}" height="{tall - 2:.1f}" '
                          f'fill="{COLOURS.get(name, "#7f8ea6")}"><title>{day:%d %b}: {counts[day, name]} {name}</title></rect>')
                base -= tall
    return frame(top, days, marks, names)


DRAW = {"tiles": tiles, "line": line, "columns": columns_chart, "table": table}


def main():
    url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080"
    database = sys.argv[2] if len(sys.argv) > 2 else "NetDefaultDB"
    config = yaml.safe_load((HERE / "dashboard.yaml").read_text(encoding="utf-8"))
    sections = []
    with connect(url) as client:
        for panel in config["panels"]:
            query = (HERE / "build" / "queries" / f"{panel['query']}.kql").read_text(encoding="utf-8")
            result = client.execute(database, query).primary_results[0]
            names, rows = [c.column_name for c in result.columns], [list(r) for r in result]
            body = DRAW[panel["chart"]](names, rows) if rows else f"<p>{escape(panel.get('empty', 'No data for this period.'))}</p>"
            address = re.search(r'parse_ipv4\("([^"]*)"\)', query)
            title = panel["title"].replace("{Address}", address[1] if address else "")
            sections.append(f'<section style="grid-column: span {panel["width"] // 5}"><h2>{escape(title)}</h2>{body}</section>')
    page = (f'<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            f'<title>{escape(config["title"])}</title><style>{STYLE}</style><h1>{escape(config["title"])}</h1><main>{"".join(sections)}</main></html>')
    (HERE / "build" / "preview.html").write_text(page, encoding="utf-8")
    print(f"drew build/preview.html with {len(sections)} panels")


if __name__ == "__main__":
    main()
```

`check.sh`:

```bash
#!/bin/sh
# Build the workbook, then run every query it contains and compare with the expected output.
# Usage: ./check.sh                        (the Kusto emulator on localhost:8080)
#        ./check.sh CLUSTER_URL DATABASE   (a real cluster; run `az login` first)
cd "$(dirname "$0")" || exit 1
PY="${PYTHON:-python3}"
"$PY" load_sample.py "$@" || exit 1
"$PY" build_workbook.py || exit 1
"$PY" fill_queries.py || exit 1
"$PY" ../kqlcheck.py build/queries "$@" > build/actual.txt
if diff -u expected.txt build/actual.txt; then
    echo "✓ every panel in the workbook returns what expected.txt says"
else
    echo "✗ some panels differ (see the diff above)"
    exit 1
fi
```

Make `expected.txt` yourself the first time: run the four commands in `check.sh`, compare the results with the steps above, then save them with `python ../kqlcheck.py build/queries > expected.txt`.

> [!CHALLENGE]
> Add a second parameter: a drop-down for the system (all, Entra ID, Windows, SSH) that filters panels 3 and 5. You'll need a parameter item of type 2 in `build_workbook.py`, a value for it in `fill_queries.py`, and one more line in the two queries.

## Quick reference

| Task | How |
|---|---|
| the current state of each incident | `summarize arg_max(TimeGenerated, *) by IncidentNumber`, then filter |
| the period before | `let before = start - (end - start);` |
| count under a condition | `countif(x)`, `dcountif(y, x)` |
| the page's period | `{TimeRange:start}`, `{TimeRange:end}`, `{TimeRange:grain}` |
| the same in Azure Data Explorer | `_startTime`, `_endTime` |
| open a detail panel from a row | `exportFieldName`, `exportParameterName`, `conditionalVisibility` |
| let the query set the period | leave out `timeContext` ("Set in query") |
| quiet or broken? | hours since the last event against the source's own longest gap |

## Self-check

1. Why does `SecurityIncident | where Status == "New" | count` give the wrong number?
2. Why does the headline panel need the time range to be "Set in query"?
3. What does a median time to close leave out?
4. Why does the data panel compare each source with itself instead of a fixed limit?
5. Why does `check.sh` take the queries from the built workbook instead of from `panels/`?

:::answer
1. Every change adds a row, so incidents that were new once and are closed now still have a row that says `New`. Take the last row per incident first.
2. It also reads the period before. If the workbook filters every table to the chosen period, there's nothing left to compare with.
3. Every incident that isn't closed yet, so ignoring the hard ones makes it look better.
4. Laptops are quiet all weekend and servers aren't. One limit would raise false alarms for the first or miss a fault in the second.
5. Because the workbook is what people will use. A mistake in the build, such as a missing include, would pass a check that only looks at the source files.
:::
