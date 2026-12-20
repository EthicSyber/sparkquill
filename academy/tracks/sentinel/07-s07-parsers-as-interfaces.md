---
title: "S7: Parsers and sinks as interfaces"
group: "Arc 2: Rules and findings"
summary: ILogParser for many log formats, IAlertSink for many outputs.
status: outline
---
## What this lesson will cover

- `ILogParser` implemented for auth logs, web access logs and firewall logs.
- `IAlertSink` for console, file and (later) API outputs.
- Choosing an interface over a base class.
- Default interface methods.
