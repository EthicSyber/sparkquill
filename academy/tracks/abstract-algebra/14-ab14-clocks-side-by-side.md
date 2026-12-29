---
title: "AB14: Clocks side by side"
group: "Unit 1: Symmetry and groups"
summary: Two groups next to each other make a larger one. Sometimes, two clocks are really one.
---
## What you'll learn

- how to build a large group from two small ones
- the order of a pair
- when two clocks are the same as one large clock

## Pairs

Put two clocks next to each other, one with 2 numbers and one with 3. A position of both is a pair, such as (1, 2). To add two pairs, add on each clock by itself:

- (1, 2) and (1, 2) make (0, 1), because on the first clock, 1 and 1 make 0, and on the second one, 2 and 2 make 1.

> [!NOTE]
> For two groups $`G`$ and $`H`$, the **direct product** $`G \times H`$ is the group of all pairs. Each part is worked out in its own group. It has as many members as the product of the two sizes.

All four rules hold, because they hold on each side. $`Z_2 \times Z_3`$ has 6 members.

## The order of a pair

When is a pair home? When **both** parts are home. That's the thought from [AB5](/tracks/abstract-algebra/ab05-home-again), with clocks instead of loops:

> [!NOTE]
> The order of a pair is the least common multiple of the orders of its parts.

In $`Z_4 \times Z_6`$, take the pair (2, 2). On the clock with 4 numbers, 2 has the order 2. On the clock with 6 numbers, 2 has the order 3. So the pair has the order 6.

## Two clocks or one?

Start at (0, 0) in $`Z_2 \times Z_3`$, and add (1, 1) again and again:

> (1, 1), (0, 2), (1, 0), (0, 1), (1, 2), (0, 0)

All 6 pairs! So one member makes everything. The group is cyclic, and that means it's a clock with 6 numbers. Two small clocks are one large one:

```math
Z_2 \times Z_3 \cong Z_6
```

The sign $`\cong`$ says that both are the same group with other names. The next lesson is about it.

Now try $`Z_2 \times Z_2`$. The pair (1, 1) is home after 2 steps, and so are the others. Nobody reaches all 4 pairs. So this is **not** the clock with 4 numbers. It's the group of the rectangle.

> [!NOTE]
> $`Z_m \times Z_n`$ is one large clock exactly if $`m`$ and $`n`$ share no factor.

> *Why?* The largest order that a pair can have is the least common multiple of $`m`$ and $`n`$. It's as large as $`m \cdot n`$ only if they share no factor. ∎

You've met this before, as two clocks at once in [DM76](/tracks/discrete-math/dm76-two-clocks-at-once). If you know the rest for 3 and the rest for 5, you know the rest for 15.

## Take a clock apart

Backward, it's just as useful. $`12 = 4 \cdot 3`$, and 4 and 3 share no factor. So the clock with 12 numbers is a clock with 4 and one with 3. But you can't cut the 4 into 2 and 2.

> [!PITFALL]
> $`Z_2 \times Z_6`$ has 12 members, but it isn't $`Z_{12}`$. The largest order is 6.

> [!TIP]
> `clockorders(4, 6)` ([try it](/math#clockorders%284%2C%206%29)) counts how many pairs have which order.

## Practice

1. How many members does $`Z_4 \times Z_6`$ have?
2. In $`Z_4 \times Z_6`$, what's (3, 5) and (2, 4) together? Write the pair.
3. In $`Z_4 \times Z_6`$, what undoes (1, 2)? Write the pair.
4. What's the order of (1, 1) in $`Z_4 \times Z_6`$?
5. What's the order of (2, 3) in $`Z_4 \times Z_6`$?
6. What's the largest order in $`Z_6 \times Z_{10}`$?
7. Is $`Z_3 \times Z_5`$ one large clock?
8. Is $`Z_6 \times Z_9`$ one large clock?
9. How many members of $`Z_2 \times Z_2 \times Z_2`$ have the order 2?

:::solution Answers
1. $`24`$, because $`4 \cdot 6 = 24`$.
2. (1, 3). $`3 + 2 = 5`$ is 1 on the first clock, and $`5 + 4 = 9`$ is 3 on the second one.
3. (3, 4), because $`1 + 3 = 4`$ and $`2 + 4 = 6`$.
4. $`12`$, the least common multiple of 4 and 6.
5. $`2`$. Both parts have the order 2.
6. $`30`$, the least common multiple of 6 and 10.
7. Yes. 3 and 5 share no factor.
8. No. 6 and 9 share the factor 3.
9. $`7`$. All 8 of them except (0, 0, 0).
:::

## Self-check

> [!CHECK]
> - How do you add two pairs?
> - What's the order of a pair?
> - When are two clocks really one?
