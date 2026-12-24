---
title: "F1.2: One shape for everything"
group: "Level 1: Solid (blazelens)"
summary: Bring six sets of columns into one shape with the same names, types and words, give every account one spelling, and write tests that hold the shape in place.
decks: [kql]
labs: [linux-pipes-and-text]
tags: [kql, blue-team, sentinel]
---
## What you'll build

One function, `Activity()`, that has everything from all six logs in the same nine columns. Then a question about an account needs no knowledge of any log:

```text
$ python lens.py ask ask/one-account.kql
At                   Feed     Kind          Source         Target      Detail
-------------------  -------  ------------  -------------  ----------  ------------------------
2026-12-10 14:04:00  cloud    api call      198.51.100.77  cloud       ListBuckets
2026-12-10 14:07:45  windows  login failed  10.0.1.21      srv-file01  file share
2026-12-10 14:15:00  cloud    api call      198.51.100.77  cloud       GetObject reports/01.pdf
2026-12-10 14:15:22  cloud    api call      198.51.100.77  cloud       GetObject reports/02.pdf
2026-12-10 14:15:44  cloud    api call      198.51.100.77  cloud       GetObject reports/03.pdf
2026-12-10 14:16:06  cloud    api call      198.51.100.77  cloud       GetObject reports/04.pdf
2026-12-10 14:16:28  cloud    api call      198.51.100.77  cloud       GetObject reports/05.pdf
2026-12-10 14:16:50  cloud    api call      198.51.100.77  cloud       GetObject reports/06.pdf
2026-12-10 14:17:12  cloud    api call      198.51.100.77  cloud       GetObject reports/07.pdf
2026-12-10 14:17:34  cloud    api call      198.51.100.77  cloud       GetObject reports/08.pdf
2026-12-10 14:17:56  cloud    api call      198.51.100.77  cloud       GetObject reports/09.pdf
```

This is Mira on Thursday afternoon. One of these lines has another source than the others. Hold on to that thought.

## What you'll learn

- How to choose the columns that six sources share
- What `union` does when two columns have the same name and different types
- One spelling for an account, without letting strangers in
- A fixed list of words for what happened
- Tests that hold a shape in place while the code behind it changes

## Step 1: choose the shape

It's tempting to keep all columns of all logs. Then the shape has forty columns, most of them empty, and every question has to know them all. Ask the other way round: **what does everybody who asks need?**

| Column | Type | Meaning |
|---|---|---|
| `No` | long | the number of the line, as proof |
| `At` | datetime | when, in UTC |
| `Feed` | string | which log says so |
| `Kind` | string | what happened, from a fixed list |
| `Account` | string | the account, in one spelling |
| `Source` | string | the address it came from |
| `Target` | string | the machine, address or service it went to |
| `Bytes` | long | how much was sent, where a log knows it |
| `Detail` | string | one more thing worth reading |

Whatever has no place here isn't lost. With `No` you get back to the line.

> [!NOTE]
> Microsoft Sentinel has such a shape for many kinds of events, called ASIM. It has many more columns, because it has to suit everybody. If you work with Sentinel, use it. You'll understand it better once you have made a small one yourself, and all the decisions in this lesson are in it too.

## Step 2: translate, one log at a time

```kql
(Raw | invoke ParseSshd()
    | where isnotempty(Result)
    | project No, At, Feed = "sshd", Kind = iff(Result == "Accepted", "login", "login failed"),
              Account = Account(User), Source, Target = Machine(Host), Bytes = long(null), Detail = Method),
```

Every log gets such a piece, and `union` puts them together. All pieces name all nine columns, also the ones that they have nothing for: `Bytes = long(null)`, `Account = ""`.

**`Kind` is a promise.** A question says `Kind == "login failed"`, and it has to find the failed logins of all logs, also of one that you add next year. So there are eleven words, and a test refuses a twelfth. `4625` and `Failed` are the languages of the logs. They end here.

## Step 3: one spelling for an account

```kql
.create-or-alter function with (
    docstring = "One spelling for an account: CORP\\Mira, Mira@corp.example.org and mira are all mira"
)
Account(name: string) {
    tolower(extract(@"^(?:[^\\@]+\\)?([^\\@]+)(?:@corp\.example\.org)?$", 1, name))
}
```

