---
title: "AB78: Step by step down"
group: "Unit 5: Fields and codes"
summary: A formula with roots is a tower of fields. By Galois, it's also a staircase of subgroups. Some groups have no such staircase.
---
## What you'll learn

- what a root does to the group
- when a group can be taken apart in small steps
- why $`S_5`$ gets stuck

## What does a root add?

A formula with roots is a tower: in each step, you add an $`n`$-th root of a number that you already have. What's the group of one step?

Let the $`n`$-th roots of one be there already. They're a clock: $`1, w, w^2`$ and so on. Add $`r = \sqrt[n]{c}`$. The other zeros of $`x^n - c`$ are $`rw, rw^2`$ and so on. So an automorphism sends $`r`$ to $`rw^k`$, and two of them in a row add the exponents.

> [!NOTE]
> If the $`n`$-th roots of one are there, adding an $`n`$-th root gives a group that's part of a clock. So it's commutative.

And adding the roots of one is commutative, too: $`w \to w^k`$, as for the fifth roots in [AB75](/tracks/abstract-algebra/ab75-swap-the-zeros).

## Down the stairs

By [AB76](/tracks/abstract-algebra/ab76-two-family-trees), the tower of fields is a chain of subgroups, each one normal in the one before. And each quotient is commutative.

> [!NOTE]
> A group $`G`$ is **solvable** if there's a chain from $`G`$ down to $`\{e\}`$ in which each group is normal in the one before, and each quotient is commutative.

> [!NOTE]
> **Galois:** the zeros of a polynomial can be written with plus, minus, times, divided and roots exactly if its Galois group is solvable.

$`S_3`$ goes down over $`Z_3`$. $`S_4`$ goes down in three steps:

| From | To | Members | Quotient |
|---|---|---|---|
| $`S_4`$ | $`A_4`$ | 24 to 12 | $`Z_2`$ |
| $`A_4`$ | the double swaps and $`e`$ | 12 to 4 | $`Z_3`$ |
| the double swaps and $`e`$ | $`\{e\}`$ | 4 to 1 | $`Z_2 \times Z_2`$ |

So there's a formula for degree 4: a square root, a cube root, and two more square roots. Ferrari's method does exactly that.

## A test that always works

How do you find the steps? Look at the **commutators** $`aba^{-1}b^{-1}`$ from [AB46](/tracks/abstract-algebra/ab46-there-and-back). In a commutative group, they're all $`e`$. So if $`G/H`$ is commutative, every commutator is in $`H`$. The smallest possible $`H`$ is what the commutators make. Take it, and do the same again and again. If you arrive at $`\{e\}`$, the group is solvable. If you get stuck, it isn't.

## Five things are too many

> [!NOTE]
> $`S_5`$ and $`A_5`$ aren't solvable.

> **Why?** Let $`H`$ be a subgroup with all loops of three things out of 1 to 5. In [AB46](/tracks/abstract-algebra/ab46-there-and-back), you saw that two such loops that share only one thing have a loop of three as their commutator. For example, $`(1 \; 2 \; 3)`$ and $`(3 \; 4 \; 5)`$ share only 3. With five things, every loop of three comes up like this, because you can rename the things. So the commutators of $`H`$ make a subgroup that has all loops of three again. You never get rid of them, and never arrive at $`\{e\}`$. ∎

It needs $`3 + 3 - 1 = 5`$ things. With four things, two loops of three share two things, and the argument breaks down. That's the whole difference between degree 4 and degree 5!

$`A_5`$ is even a **simple** group: it has no normal subgroups except $`\{e\}`$ and itself. Its classes have 1, 12, 12, 15 and 20 members, as in [AB25](/tracks/abstract-algebra/ab25-sort-them-into-classes). A normal subgroup is made of whole classes, and $`e`$ is one of them. But no sum of them with the 1 divides 60, except 1 and 60.

> [!PITFALL]
> "Solvable" is about the group, not about the size. $`D_{100}`$ has 200 members and goes down in two steps. $`A_5`$ has 60 and doesn't move at all.

> [!TIP]
> `solvable(S_4)` ([try it](/math#solvable%28S_4%29)) walks down the stairs, and `solvable(S_5)` ([try it](/math#solvable%28S_5%29)) shows where it gets stuck.

## Practice

Is the group solvable?

1. $`D_5`$
2. $`A_5`$
3. $`Z_6 \times Z_{10}`$
4. $`S_4`$

How many members does the subgroup have that the commutators make?

5. In $`S_3`$
6. In $`D_4`$
7. In $`A_4`$
8. In $`S_5`$

And now:

9. A group has a normal subgroup with 5 members, and the quotient is $`Z_4`$. Is it solvable?

:::solution Answers
1. Yes. The turns are normal, and the quotient has 2 members.
2. No. It gets stuck at once.
3. Yes. It's commutative, so one step is enough.
4. Yes. Over $`A_4`$ and the double swaps.
5. $`3`$. The turns.
6. $`2`$. $`e`$ and the half turn.
7. $`4`$. The double swaps and $`e`$.
8. $`60`$. All even permutations, $`A_5`$.
9. Yes. A group with 5 members is a clock, so both steps are commutative.
:::

## Self-check

> [!CHECK]
> - Why does adding a root give a commutative step?
> - What does solvable mean?
> - Why do five things make a difference?
