---
title: "L6 Part 2: virtual and override"
group: "Arc 2: Abstractions"
summary: Polymorphism: one Describe() on Character that each subclass overrides.
status: outline
---
## What this lesson will cover

- Why: `Hero.Status()` and `Enemy.Describe()` do the same job under two names.
- `virtual` methods with a default body vs `abstract` methods with none.
- `override` in Hero and Enemy; calling the parent's version with `base.Describe()`.
- Polymorphism: a `List<Character>` where each `Describe()` call runs the real type's version.
- Pitfall: forgetting `override` hides the method instead (warning CS0114, the `new` modifier).
- Challenge: an abstract `int RollAttack()` on Character, implemented differently by Hero and Enemy.
