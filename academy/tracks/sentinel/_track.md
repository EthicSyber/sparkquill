---
title: "Sentinel: Security Log Analyzer"
summary: A business case for cyber. Build a SIEM-lite tool that parses login and web logs, detects attacks like brute force and credential stuffing, raises alerts, and serves them over an API.
project: Security log analyzer (SIEM-lite) → Alerts API
school: C# and .NET
order: 3
decks: [csharp, sysrecon-linux, sysrecon-windows]
quiz: sentinel-quiz
labs: [sentinel-events-and-parsing, linux-incident-triage, windows-powershell-triage, python-security-toolkit]
tags: [csharp, blue-team]
---
## The business case

**Harbor Credit Union** (a fictional company) has about 40,000 members, an online banking portal and a three-person IT team. They can't afford a commercial SIEM. Their auditors want evidence that someone watches for attacks on member accounts. Right now the logs pile up and nobody reads them.

Your job, over this track, is to build **Sentinel**:

1. **Ingest** authentication, web and firewall logs, in several formats, without crashing on bad lines.
2. **Detect** suspicious patterns: brute-force logins, credential stuffing, logins from impossible locations, scanning and injection attempts.
3. **Alert** the team with clear findings and severity, without flooding them with noise.
4. **Report** the numbers that management and auditors ask for: failed logins per day, top offending IPs, time to respond.
5. **Serve** everything through a small, secure web API.
6. **Show** it on a live dashboard that the whole team can keep open.

Every lesson adds one real capability, and the C# concepts come in because Sentinel needs them, the same way they do in Pocket Quest.

> [!NOTE]
> All IP addresses in this track come from ranges reserved for documentation (`192.0.2.x`, `198.51.100.x`, `203.0.113.x`), and the company and people are made up. Build and test only against logs you own or are allowed to analyze.

> [!TIP]
> Did Pocket Quest first? Sentinel moves a bit faster through the basics and links back to the matching Pocket Quest lesson or reference page whenever you want a deeper look.
