---
title: "M14: Interfaces"
group: "Part 2: Object-oriented C#"
summary: Defining and implementing interfaces, programming to abstractions, default and static interface members, explicit implementation, and built-in interfaces.
status: outline
---
## What this module will cover

- Interfaces as contracts; implementing several
- Interface vs abstract class
- `IComparable<T>`, `IEquatable<T>`, `IDisposable`
- Default interface members and static abstract members
- Explicit implementation
- Dependency inversion in small programs

## Project

**Notification center**: `INotifier` implemented by console, file and fake-SMS notifiers; a `NotificationService` that depends only on the interface, plus a sortable `Message` (`IComparable`).

Like Part 1, the full module will include explanations, helpful hints, practice exercises with hidden solutions, the project with a step-by-step solution, a quick-reference table and self-check questions.
