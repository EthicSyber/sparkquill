---
title: "AB21: The size must fit"
group: "Unit 2: Inside a group"
summary: The number of members of a subgroup always divides the number of members of the group. The proof fits in one picture.
---
## What you'll learn

- the most useful fact about finite groups
- why it's true
- how it saves you a lot of searching

## Fill it with tiles

In the family tree of the square, there were subgroups with 1, 2, 4 and 8 members, but none with 3, 5, 6 or 7. Now you can see why.

A group with 12 members and a subgroup $`H`$ with 4 members: the cosets of $`H`$ are tiles with 4 members each. They fill the group without gaps and without overlaps.

```graph
alt: A rectangle with 12 dots, cut into three columns with 4 dots each. The columns are called H, aH and bH.
title: Three tiles with four members each
grid: none
x: -0.6..6.6
y: -0.4..5.2
segment (0, 0) (0, 4)
segment (2, 0) (2, 4)
segment (4, 0) (4, 4)
segment (6, 0) (6, 4)
segment (0, 0) (6, 0)
segment (0, 4) (6, 4)
point (1, 0.5)
point (1, 1.5)
point (1, 2.5)
point (1, 3.5)
point (3, 0.5)
point (3, 1.5)
point (3, 2.5)
point (3, 3.5)
point (5, 0.5)
point (5, 1.5)
point (5, 2.5)
point (5, 3.5)
text (1, 4.6) "H"
text (3, 4.6) "aH"
text (5, 4.6) "bH"
```

So 12 has to be a multiple of 4.

> [!NOTE]
> **Lagrange's theorem:** if $`H`$ is a subgroup of a finite group $`G`$, then the number of members of $`H`$ divides the number of members of $`G`$.

> The whole proof: all cosets are as large as $`H`$, no two of them overlap, and every member is in one. ∎

The number of members is written $`|G|`$. The number of cosets is the **index** of $`H`$, written $`[G : H]`$:

```math
|G| = [G : H] \cdot |H|
```

## What it saves you

Which subgroups can a group with 15 members have? Only ones with 1, 3, 5 or 15 members. You know that before you've seen the group.

And if you have found 8 members of a subgroup of a group with 24 members, and then a ninth one, you know that there are at least 12.

> **Another example.** $`H`$ has 6 members and $`K`$ has 35, in the same group. What can they share? What they share is a subgroup of both, so its size divides 6 and 35. That leaves only 1: they share nothing but $`e`$. ∎

## More than half is everything

A subgroup with more than half of the members has to be the whole group, because the next smaller divisor of $`|G|`$ is at most half of it. That's a handy test: if a rule about products holds for more than half of a group, look closely. Often, it holds everywhere.

> [!PITFALL]
> Lagrange says which sizes are **impossible**. It doesn't promise that a subgroup exists for every divisor. In [AB23](/tracks/abstract-algebra/ab23-sizes-that-are-missing), you'll see a group with 12 members and no subgroup with 6.

> [!TIP]
> `issubgroup(D_4, {e, t, f})` ([try it](/math#issubgroup%28D_4%2C%20%7Be%2C%20t%2C%20f%7D%29)) tells you when a size can't fit.

## Practice

1. Can a group with 20 members have a subgroup with 8 members?
2. How many sizes are possible for the subgroups of a group with 15 members?
3. A group has 60 members, and a subgroup has 12. How many cosets are there?
4. A group has 35 members. How many members does a subgroup have at least, if it isn't just $`\{e\}`$?
5. In the same group, one subgroup has 6 members and another one has 35. How many members do they share?
6. A subgroup with 8 members has the index 3. How many members does the group have?
7. A group has a subgroup with 4 members and one with 6 members. How many members does the group have at least?
8. Can $`S_5`$ have a subgroup with 7 members?
9. A subgroup of $`S_4`$ has more than 12 members. How many does it have?

:::solution Answers
1. No. 8 doesn't divide 20.
2. $`4`$: 1, 3, 5 and 15.
3. $`5`$, because $`\frac{60}{12} = 5`$.
4. $`5`$. The divisors are 1, 5, 7 and 35.
5. $`1`$. No larger number divides both.
6. $`24`$, because $`3 \cdot 8 = 24`$.
7. $`12`$. Both 4 and 6 have to divide it.
8. No. 7 doesn't divide $`5! = 120`$.
9. $`24`$. More than half is everything.
:::

## Self-check

> [!CHECK]
> - What does Lagrange's theorem say?
> - Which three facts about cosets prove it?
> - What does it **not** promise?
