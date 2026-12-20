---
title: "M17: Delegates, lambdas and events"
group: "Part 3: Collections and functional C#"
summary: Func and Action, lambdas, closures, custom delegates, multicast, events, and the observer pattern.
status: outline
---
## What this module will cover

- Delegates as types for methods
- `Func`, `Action`, `Predicate`
- Lambdas and closures (and the loop-capture trap)
- Events: declaring, raising, subscribing, unsubscribing
- `EventHandler<T>` and event args
- Strategy and observer patterns with lambdas

## Project

**Stock price alerts**: a ticker raises `PriceChanged` events; subscribers add threshold alerts written as lambdas; unsubscribe cleanly.

Like Part 1, the full module will include explanations, helpful hints, practice exercises with hidden solutions, the project with a step-by-step solution, a quick-reference table and self-check questions.
