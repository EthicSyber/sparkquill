---
title: "AT9: One after another"
group: "Unit 1: Functions"
summary: The result of one function goes into the next. Read it from the inside to the outside.
---
## What you'll learn

- how to put one function into another
- why the order matters
- how to take a complicated function apart

## Two machines in a row

A shop takes 20 dollars off, and then you pay 10% tax. One function is the discount, and the other one is the tax:

```math
g(x) = x - 20
```

```math
f(x) = 1.1x
```

A jacket costs 120 dollars. After the discount, it's $`g(120) = 100`$. That goes into the tax, and you pay $`f(100) = 110`$. Written in one go:

```math
f(g(120)) = f(100) = 110
```

> **$`f(g(x))`$ is called the composition of $`f`$ and $`g`$. First $`g`$ works, then $`f`$.** People also write $`(f \circ g)(x)`$, and say "f after g".

> [!PITFALL]
> You read from left to right, but you calculate **from the inside to the outside**. The function next to $`x`$ goes first.

## Find the rule

What comes out of $`g`$ goes into $`f`$, as a whole. *Let $`f(x) = x^2 + 1`$ and $`g(x) = 2x - 3`$.*

```math
f(g(x)) = (2x - 3)^2 + 1 = 4x^2 - 12x + 10
```

And the other way around, $`g`$ gets the whole of $`f(x)`$:

```math
g(f(x)) = 2(x^2 + 1) - 3 = 2x^2 - 1
```

Those are different functions. **The order matters**, just as with socks and shoes. In the shop, it's the same: with the tax first and the discount after it, you'd pay $`1.1 \cdot 120 - 20 = 112`$ dollars.

> [!PITFALL]
> $`f(g(x))`$ isn't $`f(x) \cdot g(x)`$. One machine works on the result of the other one. Nothing is multiplied.

## From tables

You don't need a formula. Take these two tables:

| $`x`$ | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| f | 3 | 1 | 4 | 2 |
| g | 2 | 4 | 1 | 3 |

*What does f after g give for 2?* $`g`$ turns 2 into 4. Then $`f`$ turns 4 into 2. So the answer is 2.

## What may go in now?

Both machines have to agree. *What's the domain of $`f(g(x))`$, with $`f(x) = \sqrt{x}`$ and $`g(x) = x - 7`$?* Everything may go into $`g`$. But $`f`$ takes only what's 0 or more, so $`x - 7 \ge 0`$, and the domain is $`x \ge 7`$.

## Take it apart

It also works backward, and that's worth practicing, because calculus needs it all the time. *Take $`h(x) = (5x + 2)^3`$ apart.* What would you do last on a calculator? The third power. That's the outer function. What's inside is the inner one:

```math
h(x) = f(g(x)) \text{ with } f(x) = x^3 \text{ and } g(x) = 5x + 2
```

> [!TIP]
> Test it by putting them together again. If you get what you started with, you've done it right. There's often more than one way.

## Practice

In 1 to 6, $`f(x) = 3x - 1`$ and $`g(x) = x^2`$.

1. What is $`f(g(2))`$?
2. What is $`g(f(2))`$?
3. What is $`f(f(2))`$?
4. What is $`f(g(x))`$?
5. What is $`g(f(x))`$, multiplied out?
6. For which $`x`$ is $`f(g(x)) = 26`$?
7. Let $`f(x) = \frac{1}{x}`$ and $`g(x) = x - 4`$. What's the domain of $`f(g(x))`$?
8. Let $`f(x) = \sqrt{x}`$ and $`g(x) = 10 - 2x`$. What's the domain of $`f(g(x))`$?
9. $`h(x) = \sqrt{x^2 + 9}`$ is $`f(g(x))`$ with $`f(x) = \sqrt{x}`$. What is $`g(x)`$?
10. $`h(x) = |x - 4| + 3`$ is $`f(g(x))`$ with $`g(x) = x - 4`$. What is $`f(x)`$?

:::solution Answers
1. $`11`$, from $`g(2) = 4`$ and $`f(4) = 11`$.
2. $`25`$, from $`f(2) = 5`$ and $`g(5) = 25`$.
3. $`14`$, from $`f(2) = 5`$ and $`f(5) = 14`$.
4. $`3x^2 - 1`$
5. $`9x^2 - 6x + 1`$, from $`(3x - 1)^2`$.
6. $`x = 3 \text{ or } x = -3`$, from $`3x^2 = 27`$.
7. $`x \ne 4`$
8. $`x \le 5`$, from $`10 - 2x \ge 0`$.
9. $`x^2 + 9`$, the part under the root.
10. $`|x| + 3`$. After the inner part, take the absolute value and add 3.
:::

## Self-check

> [!CHECK]
> - Which function works first in $`f(g(x))`$?
> - How is $`f(g(x))`$ different from $`f(x) \cdot g(x)`$?
> - How do you find the outer function?

## Checkpoint

Sometimes the second machine undoes exactly what the first one did: [AT10](/tracks/algebra-2/at10-the-way-back).
