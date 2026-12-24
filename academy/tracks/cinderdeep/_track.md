---
title: "Cinderdeep: a stealth roguelike"
summary: "Build a game that draws its own screen: random levels, line of sight, drones that hunt and search, saved games and replays, and a bot that plays hundreds of rounds to check it's fair."
project: A turn-based stealth game for the terminal, playable after every lesson
school: C# and .NET
order: 5
decks: [csharp]
quiz: cinderdeep-quiz
labs: [csharp-repl-basics, dotnet-cli-workflow]
tags: [csharp, games]
---
## The game

A data centre called **Cinderdeep** burned, and was sealed with its backups inside. You steer a small salvage probe down through five levels to bring the core out. The fire is mostly out. The security drones never got the message.

```text
           #############
           #...........#
           #....@......#
           #...........
           ####.########
              #.#
              #.#     d
```

Every level is made by dice, so no two games are alike. You see only what's in your line of sight, and so do they.

A game like this, with random levels, turns and one life, is called a **roguelike**, after *Rogue* from 1980. It's a good first "real" game: there's no artwork to make, and everything interesting is code.

## How this track works

One project grows from lesson to lesson. Every lesson ends with a game you can play and, from D1 on, with tests that pass. Every lesson has:

1. **Why**: what the game needs now.
2. **Pseudocode**: the plan in plain words. Try it from there before you read on.
3. **Walkthrough**: the code, file by file.
4. **How it works**: the ideas behind it, with something you can measure.
5. **Challenge**, **self-check** and **checkpoint**.

**Before you start:** be comfortable with C# classes, records, collections, lambdas and a little LINQ. The C# Guide up to M18, or Pocket Quest up to L13, gets you there. You need the .NET 11 SDK and a normal terminal window of at least 80 by 26 characters.

## The path

| Lesson | The game can now... | You'll learn |
|---|---|---|
| D0 | take over the window and move an @ | escape codes, raw keys, giving the terminal back with `using` |
| D1 | load a map with walls | grids, `readonly record struct`, indexers, a core without a console |
| D2 | send drones after you | turns, a pure `Step`, tests written as pictures |
| D3 | make new levels for ever | seeds, your own dice, proving 10,000 levels can be finished |
| D4 | hide what you can't see | line of sight, exact fractions, a promise tested on every pair |
| D5 | find its own way | breadth-first search, Dijkstra, `PriorityQueue`, auto-explore |
| D6 | think like a guard | state machines with C# 15 unions, sound, sneaking up |
| D7 | give you tools | items, drone kinds from JSON, speed |
| D8 | save and replay | event recording, checksums, bug reports you can play |
| D9 | play itself | a bot, hundreds of games in parallel, balance by numbers |
| D10 | go to your friends | drawing only what changed, native AOT, one file |

## Related

- [Pocket Quest](/tracks/pocket-quest) builds a game too, but starts from zero and turns into a web API.
- [C# full scale](/tracks/csharp-full-scale) is the next step: large programs that grow over several lessons.
- [Unit testing](/tracks/csharp-guide/m24-testing) in the C# Guide, if tests are new to you.