`CORP\mira`, `Mira@corp.example.org` and `mira` are the same person's account. The VPN writes `Mira Chen`, and no pattern can make `mira` out of that. You need to be told. So `People()` is a small table with full names and laptops, and the piece for the VPN looks up the name there.

In a real company, that table comes from the directory every night. Here it's typed in.

## Break it: a guest with the right name

Most queries of this kind cut off everything from the `@` on. It's one short expression:

```kql
datatable(User: string) ["Mira@corp.example.org", "mira@elsewhere.example", @"CORP\mira"]
| extend Short = tolower(tostring(split(tostring(split(User, "@")[0]), @"\")[-1])),
         Ours = Account(User)
```

```text
User                    Short  Ours
----------------------  -----  ----
Mira@corp.example.org   mira   mira
mira@elsewhere.example  mira
CORP\mira               mira   mira
```

With the short version, a guest from another company **becomes** Mira. Whoever may invite guests, or register an address somewhere, can put their deeds on her account in your data. Our pattern knows the name of our own company. For everybody else it gives an empty text.

Is empty good? It's better than wrong, but you can't see it. That's practice 2.

> [!PITFALL]
> Making things equal is a judgment: "these two are the same". When you bring names together, always ask who could make a name that lands on somebody else's.

## Break it: the same name, another type

Suppose you leave out the types. The firewall's bytes are a `long`, and for sshd you write `Bytes = 0`, which looks the same:

```kql
union
    (print Feed = "firewall", Bytes = tolong(28160)),
    (print Feed = "sshd", Bytes = toint(0))
| getschema
| project ColumnName, ColumnType
```

```text
ColumnName  ColumnType
----------  ----------
Feed        string
Bytes_long  long
Bytes_int   int
```

No error. KQL has made two columns out of one, and each of them is empty where the other one is full. The next query that says `sum(Bytes)` fails, and that's the good case. Now somebody "repairs" it with `Bytes_long`, and all is well until the next log.

That's why the test for the shape compares everything, names, types and order:

```kql
// test: the columns, their types and their order
Activity()
| getschema
| project Position = ColumnOrdinal, Column = strcat(ColumnName, ":", ColumnType)
| join kind=fullouter (
    print Expected = dynamic([
        "No:long", "At:datetime", "Feed:string", "Kind:string", "Account:string",
        "Source:string", "Target:string", "Bytes:long", "Detail:string"])
    | mv-expand with_itemindex = Position Expected to typeof(string)
    | project Position = toint(Position), Expected) on Position
| where Column != Expected
```

## Step 4: ask for a time, and only for that

```kql
Activity(from: datetime = datetime(2000-01-01), till: datetime = datetime(2100-01-01)) {
```

`Activity()` gives everything. `Activity(from, till)` gives a piece of time, from the first moment **up to but not including** the last. It sounds like a detail. But then Thursday is `Activity(datetime(2026-12-10), datetime(2026-12-11))`, and an event at midnight belongs to exactly one day. With `between`, both ends are included, and it would be counted twice. There's a test that two halves of a day add up to the day.

## Step 5: what have we got?

```text
$ python lens.py ask ask/kinds.kql
Kind              Feed      Events  Accounts  First                Last
----------------  --------  ------  --------  -------------------  -------------------
connection        firewall    1481         0  2026-12-07 07:13:44  2026-12-13 17:24:24
api call          cloud        403         8  2026-12-07 07:30:19  2026-12-13 15:17:46
login             windows      277         9  2026-12-07 07:31:01  2026-12-13 14:38:41
login failed      sshd         226         6  2026-12-07 00:55:46  2026-12-13 22:38:21
blocked           firewall     197         0  2026-12-07 00:20:49  2026-12-13 23:15:40
login             sshd          37         3  2026-12-07 12:16:12  2026-12-13 15:26:40
login failed      windows       31        10  2026-12-07 10:25:42  2026-12-11 13:12:49
address given     dhcp          24         0  2026-12-07 07:05:25  2026-12-11 08:55:48
address kept      dhcp          24         0  2026-12-07 11:05:25  2026-12-11 12:55:48
address returned  dhcp          24         0  2026-12-07 14:31:25  2026-12-11 17:13:48
tunnel closed     vpn           19         7  2026-12-07 16:27:10  2026-12-13 17:28:09
tunnel opened     vpn           19         7  2026-12-07 08:53:11  2026-12-13 09:09:09
api call denied   cloud         12         8  2026-12-07 09:36:34  2026-12-11 14:46:12
```

