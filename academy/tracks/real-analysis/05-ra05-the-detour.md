---
title: "RA5: The detour"
group: "Unit 1: Numbers and limits"
summary: A detour is never shorter than the straight way. This one line is behind almost every proof in analysis.
---
## What you'll learn

- how to read absolute values as distances
- the triangle inequality, and how to use it
- what a neighborhood is

## Distances

$`|x|`$ is the distance of $`x`$ to 0. And $`|x - a|`$ is the distance between $`x`$ and $`a`$, as in [AL26](/tracks/algebra/al26-absolute-value-inequalities). Read it that way every time:

> [!NOTE]
> $`|x - a| < \varepsilon`$ means that $`x`$ is closer to $`a`$ than $`\varepsilon`$. So $`a - \varepsilon < x < a + \varepsilon`$.

All these $`x`$ together are called the **$`\varepsilon`$-neighborhood** of $`a`$. For $`a = 5`$ and $`\varepsilon = 0.1`$, it's everything from 4.9 to 5.1, without the ends.

## The triangle inequality

> [!NOTE]
> For all real numbers, $`|a + b| \le |a| + |b|`$.

> **Why?** $`a \le |a|`$ and $`b \le |b|`$, so $`a + b \le |a| + |b|`$. In the same way, $`-a - b \le |a| + |b|`$. The number $`|a + b|`$ is one of these two, so it isn't above $`|a| + |b|`$ either way. ∎

If both have the same sign, the two sides are equal. If not, something cancels on the left.

It looks harmless. Its real power is in a detour. Put a third number $`z`$ in between: $`x - y = (x - z) + (z - y)`$. So:

```math
|x - y| \le |x - z| + |z - y|
```

The way from $`x`$ to $`y`$ is never longer than the detour through $`z`$. If $`x`$ and $`y`$ are both close to $`z`$, they're close to each other.

**An example.** You know that $`|x - 4| < 0.1`$ and $`|y - 4| < 0.2`$. Then $`|x - y| < 0.3`$.

## Errors add up

Say you measure $`a`$ and $`b`$, each with a small error. How wrong is the sum? Let $`a'`$ and $`b'`$ be the true values:

```math
|(a + b) - (a' + b')| \le |a - a'| + |b - b'|
```

So the errors add up, at worst. For a product, add and take away the same thing, a trick you'll need again and again:

```math
ab - a'b' = a(b - b') + b'(a - a')
```

So $`|ab - a'b'| \le |a| \cdot |b - b'| + |b'| \cdot |a - a'|`$.

## The other way round

Sometimes you need to know that something is **not** small:

> [!NOTE]
> $`|a - b| \ge |a| - |b|`$

> **Why?** $`|a| = |(a - b) + b| \le |a - b| + |b|`$. Now take away $`|b|`$. ∎

If $`a`$ is at the distance 10 from 0, and $`b`$ is at the distance 3, then they're at least 7 apart.

> [!PITFALL]
> $`|a - b| \le |a| - |b|`$ is wrong. For $`a = 1`$ and $`b = -1`$, the left side is 2, and the right side is 0. The correct one is $`|a - b| \le |a| + |b|`$.

> [!TIP]
> `solve(abs(x - 5) < 1/10)` ([try it](/math#solve%28abs%28x%20-%205%29%20%3C%201%2F10%29)) writes a neighborhood as a range.

## Practice

1. What's $`|3 + (-7)|`$?
2. What's $`|3| + |-7|`$?
3. What's the length of the $`0.25`$-neighborhood of 2?
4. What's the largest whole number in the 3-neighborhood of 10?

And now:

5. $`|x - 7| < 0.02`$ and $`|y - 7| < 0.03`$. Below which number is $`|x - y|`$ for sure? Give the smallest one.
6. $`|a| = 12`$ and $`|b| = 5`$. What's the smallest value that $`|a - b|`$ can have?
7. $`|a| = 12`$ and $`|b| = 5`$. What's the largest value that $`|a - b|`$ can have?
8. $`|x| \le 3`$. What's the largest value that $`|x^2 - 4x|`$ can have? First, compare with $`|x|^2 + 4|x|`$.
9. $`|a + b| = |a| + |b|`$. Can $`a`$ be 3 and $`b`$ be $`-1`$?

:::solution Answers
1. $`4`$. $`-4`$ without its sign.
2. $`10`$. More than in problem 1, because the signs differ.
3. $`0.5`$. From 1.75 to 2.25.
4. $`12`$. 13 is exactly 3 away, so it doesn't count.
5. $`0.05`$. The detour through 7: $`0.02 + 0.03`$.
6. $`7`$. If both have the same sign.
7. $`17`$. If the signs differ.
8. $`21`$. $`9 + 12`$, and $`x = -3`$ reaches it.
9. No. $`|3 - 1| = 2`$, but $`3 + 1 = 4`$.
:::

## Self-check

> [!CHECK]
> - What does $`|x - a| < \varepsilon`$ say in words?
> - How do you use the triangle inequality with a third number?
> - When are $`|a + b|`$ and $`|a| + |b|`$ equal?
