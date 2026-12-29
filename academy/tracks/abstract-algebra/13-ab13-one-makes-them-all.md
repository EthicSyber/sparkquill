---
title: "AB13: One makes them all"
group: "Unit 1: Symmetry and groups"
summary: Some groups are made by a single member. They're all clocks.
---
## What you'll learn

- what a cyclic group is
- how many members make the whole group
- how to see that a group isn't cyclic

## Start with one

Take one member of a group, and do it again and again. You get $`a, a^2, a^3`$ and so on, until $`e`$ comes. All of these together are written as $`\langle a \rangle`$: everything that $`a`$ makes.

On the clock with 12 numbers, 8 makes 8, 4 and 0. In $`U_7`$, 2 makes 2, 4 and 1. And 3 makes everything: 3, 2, 6, 4, 5, 1.

> [!NOTE]
> A group is **cyclic** if a single member makes all the others. That member is a **generator**.

So $`U_7`$ is cyclic, with the generator 3. Every clock $`Z_n`$ is cyclic, with the generator 1. The turns of a polygon are, too.

## They're all clocks

In a cyclic group with $`n`$ members, each member is a power of $`a`$. To multiply two of them, add the exponents, and keep the rest after dividing by $`n`$:

```math
a^i a^j = a^{i + j}
```

But that's exactly how the clock with $`n`$ numbers works! So a cyclic group is a clock, only with other names on it. For $`U_7`$ with 3:

| Clock with 6 numbers | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| power of 3 in $`U_7`$ | 1 | 3 | 2 | 6 | 4 | 5 |

Multiplying above is adding below. You know this trick: it's how logarithms work.

So everything you know about clocks is true here as well:

- $`a^k`$ has the order $`\dfrac{n}{\gcd(k, n)}`$.
- There are $`\varphi(n)`$ generators. For $`n = 6`$, those are $`a`$ and $`a^5`$. In $`U_7`$, that's 3 and 5.

## Not every group is cyclic

How can you tell that a group is **not** cyclic? Look at the orders. A generator needs the order $`n`$. If nobody has it, there's no generator.

- $`U_8`$ has 4 members, 1, 3, 5 and 7. Each one undoes itself, so the largest order is 2. Not cyclic.
- $`D_4`$ has 8 members, but the largest order is 4. Not cyclic.
- $`S_3`$ has 6 members, but the largest order is 3. Not cyclic.

There's a faster way for the last two. A cyclic group is always commutative, because $`a^i a^j`$ and $`a^j a^i`$ are both $`a^{i+j}`$. So a group in which the order matters can't be cyclic.

> [!PITFALL]
> It doesn't work the other way around. $`U_8`$ is commutative, but it isn't cyclic.

> [!TIP]
> `primroot(7)` ([try it](/math#primroot%287%29)) finds the smallest generator of $`U_7`$, and `generators(20)` ([try it](/math#generators%2820%29)) lists the ones of a clock.

## Practice

Is it cyclic?

1. $`Z_{15}`$
2. $`U_5`$
3. $`U_{12}`$
4. $`D_3`$

A cyclic group has 20 members, and $`a`$ is a generator.

5. What's the order of $`a^8`$?
6. How many generators does the group have?
7. What's $`a^{13} a^{12}`$, as a power of $`a`$ with a small exponent? Give the exponent.
8. Which power of $`a`$ undoes $`a^6`$? Give the positive exponent below 20.

And last:

9. How many generators does $`U_{11}`$ have? It's cyclic.

:::solution Answers
1. Yes. Every clock is.
2. Yes. The powers of 2 are 2, 4, 3 and 1.
3. No. 5, 7 and 11 have the order 2, so nobody has the order 4.
4. No. The order of the moves matters.
5. $`5`$, because $`\frac{20}{4} = 5`$.
6. $`8`$, because $`\varphi(20) = 8`$.
7. $`5`$, because $`13 + 12 = 25`$, and 20 of them do nothing.
8. $`14`$, because $`6 + 14 = 20`$.
9. $`4`$. It's a clock with 10 numbers, and $`\varphi(10) = 4`$.
:::

## Self-check

> [!CHECK]
> - When is a group cyclic?
> - Why is every cyclic group a clock?
> - How do the orders show that a group isn't cyclic?
