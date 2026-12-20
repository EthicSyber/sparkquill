---
title: "S4: Keys, identity and value equality"
group: "Arc 1: Events and parsing"
summary: record struct keys like (User, Ip), and why equality decides whether grouping works.
status: outline
---
## What this lesson will cover

- `record struct LoginKey(string User, IPAddress Ip)`.
- Case-insensitive user names: `JSmith` vs `jsmith`.
- Value vs reference equality in grouping and de-duplication.
- Tuples as lightweight keys.
