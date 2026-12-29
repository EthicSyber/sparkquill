---
title: "AB52: Divide them anyway"
group: "Unit 4: Rings and polynomials"
summary: Two whole numbers don't always divide, but there's always a rest that's smaller. The same is true with i, and that's enough for Euclid.
---
## What you'll learn

- how to divide Gaussian integers with a rest
- how to find their greatest common divisor
- why a small rest is worth so much

## A small rest

Divide $`5 + 2i`$ by $`2 + i`$:

```math
\frac{(5 + 2i)(2 - i)}{5} = \frac{12 - i}{5} = 2.4 - 0.2i
```

That isn't a Gaussian integer. But $`2`$ is close. Take it as the quotient, and look at what's left:

```math
5 + 2i - 2(2 + i) = 1
```

```graph
alt: The multiples of 2 + i are the corners of a grid of tilted squares. The point 5 + 2i lies inside one of them, one step to the right of the corner 4 + 2i.
title: The multiples of 2 + i, and a point between them
size: equal
x: -1..7
y: -1..5
segment (0, 0) (2, 1)
segment (0, 0) (-1, 2)
segment (2, 1) (4, 2)
segment (2, 1) (1, 3)
segment (4, 2) (6, 3)
segment (4, 2) (3, 4)
segment (6, 3) (5, 5)
segment (-1, 2) (1, 3)
segment (1, 3) (3, 4)
segment (3, 4) (5, 5)
segment (3, -1) (5, 0)
segment (3, -1) (2, 1)
segment (5, 0) (7, 1)
segment (5, 0) (4, 2)
segment (7, 1) (6, 3)
point (5, 2) "5 + 2i"
point (4, 2)
text (3.3, 2.2) "4 + 2i"
```

All multiples of $`2 + i`$ make a grid of tilted squares. Every number lies in one of the squares, and the nearest corner is never far.

> [!NOTE]
> For Gaussian integers $`a`$ and $`b \ne 0`$, there are $`q`$ and $`r`$ with $`a = qb + r`$ and $`N(r) < N(b)`$. Take the exact quotient, and round both parts to the nearest whole number.

> **Why?** Rounding changes each part by at most $`\frac{1}{2}`$. So the exact quotient and $`q`$ differ by a number whose norm is at most $`\frac{1}{4} + \frac{1}{4} = \frac{1}{2}`$. Multiply by $`b`$: $`N(r) \le \frac{1}{2} N(b)`$. ∎

A ring where you can divide with a smaller rest is called **Euclidean**. $`\mathbb{Z}`$ is one, with the absolute value as size. $`\mathbb{Z}[i]`$ is one, with the norm.

## Euclid again

In [DM67](/tracks/discrete-math/dm67-euclids-shortcut), you found the greatest common divisor by dividing again and again. All it needs is a rest that gets smaller:

```math
11 + 3i = (1 - i)(1 + 8i) + (2 - 4i)
```

```math
1 + 8i = (-1 + i)(2 - 4i) + (-1 + 2i)
```

```math
2 - 4i = (-2)(-1 + 2i) + 0
```

So $`-1 + 2i`$ divides both, and so does its associate $`2 + i`$. Every other common divisor divides it. As in [DM68](/tracks/discrete-math/dm68-two-jugs-of-water), you can go back up and write it as a mix of the two numbers that you started with.

## What you get for it

One consequence is worth more than all the others:

> [!NOTE]
> In a Euclidean ring, every number except 0 and the units is a product of primes, and in only one way, up to the order and up to units.

> **Why?** The key is this: if a prime $`p`$ divides $`ab`$, but not $`a`$, it divides $`b`$. $`p`$ and $`a`$ share only units, so Euclid gives $`1 = sp + ta`$. Times $`b`$: $`b = spb + tab`$. $`p`$ divides both parts, so it divides $`b`$. From here on, it goes as with whole numbers. ∎

You've used this for $`\mathbb{Z}`$ since [DM70](/tracks/discrete-math/dm70-one-way-only). The proof only needs a small rest, so it works for $`\mathbb{Z}[i]`$, and in a few lessons, for polynomials.

> [!PITFALL]
> The quotient isn't always unique. $`\frac{1 + i}{2}`$ is exactly in the middle of a square, and four quotients are equally good. Any of them works.

> [!TIP]
> `gaussdivide(5 + 2i, 2 + i)` ([try it](/math#gaussdivide%285%20%2B%202i%2C%202%20%2B%20i%29)) shows one step, and `gaussgcd(11 + 3i, 1 + 8i)` ([try it](/math#gaussgcd%2811%20%2B%203i%2C%201%20%2B%208i%29)) all of them.

## Practice

Round to the nearest whole parts. What are the quotient and the rest?

1. Quotient of $`7 + 5i`$ and $`3`$
2. Rest of $`7 + 5i`$ and $`3`$
3. Quotient of $`9 + 2i`$ and $`1 + 2i`$
4. Rest of $`9 + 2i`$ and $`1 + 2i`$

And now:

5. What's the norm of the greatest common divisor of $`5`$ and $`3 + i`$?
6. What's the norm of the greatest common divisor of $`4 + 2i`$ and $`6`$?
7. $`N(b) = 20`$. How large can the norm of the rest be at most, if you round to the nearest?
8. Do $`3`$ and $`2 + i`$ share a factor that isn't a unit?
9. $`a`$ and $`b`$ have the norms 9 and 25. What's the norm of their greatest common divisor?

:::solution Answers
1. $`2 + 2i`$. $`\frac{7}{3}`$ and $`\frac{5}{3}`$ are nearest to 2.
2. $`1 - i`$. $`7 + 5i - 6 - 6i = 1 - i`$.
3. $`3 - 3i`$. $`\frac{(9 + 2i)(1 - 2i)}{5} = \frac{13 - 16i}{5}`$, which is $`2.6 - 3.2i`$.
4. $`-i`$. $`(3 - 3i)(1 + 2i) = 9 + 3i`$, and $`9 + 2i - 9 - 3i = -i`$.
5. $`5`$. $`5 = (2 + i)(2 - i)`$, and $`3 + i = (1 + i)(2 - i)`$. They share $`2 - i`$.
6. $`4`$. $`4 + 2i = 2(2 + i)`$ and $`6 = 2 \cdot 3`$. They share 2, and $`N(2) = 4`$.
7. $`10`$. It's at most half of $`N(b)`$.
8. No. The norms 9 and 5 share no factor.
9. $`1`$. It has to divide 9 and 25.
:::

## Self-check

> [!CHECK]
> - How do you find the quotient of two Gaussian integers?
> - What makes a ring Euclidean?
> - Why does a small rest lead to unique prime factors?
