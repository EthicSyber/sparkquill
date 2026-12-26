---
title: "AL47: Graphs and zeros"
group: "Unit 5: Polynomials"
summary: A polynomial written as a product shows where its graph meets the x-axis. And its first term shows where it goes in the end.
---
## What you'll learn

- how to read the zeros off a product
- what happens at the ends of the graph
- how many zeros there can be

## Where the graph meets the axis

A **zero** of a polynomial is a number that makes it 0. In the graph it's a place where the curve meets the x-axis, because there the height is 0.

As a product, a polynomial shows its zeros openly. A product is 0 exactly when **one of its factors is 0**:

```math
\begin{aligned}
(x + 2)(x - 1)(x - 3) &= 0 \\
x &= -2 \text{ or } x = 1 \text{ or } x = 3
\end{aligned}
```

```graph
alt: A wavy curve that comes from below on the left, crosses the x-axis at -2, rises to a hill, crosses at 1, falls to a valley, crosses at 3 and leaves at the top right.
title: y = (x + 2)(x - 1)(x - 3)
x: -4..5
y: -10..12
xstep: 1
ystep: 4
y = (x + 2)(x - 1)(x - 3)
point (-2, 0)
point (1, 0)
point (3, 0)
```

Multiplied out it's $`x^3 - 2x^2 - 5x + 6`$. The same curve, but you can't see the zeros any more. What you do see is the height at $`x = 0`$: the constant, 6.

> [!PITFALL]
> The zero of $`x + 2`$ is **-2**. Ask which number makes the factor 0, and don't copy the sign.

> [!NOTE]
> This works for 0 and for no other number. From $`(x - 1)(x - 3) = 8`$ you can't conclude that one factor is 8. There are too many ways to make 8.

## From zeros to a polynomial

It works backward too. You want zeros at 4 and -1? Then take the factors $`x - 4`$ and $`x + 1`$:

```math
(x - 4)(x + 1) = x^2 - 3x - 4
```

And a number in front, such as $`5 (x - 4)(x + 1)`$, changes the height but not the zeros.

## Zeros that count twice

What happens when two zeros move together? Try it: move $`b`$ onto $`a`$.

```graph
alt: A curve with three places where it meets the x-axis: at -3, at a and at b. You can move a and b. When they are at the same place, the curve only touches the axis there and turns back.
title: y = (x + 3)(x - a)(x - b) / 4
x: -5..5
y: -10..10
xstep: 1
ystep: 5
slider a = 1 (-2..4 step 0.5)
slider b = 3 (-2..4 step 0.5)
y = (x + 3)(x - a)(x - b)/4
point (a, 0) "a"
point (b, 0) "b"
show "a" = a
show "b" = b
```

At a double zero, such as in $`(x - 1)^2`$, the curve **touches** the axis and turns back. The square is never negative, so the sign doesn't change there. At a single zero, the curve crosses to the other side.

## Far out, the first term decides

Take $`x^3 - 2x^2 - 5x + 6`$ at $`x = 100`$. The first term is 1,000,000, and all the others together are only about -20,000. The further out you go, the less they matter. So the ends of the graph depend on the leading term alone:

| Leading term | Left end | Right end |
|---|---|---|
| $`x^2`$, $`x^4`$, ... | up | up |
| $`x^3`$, $`x^5`$, ... | down | up |
| the same with a minus sign | turned over | turned over |

An even power makes negative numbers positive, so both ends point the same way. An odd power keeps the sign, so they point in opposite ways.

That has a consequence. A polynomial of **odd** degree comes from below and leaves at the top, or the other way round. On the way it has to cross the axis. So it has **at least one zero**. One of even degree may have none, such as $`x^2 + 1`$.

## How many zeros at most

Each zero $`a`$ gives a factor $`x - a`$, as you saw in [AL46](/tracks/algebra/al46-long-division). Every factor adds 1 to the degree. So a polynomial of degree 3 has **at most three** zeros, and one of degree $`n`$ at most $`n`$.

## Practice

1. What are the zeros of $`(x - 5)(x + 4)`$?
2. What are the zeros of $`x (x - 2)(x + 6)`$?
3. What are the zeros of $`(2x - 1)(x + 3)`$?
4. What are the zeros of $`(x - 7)^2`$?
5. What are the zeros of $`3 (x + 1)(x^2 + 4)`$?
6. Which polynomial starts with $`x^2`$ and has the zeros 2 and 5?
7. Which polynomial starts with $`x^3`$ and has the zeros 0, 1 and -1?
8. At which height does the graph of $`(x + 2)(x - 3)`$ cross the y-axis?
9. Where do the ends of the graph point for a polynomial that starts with $`-2x^4`$?
10. Can a polynomial of degree 5 have no zeros at all?

:::solution Answers
1. $`x = 5 \text{ or } x = -4`$
2. $`x = 0 \text{ or } x = 2 \text{ or } x = -6`$. The factor $`x`$ counts too.
3. $`x = \frac{1}{2} \text{ or } x = -3`$
4. $`x = 7`$. It counts twice, so the curve only touches the axis.
5. $`x = -1`$. The square plus 4 is never 0.
6. $`x^2 - 7x + 10`$, from $`(x - 2)(x - 5)`$.
7. $`x^3 - x`$, from $`x (x - 1)(x + 1)`$.
8. $`-6`$, from $`2 \cdot (-3)`$.
9. Both down. The power is even, and the minus sign turns it over.
10. No. An odd degree has one end above and one below, so the curve crosses the axis.
:::

## The whole unit on one page

| You have | Do this | Lesson |
|---|---|---|
| a sum in any order | collect like terms, highest power first | AL38 |
| a minus sign in front of parentheses | change every sign | AL39 |
| one term times a sum | multiply every term | AL40 |
| a sum times a sum | every term with every term | AL41 |
| $`(a + b)^2`$ | $`a^2 + 2ab + b^2`$ | AL42 |
| $`(a + b)(a - b)`$ | $`a^2 - b^2`$ | AL43 |
| three factors | two first, then the third | AL44 |
| a sum over one term | divide every term | AL45 |
| a sum over a sum | divide, multiply back, subtract | AL46 |
| a product that is 0 | one of the factors is 0 | AL47 |

## Self-check

> [!CHECK]
> - What does the graph do at a double zero?
> - Which part of a polynomial decides where its ends point?
> - Why does it matter that the product is 0, and not 8?

## Checkpoint

That's unit 5. Play the [Polynomials](/decks/polynomials) deck, where you type the answers. You've seen how much a product tells you, and that multiplying out hides it. Next: [AL48](/tracks/algebra/al48-what-factoring-is-for), which starts the way back: **factoring**, from $`x^2 - 7x + 10`$ to $`(x - 2)(x - 5)`$.
