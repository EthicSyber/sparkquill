---
title: "M23: Async and await"
group: "Part 4: Robust code"
summary: Task and Task<T>, async/await, concurrency with WhenAll, cancellation, async streams, Channel<T>, and the classic pitfalls.
status: outline
decks: [csharp]
---
## What this module will cover

- What `await` actually does
- `Task`, `Task<T>`, `ValueTask`
- `WhenAll`, `WhenAny`, throttling
- `CancellationToken`, timeouts
- `IAsyncEnumerable`, `Channel<T>`
- Pitfalls: `async void`, `.Result`, missed awaits

## Project

**Parallel downloader**: fetch many (simulated) resources concurrently with a concurrency limit, progress reporting, cancellation with Ctrl+C, and retries.

Like Part 1, the full module will include explanations, helpful hints, practice exercises with hidden solutions, the project with a step-by-step solution, a quick-reference table and self-check questions.
