---
title: "AB23: Sizes that are missing"
group: "Unit 2: Inside a group"
summary: Not every divisor belongs to a subgroup. The smallest counterexample has 12 members, and two theorems tell you what's sure.
---
## What you'll learn

- a group with 12 members and no subgroup with 6
- for which divisors there's always a subgroup
- how to use that without knowing the group

## Twelve even permutations

$`A_4`$ is the group of the even permutations of 4 things. It has 12 members:

- $`e`$
- three double swaps: $`(1 2)(3 4)`$, $`(1 3)(2 4)`$ and $`(1 4)(2 3)`$, with the order 2
- eight loops of 3, with the order 3

These are the turns of a tetrahedron, a pyramid with four equal triangles. Lagrange allows subgroups with 1, 2, 3, 4, 6 and 12 members. Which ones are there? $`\{e\}`$ and everything, 2 for each double swap, 3 for each loop, and 4: $`e`$ with the three double swaps. But 6?

> [!NOTE]
> $`A_4`$ has 12 members, but **no** subgroup with 6.

> Suppose $`H`$ has 6 members. Then there are only two cosets: $`H`$ and the rest. Take any $`a`$ outside. Then $`aH`$ is the rest. Where's $`a^2`$? If it were outside, then $`a^2 H = aH`$, and canceling gives $`aH = H`$, which is false. So $`a^2`$ is in $`H`$. And if $`a`$ is inside, $`a^2`$ is, too. So **all squares** are in $`H`$. But every loop of 3 is a square: $`(1 2 3) = (1 3 2)^2`$. That's 8 loops, and only 6 places. ∎

## What's sure

For some divisors, you can always count on a subgroup:

> [!NOTE]
> - **Cauchy's theorem:** if a prime $`p`$ divides $`|G|`$, there's a member with the order $`p`$.
> - **Sylow's theorem:** if a power of a prime $`p^k`$ divides $`|G|`$, there's a subgroup with $`p^k`$ members.

The proofs count cleverly, and you'll find one in the next unit. For now, use them:

A group with 72 members? $`72 = 8 \cdot 9`$, so there are subgroups with 2, 4, 8, 3 and 9 members for sure. With 6 members, there may be one or not.

In $`A_4`$, $`12 = 4 \cdot 3`$. The powers of primes are 2, 4 and 3, and those subgroups are there. 6 isn't a power of a prime, and that's the one that's missing.

## Which groups are complete?

For commutative groups, nothing is missing: there's a subgroup for every divisor. So a missing size always means that the order matters.

> [!PITFALL]
> Cauchy is about primes only. A group with 4 members doesn't need a member with the order 4: think of the rectangle.

> [!TIP]
> `subgroups(A_4)` ([try it](/math#subgroups%28A_4%29)) shows the sizes 1, 2, 3, 4 and 12, and `members(A_4)` ([try it](/math#members%28A_4%29)) shows the orders.

## Practice

1. How many members of $`A_4`$ have the order 3?
2. How many members of $`A_4`$ have the order 2?
3. How many subgroups of $`A_4`$ have 3 members?
4. How many subgroups does $`A_4`$ have in all?
5. Does a group with 30 members always have a member with the order 5?
6. Does Sylow's theorem promise a subgroup with 6 members in a group with 24?
7. A group has 72 members. What's the largest power of 2 for which there's surely a subgroup?
8. Does $`S_4`$ have a member with the order 6?
9. Does $`S_4`$ have a subgroup with 6 members?

:::solution Answers
1. $`8`$, the loops of 3.
2. $`3`$, the double swaps.
3. $`4`$. Each one has two loops, and $`\frac{8}{2} = 4`$.
4. $`10`$: one with 1 member, three with 2, four with 3, one with 4, and everything.
5. Yes. 5 is a prime and divides 30.
6. No. 6 isn't a power of a prime.
7. $`8`$, because $`72 = 8 \cdot 9`$.
8. No. With 4 things, the orders are 1, 2, 3 and 4.
9. Yes. Leave the 4 alone, and mix the other three.
:::

## Self-check

> [!CHECK]
> - Which subgroup is missing in $`A_4`$?
> - What does Cauchy's theorem promise?
> - For which sizes can you count on a subgroup?
