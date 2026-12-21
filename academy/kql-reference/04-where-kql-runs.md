---
title: Where KQL runs
group: Start here
summary: Azure Data Explorer, Microsoft Sentinel, Defender XDR advanced hunting, Log Analytics and Fabric all speak KQL. What differs between them, and two free ways to practise - the free Azure Data Explorer cluster and the Kusto emulator.
---
KQL is one language with one engine behind it, used in several Microsoft products. A query you learn on one runs on the others, as long as the tables it names exist there.

| Where | What it's for | Tables you query | Time column |
|---|---|---|---|
| **Azure Data Explorer** (ADX) | the big-data service KQL was made for: logs, telemetry, IoT | your own | your choice |
| **Microsoft Sentinel** | the SIEM: hunting, analytics rules, incidents | `SigninLogs`, `SecurityEvent`, `Syslog`, `CommonSecurityLog`... | `TimeGenerated` |
| **Microsoft Defender XDR** advanced hunting | hunting across endpoints, email, identity and cloud apps | `DeviceProcessEvents`, `DeviceNetworkEvents`, `EmailEvents`, `IdentityLogonEvents`... | `Timestamp` |
| **Azure Monitor Log Analytics** | logs and metrics from Azure resources and servers | `AzureActivity`, `Heartbeat`, `Perf`... | `TimeGenerated` |
| **Microsoft Fabric** Real-Time Intelligence | analytics on streaming data, in an Eventhouse | your own | your choice |

Sentinel is built on a Log Analytics workspace, so it uses the same tables and the same query window. Microsoft is moving Sentinel into the Defender portal, where Sentinel tables and Defender tables can be queried side by side in advanced hunting.

## What's the same everywhere

The operators (`where`, `summarize`, `join` and the rest), the scalar functions, the types and the pipe. Every query on this shelf except the [control commands](/kql-reference/glossary) would run in all of them, against tables with these names and columns.

## What differs

- **Tables.** Each product has its own. The [sample data](/kql-reference/sample-data) copies the shape of six real Sentinel and Defender tables, so the queries you write here carry over.
- **How far back you can look.** Defender XDR advanced hunting keeps 30 days of its own data by default (90 with some licences). Sentinel and Log Analytics keep what the workspace's retention setting says. In ADX you decide.
- **Control commands.** Only ADX, Fabric and the emulator let you run `.create table`, `.ingest` and other commands that start with a dot. In Sentinel and Defender you can only query.
- **A few extra operators.** Log Analytics has some of its own, and some ADX plugins aren't enabled everywhere. The [errors](/kql-reference/errors) page shows what happens when you use one that isn't there.
- **Limits.** Each product caps how many rows a query returns and how long it may run. Defender advanced hunting, for example, returns at most 100,000 rows.

## Practise for free

You don't need an Azure subscription or a company Sentinel to learn KQL. Pick one of these, then load [the sample data](/kql-reference/sample-data).

### The free Azure Data Explorer cluster (any computer)

Microsoft gives anyone with a Microsoft account (an Outlook.com or Hotmail address works) one free ADX cluster, with no credit card. It holds up to 100 GB of data and 10 databases, and it lasts for a year, which Microsoft may renew. You use it in your browser.

1. Go to [aka.ms/kustofree](https://aka.ms/kustofree) and sign in.
2. Choose **Create cluster**, give the cluster and its first database a name, accept the terms, and wait a minute or two.
3. Open **Query** in the left menu, pick your database, and run `print "hello"`.

This is the easiest choice on a Mac with an Apple chip, because the emulator below needs an Intel or AMD processor.

### The Kusto emulator (Linux or Windows, x64)

The emulator is the real Kusto engine in a Docker container. It's free, works offline, and needs no account. It's what produced every result on this shelf.

```bash
docker run -d --name kusto -e ACCEPT_EULA=Y -m 4G -p 8080:8080 \
  mcr.microsoft.com/azuredataexplorer/kustainer-linux:latest
```

Setting `ACCEPT_EULA=Y` accepts the emulator's licence. The image is about 5 GB and needs an x64 processor with AVX2: ARM processors, including Apple Silicon Macs, aren't supported. Once it's running, it answers at `http://localhost:8080`, with a database called `NetDefaultDB`. Send it queries from Python (see [how to query KQL from Python](/kql-reference/how-to-query-kql-from-python)), from Kusto.Explorer on Windows, or with `curl`. You can check which engine you have with a control command:

```kql
.show version
| project BuildVersion, ProductVersion
```

```text
BuildVersion  | ProductVersion
--------------+------------------------------------
1.0.9851.6510 | 2026.12.21.0329-2651-c3983c7-master
(1 row)
```

The emulator is for learning and testing only: it has no security and must never hold real data or face a network.

### Other ways in

- **Log Analytics demo workspace**: Microsoft runs a workspace with sample data you can query in the Azure portal after signing in. Its tables and contents change over time, so its results won't match this shelf.
- **Sentinel or Defender at work**: if your job gives you access, every hunting query on this shelf will run there once you swap in your own time range. Ask before you query production data you weren't given for this.

## Versions

KQL has no version numbers. The engine is updated continuously in the cloud, new functions appear in the Microsoft Learn documentation as they ship, and old queries keep working. The emulator's `latest` image follows the cloud engine closely; this shelf was run on build 2026.12.
