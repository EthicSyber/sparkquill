---
title: "S0: The business case and setup"
group: "Arc 0: Setup"
summary: What a SIEM does, what Harbor Credit Union needs, the sample logs you'll analyze, and the Sentinel project.
labs: [dotnet-cli-workflow, linux-incident-triage]
---
## Why

Before writing code, you need to know what problem you're solving and for whom. Security tools fail most often not because the code is wrong, but because they alert on the wrong things, or so often that people stop reading.

## What a SIEM does

A **SIEM** (Security Information and Event Management) system does four things:

| Step | What it means | Sentinel lesson arc |
|---|---|---|
| Collect | read logs from many systems | Arc 1, Arc 4 (files, streaming) |
| Normalize | turn different formats into one event shape | Arc 1–2 (records, interfaces) |
| Detect | apply rules that spot attacks | Arc 2–3 (rule classes, LINQ) |
| Respond | alert, report, track cases | Arc 4–5 (events, API, database) |

## Who uses Sentinel

| Person | Needs | What it means for the code |
|---|---|---|
| IT analyst | "Tell me what to look at first." | alerts with severity, few false positives |
| IT manager | "Are attacks going up?" | daily counts, trends, top attackers |
| Auditor | "Prove you monitor member logins." | alerts stored with timestamps and who handled them |

## The attacks we'll detect

- **Brute force:** many failed logins for **one account** in a short time.
- **Credential stuffing:** failed logins for **many accounts** from **one IP**, using passwords leaked from other sites.
- **Impossible travel:** one account logs in from two countries too far apart for the time between them.
- **Success after failures:** a successful login right after a burst of failures, which may mean the attacker got in.
- **Web probing:** requests for `/wp-admin`, `/.env`, `' OR 1=1` and similar, from scanners or injection attempts.

## Setup

```bash
dotnet new console -n Sentinel
cd Sentinel
mkdir data
dotnet run
```

Save this sample as `data/auth.log`. It's the authentication log from Harbor's online banking portal: one event per line, in `key=value` style.

```text
2026-11-14T08:01:22Z FAIL user=jsmith ip=203.0.113.45 method=password
2026-11-14T08:01:25Z FAIL user=jsmith ip=203.0.113.45 method=password
2026-11-14T08:01:29Z FAIL user=jsmith ip=203.0.113.45 method=password
2026-11-14T08:01:33Z FAIL user=jsmith ip=203.0.113.45 method=password
2026-11-14T08:01:36Z FAIL user=jsmith ip=203.0.113.45 method=password
2026-11-14T08:01:40Z OK user=jsmith ip=203.0.113.45 method=password
2026-11-14T08:03:10Z OK user=mgarcia ip=198.51.100.7 method=mfa
2026-11-14T08:04:02Z FAIL user=alee ip=192.0.2.200 method=password
2026-11-14T08:04:03Z FAIL user=bkhan ip=192.0.2.200 method=password
2026-11-14T08:04:03Z FAIL user=cwong ip=192.0.2.200 method=password
2026-11-14T08:04:04Z FAIL user=dpatel ip=192.0.2.200 method=password
2026-11-14T08:04:05Z FAIL user=eolsen ip=192.0.2.200 method=password
2026-11-14T08:10:00Z OK user=tnguyen ip=198.51.100.22 method=mfa
this line is garbage and must not crash anything
2026-11-14T08:12:44Z FAIL user=tnguyen ip=198.51.100.22 method=mfa
2026-11-14T08:12:59Z OK user=tnguyen ip=198.51.100.22 method=mfa
```

Before reading on, look at it the way an analyst would. Which lines would worry you?

> [!CHECK]
> - Lines 1–6: five failures for `jsmith` from one IP, then a **success**. Brute force that may have worked. That's the highest-priority finding here.
> - Lines 8–12: one IP tries five different accounts in three seconds. Credential stuffing.
> - `tnguyen` fails once and then succeeds: a typo. A good tool does **not** alert on this.
> - The garbage line: real logs always contain some. The tool must skip it, count it, and carry on.

## What you'll have at the end of the track

```text
$ dotnet run -- scan data/auth.log
Parsed 15 events (1 malformed line skipped)

[HIGH]   Possible account takeover: jsmith, 5 failures then success from 203.0.113.45
[MEDIUM] Credential stuffing: 192.0.2.200 tried 5 accounts in 3s
```

…and later the same findings served over an API and stored in a database.

> [!CHALLENGE]
> Write down three more rules you'd want Sentinel to have. For each one, name a likely **false positive**: an innocent situation that would trigger it. (Example: "10 failures in a minute" would fire on a member whose password manager has an old password saved.)

## Checkpoint

S0 done: you understand the business case, the users, the attacks, and you have `data/auth.log`. Next: **S1, Log events as records**.
