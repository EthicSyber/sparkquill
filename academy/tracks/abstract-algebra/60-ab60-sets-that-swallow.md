---
title: "AB60: Sets that swallow"
group: "Unit 4: Rings and polynomials"
summary: Even times anything is even. Sets with this habit are called ideals, and they're for rings what normal subgroups are for groups.
---
## What you'll learn

- what an ideal is
- why every ideal of the whole numbers has one generator
- what kernels have to do with it

## Even times anything

The even numbers are closed under plus. But they can do more: an even number times **any** number is even. They swallow the whole ring.

> [!NOTE]
> A subset $`I`$ of a commutative ring $`R`$ is an **ideal** if
>
> - it's a subgroup with plus, and
> - $`ra`$ is in $`I`$ for every $`a`$ in $`I`$ and every $`r`$ in $`R`$.

The simplest ideals are the multiples of one member: $`(a) = \{ra\}`$ for all $`r`$ in $`R`$. They're called **principal ideals**. $`(2)`$ are the even numbers, $`(0)`$ is only 0, and $`(1)`$ is the whole ring.

If a unit $`u`$ is in $`I`$, then $`u^{-1}u = 1`$ is, too, and so is everything. So a field has only two ideals: $`(0)`$ and the whole field.

## Mix two of them

$`(12, 18)`$ is the smallest ideal with 12 and 18 in it. It has all mixes $`12s + 18t`$. By [DM68](/tracks/discrete-math/dm68-two-jugs-of-water), these are the multiples of $`\gcd(12, 18) = 6`$. So $`(12, 18) = (6)`$.

> [!NOTE]
> In a Euclidean ring, every ideal is a principal ideal.

> **Why?** Take a member $`b \ne 0`$ of $`I`$ whose size is as small as possible. Divide any $`a`$ in $`I`$ by it: $`a = qb + r`$. Then $`r = a - qb`$ is in $`I`$, too, and it's smaller than $`b`$. So $`r = 0`$, and $`a`$ is a multiple of $`b`$. ∎

So $`\mathbb{Z}`$ has only the ideals $`(0), (1), (2), (3)`$ and so on. "$`a`$ divides $`b`$" now reads: $`(b)`$ is inside $`(a)`$. Dividing turns into containing: $`(12)`$ is inside $`(6)`$, and $`(6)`$ is inside $`(3)`$.

It's different in $`\mathbb{Z}[x]`$. $`(2, x)`$ has all polynomials whose last number is even. If it were $`(f)`$, then $`f`$ would divide 2 and $`x`$, so $`f`$ would be 1 or $`-1`$. But 1 isn't in there.

And in $`\mathbb{Z}[\sqrt{-5}]`$ from the last lesson, $`(2, 1 + \sqrt{-5})`$ has no single generator. It's one of Kummer's "ideal numbers": a common divisor of 2 and $`1 + \sqrt{-5}`$ that isn't a number, but a set. With such sets as factors, everything is unique again.

## Kernels

A **ring homomorphism** keeps both operations, and it sends 1 to 1:

```math
f(a + b) = f(a) + f(b), \qquad f(ab) = f(a) \cdot f(b)
```

Its kernel is everything that goes to 0. It's a subgroup, and it swallows: from $`f(a) = 0`$ follows $`f(ra) = f(r) \cdot 0 = 0`$. So kernels are ideals.

**An example.** Put 2 in for $`x`$: $`f(p) = p(2)`$ goes from $`\mathbb{Q}[x]`$ to $`\mathbb{Q}`$. The kernel has all polynomials with the zero 2, and that's the ideal $`(x - 2)`$.

> [!PITFALL]
> A smaller ring inside a ring isn't an ideal. $`\mathbb{Z}`$ is inside $`\mathbb{Q}`$, but $`\frac{1}{2} \cdot 3`$ isn't whole. And an ideal usually isn't a ring of its own here, because the 1 is missing.

> [!TIP]
> `gcd(12, 18, 30)` ([try it](/math#gcd%2812%2C%2018%2C%2030%29)) gives the one generator of the ideal $`(12, 18, 30)`$, and `gcdmod(x^2 - 1, x^3 - 1, Z_5)` ([try it](/math#gcdmod%28x%5E2%20-%201%2C%20x%5E3%20-%201%2C%20Z_5%29)) does it for polynomials.

## Practice

What's the positive generator of the ideal in $`\mathbb{Z}`$?

1. $`(20, 28)`$
2. $`(9, 16)`$
3. The numbers that are in $`(6)`$ and in $`(10)`$

Is it an ideal?

4. All polynomials in $`\mathbb{Q}[x]`$ with $`p(0) = p(1) = 0`$
5. All polynomials in $`\mathbb{Q}[x]`$ with $`p(0) = 1`$
6. All polynomials in $`\mathbb{Q}[x]`$ of the form $`c`$, only numbers

And now:

7. How many ideals does $`Z_{12}`$ have?
8. How many ideals does the field $`Z_{13}`$ have?
9. What's the monic generator of $`(x^2 - 1, x^2 + x)`$ in $`\mathbb{Q}[x]`$?

:::solution Answers
1. $`4`$. $`\gcd(20, 28) = 4`$.
2. $`1`$. They share no factor, so it's all of $`\mathbb{Z}`$.
3. $`30`$. The least common multiple.
4. Yes. Sums and multiples of such polynomials are 0 there, too. It's $`(x^2 - x)`$.
5. No. $`1 + 1 = 2`$, and 0 is missing.
6. No. $`x \cdot c`$ isn't a number.
7. $`6`$. One for each divisor of 12, as with the subgroups.
8. $`2`$. $`(0)`$ and $`(1)`$.
9. $`x + 1`$. $`(x - 1)(x + 1)`$ and $`x(x + 1)`$.
:::

## Self-check

> [!CHECK]
> - What can an ideal do that a subgroup can't?
> - Why does every ideal of $`\mathbb{Z}`$ have one generator?
> - Why are kernels ideals?
