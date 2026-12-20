---
title: "S11: Collections for detection state"
group: "Arc 3: Analysis at scale"
summary: Dictionary per-IP stats, HashSet allow/block lists, Queue for windows.
status: outline
---
## What this lesson will cover

- `Dictionary<IPAddress, IpStats>` with `TryGetValue`.
- Allowlists and blocklists as `HashSet<IPAddress>`.
- `Queue<T>` for time windows.
- Memory growth: evicting old state.
