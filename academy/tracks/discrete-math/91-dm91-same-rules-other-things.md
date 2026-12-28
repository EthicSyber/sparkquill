---
title: "DM91: Same rules, other things"
group: "Unit 6: The math behind encryption"
summary: Clocks, turns of a square and shuffles of cards all follow the same four rules. That's a group.
---
## What you'll learn

- what a group is, with four rules
- why the size of a part divides the size of the whole
- how one proof covers Fermat, Euler and much more

## Four rules

Look at what you did in this unit. You multiplied, had a 1, had inverses, and could set brackets as you liked. Nothing else was needed.

> [!NOTE]
> A **group** is a set with one operation $`*`$ for which these are true:
>
> 1. **Closed:** $`a * b`$ is in the set again.
> 2. **Brackets don't matter:** $`(a * b) * c = a * (b * c)`$.
> 3. **Neutral element:** there's an $`e`$ with $`e * a = a * e = a`$.
> 4. **Inverses:** for every $`a`$, there's an $`a^{-1}`$ with $`a * a^{-1} = a^{-1} * a = e`$.

If $`a * b = b * a`$ is always true as well, it's a **commutative** group.

## Groups everywhere

| Set | Operation | Neutral | How many |
|---|---|---|---|
| whole numbers | $`+`$ | 0 | infinitely many |
| the clock 0 to $`n - 1`$ | $`+`$ modulo $`n`$ | 0 | $`n`$ |
| 1 to $`p - 1`$ | $`\cdot`$ modulo $`p`$ | 1 | $`p - 1`$ |
| the numbers coprime to $`n`$ | $`\cdot`$ modulo $`n`$ | 1 | $`\varphi(n)`$ |
| rows of 8 bits | $`\oplus`$ | 00000000 | 256 |
| turns and flips of a square | one after the other | do nothing | 8 |
| orders of 52 cards | one after the other | leave them | $`52!`$ |

Not a group: the whole numbers with multiplication. 2 has no inverse there, because $`\frac{1}{2}`$ isn't whole. And 0 to 5 with multiplication modulo 6: 0, 2, 3 and 4 have no inverse.

The square and the cards aren't commutative: first a flip and then a turn isn't the same as the other way around. That's like the matrices in [linear algebra](/tracks/linear-algebra).

## A small table

Here's the group of the numbers coprime to 8, with multiplication modulo 8:

| $`\cdot`$ | 1 | 3 | 5 | 7 |
|---|---|---|---|---|
| **1** | 1 | 3 | 5 | 7 |
| **3** | 3 | 1 | 7 | 5 |
| **5** | 5 | 7 | 1 | 3 |
| **7** | 7 | 5 | 3 | 1 |

As in a sudoku, each number comes up once in each row and each column. That's true for every group: if $`a * x = a * y`$, then multiply by $`a^{-1}`$ from the left, and $`x = y`$.

## Parts and wholes

Take one element $`a`$ and its powers $`a, a^2, a^3, \ldots`$ until $`e`$ comes. They're a small group inside the large one, a **subgroup**. Its size is the **order** of $`a`$.

> [!NOTE]
> **Lagrange's theorem:** in a finite group, the size of every subgroup divides the size of the group.

> *Why?* Let $`H`$ be the subgroup. Take any element $`g`$, and multiply all of $`H`$ by it. You get a set $`gH`$ of the same size, because no two results are equal. Two such sets are either the same or have nothing in common. So they cut the whole group into equal pieces. ∎

For 1 to 10 modulo 11, the powers of 3 are $`H = \{1, 3, 4, 5, 9\}`$. And $`2H = \{2, 6, 8, 10, 7\}`$ is the rest. Two pieces with 5 elements each make 10.

So the order of $`a`$ divides the size of the group $`N`$, and that means:

```math
a^N = e
```

For the numbers 1 to $`p - 1`$, that's $`a^{p-1} \equiv 1`$: Fermat's little theorem. For the numbers coprime to $`n`$, it's $`a^{\varphi(n)} \equiv 1`$: Euler's theorem. **One** proof for both, and for all other groups, too.

> [!PITFALL]
> Lagrange doesn't say that there's an element for every divisor. The group modulo 8 above has 4 elements, but none has the order 4. All of them are 1 after two steps.

## What it's good for

Diffie–Hellman only needs powers in a group in which the way back is hard. So you can take **any** such group. The clocks of large primes are one choice. In [DM93](/tracks/discrete-math/dm93-adding-points-on-a-curve), there's a better one, made of points on a curve.

> [!TIP]
> `order(3, 11)` ([try it](/math#order%283%2C%2011%29)) gives the size of the subgroup, and `totient(8)` ([try it](/math#totient%288%29)) the size of the whole group.

## Practice

Is it a group?

1. The even numbers with $`+`$
2. The odd numbers with $`+`$
3. $`\{1, -1\}`$ with $`\cdot`$
4. The fractions without 0, with $`\cdot`$
5. 0 to 4 with $`\cdot`$ modulo 5

Think:

6. What's the inverse of 5 in the clock with 12 places and $`+`$?
7. How many elements does the group of the numbers coprime to 15 have?
8. A group has 13 elements. How many different sizes can a subgroup have?
9. Which orders are possible in a group with 12 elements? How many?

:::solution Answers
1. Yes. The sum of even numbers is even, 0 is even, and so is $`-a`$.
2. No. $`1 + 3 = 4`$ isn't odd, and 0 is missing.
3. Yes. $`(-1) \cdot (-1) = 1`$, so each one is its own inverse.
4. Yes. The inverse of $`\frac{a}{b}`$ is $`\frac{b}{a}`$.
5. No. 0 has no inverse. Without the 0, it's one.
6. $`7`$, because $`5 + 7 = 12 \equiv 0`$.
7. $`8`$, because $`\varphi(15) = 2 \cdot 4`$.
8. $`2`$, because 13 is prime. Only 1 and 13 divide it.
9. $`6`$: 1, 2, 3, 4, 6 and 12.
:::

## Self-check

> [!CHECK]
> - What are the four rules?
> - Why does each element come up once in each row of the table?
> - How does Fermat's theorem follow from Lagrange?

## Checkpoint

A group has one operation. With two of them, addition and multiplication, you get a **field**, and there's one with exactly 256 numbers. A byte fits: [DM92](/tracks/discrete-math/dm92-a-field-with-256-numbers).
