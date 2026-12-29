---
title: "AB48: Plus and times together"
group: "Unit 4: Rings and polynomials"
summary: Whole numbers, clocks, polynomials and matrices can all add and multiply. What do they have in common? Eight short rules.
---
## What you'll learn

- what a ring is
- which rings you already know
- why $`0`$ times anything is $`0`$, and minus times minus is plus

## Two operations

A group has one operation. But numbers have two, plus and times, and one rule connects them: $`a(b + c) = ab + ac`$.

> [!NOTE]
> A **ring** is a set in which you can add and multiply, with these rules:
>
> - With plus, it's a commutative group. Its neutral member is called $`0`$.
> - Times is associative: $`(ab)c = a(bc)`$. And there's a $`1`$ with $`1 \cdot a = a \cdot 1 = a`$.
> - Both fit together: $`a(b + c) = ab + ac`$ and $`(a + b)c = ac + bc`$.

If $`ab = ba`$ is always true, the ring is **commutative**. Nobody asks for a way to divide. That's what makes rings interesting.

## You know many

| Ring | A member | Commutative? |
|---|---|---|
| whole numbers $`\mathbb{Z}`$ | $`-7`$ | yes |
| fractions $`\mathbb{Q}`$ | $`\frac{2}{3}`$ | yes |
| the clock $`Z_{12}`$ | $`5`$ | yes |
| polynomials $`\mathbb{Z}[x]`$ | $`x^2 - 3x + 1`$ | yes |
| square matrices with 2 rows | see [LA0](/tracks/linear-algebra/la00-a-list-with-a-meaning) and later | no |

On the clock $`Z_{12}`$, you add and multiply as always, and then take the rest after dividing by 12. In [AB0](/tracks/abstract-algebra/ab00-back-in-its-place) and later, $`Z_{12}`$ only added, and the group $`U_{12}`$ only multiplied. Now they're one thing.

The natural numbers 0, 1, 2 and so on aren't a ring, because nothing takes you back from 3 to 0. The even numbers have no 1, so here, they aren't one either.

## What follows from the rules

You've known since school that $`0 \cdot a = 0`$. But it isn't among the rules. Is it true in every ring?

> **Why?** $`0 + 0 = 0`$, so $`0 \cdot a = (0 + 0) \cdot a = 0 \cdot a + 0 \cdot a`$. Take $`0 \cdot a`$ away on both sides, and $`0 = 0 \cdot a`$ is left. ∎

And minus times minus?

> **Why?** $`(-a) \cdot b + a \cdot b = (-a + a) \cdot b = 0`$. So $`(-a)b`$ is the opposite of $`ab`$. Do it twice: $`(-a)(-b)`$ is the opposite of $`a(-b)`$, and that's the opposite of $`ab`$. So it's $`ab`$ itself. ∎

You don't need money or number lines for it. It's true on every clock and for every matrix, because it follows from the rules.

> [!PITFALL]
> Not everything from school follows. From $`ab = 0`$, you can't conclude that $`a`$ or $`b`$ is $`0`$. On $`Z_{12}`$, $`3 \cdot 4 = 0`$. The next lesson is about that.

> [!TIP]
> `ring(Z_12)` ([try it](/math#ring%28Z_12%29)) sorts the numbers of a clock. The lessons of this unit explain every row.

## Practice

Calculate on the clock $`Z_{12}`$.

1. $`7 + 8`$
2. $`7 \cdot 8`$
3. $`-5`$, as a number from 0 to 11
4. $`(-5) \cdot (-5)`$
5. $`5 \cdot (4 + 9)`$

Is it a ring, with the usual plus and times?

6. All whole numbers that are multiples of 3
7. All fractions whose denominator is a power of 2, such as $`\frac{5}{8}`$ or $`3`$
8. All polynomials of degree 2, and nothing else

And now:

9. How many members does the ring of all matrices with 2 rows and 2 columns have, if the numbers are from $`Z_2`$?

:::solution Answers
1. $`3`$. $`15 - 12 = 3`$.
2. $`8`$. $`56 = 4 \cdot 12 + 8`$.
3. $`7`$. $`5 + 7 = 12`$, and that's 0.
4. $`1`$. $`25 = 2 \cdot 12 + 1`$, and $`7 \cdot 7 = 49`$ leaves 1, too.
5. $`5`$. $`4 + 9`$ is 1 here, and $`5 \cdot 1 = 5`$.
6. No. The 1 is missing.
7. Yes. Sums, products and opposites keep such a denominator.
8. No. $`x^2 - x^2 = 0`$ doesn't have degree 2, and the 1 is missing.
9. $`16`$. Four places with 2 choices each: $`2^4 = 16`$.
:::

## Self-check

> [!CHECK]
> - Which rule connects plus and times?
> - What may be missing in a ring that a group always has?
> - Why is $`0 \cdot a = 0`$ in every ring?