Read this table once like a person who's seeing the company for the first time. The web server had 226 failed logins and 37 good ones. That's normal for a server on the internet. 19 tunnels were opened and 19 were closed. And 24 addresses were given out, kept and returned. Everything comes in threes and pairs, as it should.

```text
$ python lens.py test
14 tests, 0 failed
```

The last test in `activity.kql` counts again: what was read, minus the lines from sshd that aren't logins, must all be in `Activity()`. In the first draft of a function like this one, a filter in the wrong place loses a kind of event, and nobody misses it.

## Practice

**1.** How many accounts failed to log in on more than one machine? Write it with `Activity()` only.

:::solution
```kql
Activity()
| where Kind == "login failed"
| summarize Failures = count(), Targets = make_set(Target) by Account
| where array_length(Targets) > 1
```

```text
Account  Failures  Targets
-------  --------  -------
```

Nobody did. The guessing on the web server and the mistyped passwords in the office have no names in common. It took five lines, and two different systems were asked.
:::

**2.** `Account()` gives an empty text for a name it doesn't know. Build a list that shows you when that happens.

:::solution
```kql
union
    (Raw | invoke ParseSshd() | where isnotempty(Result) | project Feed = "sshd", User),
    (Raw | invoke ParseWindows() | project Feed = "windows", User),
    (Raw | invoke ParseCloud() | where isnotnull(At) | project Feed = "cloud", User)
| where isempty(Account(User))
| summarize Times = count() by Feed, User
```

```text
Feed  User  Times
----  ----  -----
```

Today it's empty, and that's what you want to see. Make it a stored function next to `Unread()`. The two lists say the same thing about two steps: here's what we didn't understand.
:::

**3.** Add a column `Severity`? A colleague would like to have one, "since the other tools have it too".

:::answer
Ask what question it would answer. None of the six logs knows how bad something is. So `Activity()` would have to judge, and it only translates. Judging is the job of a rule that sees more than one event. If you mix the two, you have to translate everything again whenever somebody changes their mind about what's bad.
:::

## The files

:::solution functions/21-people.kql
```kql
.create-or-alter function with (docstring = "Who works here, with the laptop of each person")
People() {
    datatable(Person: string, FullName: string, Laptop: string) [
        "mira", "Mira Chen", "ws-01",
        "omar", "Omar Haddad", "ws-02",
        "lena", "Lena Vogel", "ws-03",
        "theo", "Theo Brandt", "ws-04",
        "ines", "Ines Duarte", "ws-05",
        "noor", "Noor Aziz", "ws-06",
        "paul", "Paul Okafor", "ws-07",
        "sofi", "Sofi Lindqvist", "ws-08"]
}
```
:::

:::solution functions/22-account.kql
```kql
.create-or-alter function with (
    docstring = "One spelling for an account: CORP\\Mira, Mira@corp.example.org and mira are all mira"
)
Account(name: string) {
    tolower(extract(@"^(?:[^\\@]+\\)?([^\\@]+)(?:@corp\.example\.org)?$", 1, name))
}
```
:::

:::solution functions/23-machine.kql
```kql
.create-or-alter function with (docstring = "One spelling for a machine: WS-01.corp.example.org is ws-01")
Machine(name: string) {
    tolower(replace_regex(name, @"(?i)\.corp\.example\.org$", ""))
}
```
:::

