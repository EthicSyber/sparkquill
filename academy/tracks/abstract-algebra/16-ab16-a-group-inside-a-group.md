---
title: "AB16: A group inside a group"
group: "Unit 2: Inside a group"
summary: Some members of a group are a group of their own. One check is enough to find out.
---
## What you'll learn

- what a subgroup is
- how to check for one with little work
- why every group has at least one

## The turns alone

The square has eight moves. In [AB2](/tracks/abstract-algebra/ab02-eight-moves-of-a-square), you called the quarter turn $`q`$. From here on, it's $`t`$, the smallest turn, for every polygon:

```math
D_4 = \{e, \; t, \; t^2, \; t^3, \; f, \; tf, \; t^2 f, \; t^3 f\}
```

Now forget the flips. The four turns $`e, t, t^2, t^3`$ are still a group: two turns make a turn, doing nothing is a turn, and every turn can be turned back.

> [!NOTE]
> A **subgroup** is a set of members of a group that's a group itself, with the same operation.

Not every set works. $`\{e, t, f\}`$ isn't a subgroup, because $`tf`$ is missing. And the four flips alone aren't one either: two flips make a turn.

## What you have to check

A group has four rules. Do you have to check all of them again? No:

- **Brackets** don't matter in the whole group, so they don't matter for a part of it.
- **Closed:** you have to check that no product leads out.
- **Undo:** you have to check that everything can be undone inside.
- **Doing nothing:** if $`a`$ is there and can be undone inside, then $`a^{-1} a = e`$ is there, too.

And if there are only finitely many members, it gets even shorter:

> [!NOTE]
> A finite set of members, with at least one in it, is a subgroup as soon as **no product leads out of it**.

> Why? Take a member $`a`$ and go on: $`a, a^2, a^3`$ and so on. All of them stay in the set, and at some point you're home: $`a^n = e`$. So $`e`$ is in there. And the step before, $`a^{n-1}`$, undoes $`a`$. ∎

For infinite sets, that's not enough. The numbers 1, 2, 3 and so on are closed when you add, but nothing undoes 3.

## Look around

| Group | Subgroup | Why |
|---|---|---|
| whole numbers with $`+`$ | even numbers | even plus even is even |
| $`Z_{12}`$ | 0, 3, 6, 9 | multiples of 3 stay multiples of 3 |
| $`D_4`$ | $`e, t^2, f, t^2 f`$ | the moves of a rectangle that isn't a square |
| $`S_n`$ | even permutations | even and even is even, that's $`A_n`$ from [AB7](/tracks/abstract-algebra/ab07-even-or-odd) |
| fractions without 0, with $`\cdot`$ | positive fractions | plus times plus is plus |

Every group has two subgroups for free: $`\{e\}`$, and the whole group.

> [!PITFALL]
> The operation has to be the same. $`\{1, 2, 3, 4\}`$ is a group when you multiply on the clock with 5 numbers. But it isn't a subgroup of $`Z_5`$, because there, you add.

> [!TIP]
> `issubgroup(D_4, {e, t^2, f, t^2f})` ([try it](/math#issubgroup%28D_4%2C%20%7Be%2C%20t%5E2%2C%20f%2C%20t%5E2f%7D%29)) checks a set of members, and `members(D_4)` ([try it](/math#members%28D_4%29)) lists them all. Type `Z_12`, `U_15`, `D_4`, `S_4`, `A_4` or `Q_8` for a group.

## Practice

Is it a subgroup?

1. $`\{0, 4, 8\}`$ in $`Z_{12}`$
2. $`\{0, 3, 6\}`$ in $`Z_{12}`$
3. The three flips of a triangle in $`D_3`$
4. $`\{1, -1\}`$ in the fractions without 0, with $`\cdot`$
5. $`\{1, 4\}`$ in $`U_{15}`$
6. $`\{e, (1 2), (1 3)\}`$ in $`S_3`$

And now:

7. How many members does the smallest subgroup of any group have?
8. Which number is missing in $`\{0, 2, 4, 6\}`$, so that it's a subgroup of $`Z_{10}`$?
9. $`H`$ and $`K`$ are subgroups of the same group. Are the members that are in both of them always a subgroup, too?

:::solution Answers
1. Yes. $`4 + 8 = 12`$ is 0 on this clock.
2. No. $`3 + 6 = 9`$ is missing.
3. No. Two flips make a turn.
4. Yes. $`(-1) \cdot (-1) = 1`$, so nothing leads out.
5. Yes. $`4 \cdot 4 = 16`$, and that's 1 on this clock.
6. No. The two swaps after each other make a loop of 3.
7. $`1`$: only $`e`$.
8. $`8`$. Without it, 2 and 6 lead out of the set.
9. Yes. If $`a`$ and $`b`$ are in both, then $`ab`$ is in both, and so is what undoes $`a`$.
:::

## Self-check

> [!CHECK]
> - What's a subgroup?
> - What's enough to check for a finite set?
> - Which two subgroups does every group have?
