---
title: "M19: Iterators and IEnumerable"
group: "Part 3: Collections and functional C#"
summary: How foreach works, IEnumerable and IEnumerator, yield return, lazy pipelines and their pitfalls.
status: outline
---
## What this module will cover

- `IEnumerable<T>` / `IEnumerator<T>`
- `yield return` and `yield break`
- Infinite and lazy sequences
- Writing your own LINQ-style operators
- Late argument validation pitfall

## Project

**Log file streamer**: lazily read, parse and filter a huge generated log file with your own `Where`-like and `Batch` iterators, using constant memory.

Like Part 1, the full module will include explanations, helpful hints, practice exercises with hidden solutions, the project with a step-by-step solution, a quick-reference table and self-check questions.