:::solution functions/30-activity.kql
```kql
.create-or-alter function with (docstring = "Everything that happened, in one shape, whatever log it comes from")
Activity(from: datetime = datetime(2000-01-01), till: datetime = datetime(2100-01-01)) {
    union
        (Raw | invoke ParseFirewall()
            | project No, At, Feed = "firewall", Kind = iff(Action == "allow", "connection", "blocked"),
                      Account = "", Source, Target, Bytes = Sent, Detail = strcat("port ", Port)),
        (Raw | invoke ParseSshd()
            | where isnotempty(Result)
            | project No, At, Feed = "sshd", Kind = iff(Result == "Accepted", "login", "login failed"),
                      Account = Account(User), Source, Target = Machine(Host), Bytes = long(null), Detail = Method),
        (Raw | invoke ParseWindows()
            | project No, At, Feed = "windows", Kind = iff(EventId == 4624, "login", "login failed"),
                      Account = Account(User), Source, Target = Machine(Computer), Bytes = long(null),
                      Detail = case(LogonType == 3, "file share", LogonType == 10, "remote desktop",
                                    strcat("type ", LogonType))),
        (Raw | invoke ParseCloud()
            | project No, At, Feed = "cloud", Kind = iff(Result == "SUCCESS", "api call", "api call denied"),
                      Account = Account(User), Source, Target = "cloud", Bytes = long(null),
                      Detail = trim_end(" ", strcat(Operation, " ", Thing))),
        (Raw | invoke ParseVpn()
            | lookup kind=leftouter (People() | project User = FullName, Person) on User
            | project No, At, Feed = "vpn", Kind = strcat("tunnel ", iff(Event == "connected", "opened", "closed")),
                      Account = coalesce(Person, tolower(User)), Source = Client, Target = Assigned,
                      Bytes = long(null), Detail = ""),
        (Raw | invoke ParseDhcp()
            | project No, At, Feed = "dhcp",
                      Kind = strcat("address ", case(Event == "Assign", "given", Event == "Renew", "kept", "returned")),
                      Account = "", Source = Address, Target = Machine(Computer), Bytes = long(null),
                      Detail = "")
    | where At >= from and At < till
}
```
:::

:::solution ask/kinds.kql
```kql
Activity()
| summarize Events = count(), Accounts = dcountif(Account, Account != ""), First = min(At), Last = max(At) by Kind, Feed
| order by Events desc, Kind asc, Feed asc
```
:::

:::solution ask/one-account.kql
```kql
Activity(datetime(2026-12-10 14:00), datetime(2026-12-10 14:18))
| where Account == "mira"
| project At, Feed, Kind, Source, Target, Detail
| order by At asc, Feed asc
| take 12
```
:::

:::solution tests/activity.kql
```kql
// test: the columns, their types and their order
Activity()
| getschema
| project Position = ColumnOrdinal, Column = strcat(ColumnName, ":", ColumnType)
| join kind=fullouter (
    print Expected = dynamic([
        "No:long", "At:datetime", "Feed:string", "Kind:string", "Account:string",
        "Source:string", "Target:string", "Bytes:long", "Detail:string"])
    | mv-expand with_itemindex = Position Expected to typeof(string)
    | project Position = toint(Position), Expected) on Position
| where Column != Expected

// test: only the words we agreed on
Activity()
| where Kind !in ("connection", "blocked", "login", "login failed", "api call", "api call denied", "tunnel opened", "tunnel closed",
                  "address given", "address kept", "address returned")
| summarize count() by Feed, Kind

// test: every spelling of an account
datatable(Written: string, Expected: string) [
    @"CORP\mira", "mira", "Mira@corp.example.org", "mira", "mira", "mira", "svc-backup", "svc-backup",
    "mira@elsewhere.example", "", "", ""]
| where Account(Written) != Expected

// test: a guest from another company isn't one of our accounts
print Got = Account("mira@elsewhere.example")
| where Got == "mira"

// test: every tunnel belongs to somebody who works here
Activity()
| where Feed == "vpn" and Account !in (People() | project Person)

// test: the pieces of a day add up to the day
let whole = toscalar(Activity(datetime(2026-12-10), datetime(2026-12-11)) | count);
let halves = toscalar(union Activity(datetime(2026-12-10), datetime(2026-12-10 12:00)), Activity(datetime(2026-12-10 12:00), datetime(2026-12-11)) | count);
print Whole = whole, Halves = halves
| where Whole != Halves or Whole == 0

// test: nothing that was read gets lost on the way
let read = toscalar(Raw | count) - toscalar(Unread() | count);
let notlogins = toscalar(Raw | invoke ParseSshd() | where isempty(Result) | count);
print Read = read, NotLogins = notlogins, Got = toscalar(Activity() | count)
| where Read != NotLogins + Got
```
:::

## Self-check

> [!CHECK]
> - Which columns did we leave out, and how do you get at them anyway?
> - What does `union` do with `Bytes: int` and `Bytes: long`?
> - Why does `Account()` know the name of the company?
> - Why does a stretch of time not include its end?

## Checkpoint

Every event has the same shape now. But the firewall doesn't know accounts. It says that `10.8.0.10` sent two gigabytes to the outside, and on that Thursday three people had this address, one after the other. In F1.3 you find out who it was.
