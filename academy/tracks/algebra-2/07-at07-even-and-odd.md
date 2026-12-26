---
title: "AT7: Even and odd"
group: "Unit 1: Functions"
summary: Put in the opposite number. If the result stays the same, or only changes its sign, you know half the graph for free.
---
## What you'll learn

- what even and odd functions are
- how to test for them
- what you can see on the graph

## What does the opposite number do?

Put 3 and -3 into $`x^2`$: both give 9. Put them into $`x^3`$: you get 27 and -27. Many functions do one or the other for **every** number.

> **A function is even if $`f(-x) = f(x)`$ for every $`x`$ in its domain.**
>
> **A function is odd if $`f(-x) = -f(x)`$ for every $`x`$ in its domain.**

The names come from the exponents. $`x^2`$, $`x^4`$ and $`x^6`$ are even, and $`x`$, $`x^3`$ and $`x^5`$ are odd.

## What it looks like


```graph
alt: On the left side and the right side, the curve y = x⁴/4 - 2x² has the same shape. A slider moves two points at a and -a that always have the same height.
title: Even: the y-axis is a mirror
x: -4..4
y: -5..5
xstep: 1
ystep: 1
slider a = 2 (0..3 step 0.5)
y = x^4/4 - 2x^2
point (a, a^4/4 - 2a^2)
point (-a, a^4/4 - 2a^2)
dashed segment (-a, a^4/4 - 2a^2) (a, a^4/4 - 2a^2)
```

In an **even** function, $`f(-x)`$ and $`f(x)`$ are the same height. So flipping over the y-axis changes nothing.

```graph
alt: The curve y = x³/4 - 2x. A slider moves two points at a and -a with opposite heights. The line between them always goes through the origin.
title: Odd: half a turn around the origin
x: -4..4
y: -5..5
xstep: 1
ystep: 1
slider a = 2.5 (0..3 step 0.5)
y = x^3/4 - 2x
point (a, a^3/4 - 2a)
point (-a, 2a - a^3/4)
dashed segment (-a, 2a - a^3/4) (a, a^3/4 - 2a)
```

In an **odd** function, the two heights are opposite. So the graph looks the same after half a turn around the origin.

## The test

Put $`-x`$ in place of every $`x`$, simplify, and compare. *Is $`f(x) = x^4 - 3x^2 + 5`$ even or odd?*

```math
f(-x) = (-x)^4 - 3(-x)^2 + 5 = x^4 - 3x^2 + 5
```

That's $`f(x)`$ again, so it's even. *And $`g(x) = x^3 - 7x`$?*

```math
g(-x) = (-x)^3 - 7(-x) = -x^3 + 7x
```

Every sign has changed. That's $`-g(x)`$, so it's odd. *And $`h(x) = x^2 + x`$?*

```math
h(-x) = (-x)^2 + (-x) = x^2 - x
```

One sign changed, and the other one didn't. So it's **neither**. Most functions are neither.

> [!PITFALL]
> Unlike whole numbers, a function doesn't have to be one of the two. And one pair of numbers isn't a proof: $`h(0) = h(-0)`$ says nothing. But one pair can **disprove** it: $`h(1) = 2`$ and $`h(-1) = 0`$, so $`h`$ is neither.

## A shortcut for polynomials

If all exponents are even, the function is even. If all are odd, it's odd. If they're mixed, it's neither. A constant counts as even, because 5 is $`5x^0`$.

> [!TIP]
> An odd function that has a value at 0 always goes through the origin. For $`x = 0`$, the rule says $`f(0) = -f(0)`$, and only 0 is its own opposite.

It saves work. If you know an even function for $`x \ge 0`$, you can draw the other half by looking in the mirror. And if 4 is a zero of an even or an odd function, so is -4.

## Practice

1. Is $`f(x) = x^4 + 2x^2`$ even, odd or neither?
2. Is $`f(x) = x^5 - x`$ even, odd or neither?
3. Is $`f(x) = x^3 + 1`$ even, odd or neither?
4. Is $`f(x) = |x| - 6`$ even, odd or neither?
5. Is $`f(x) = \frac{1}{x}`$ even, odd or neither?
6. Is $`f(x) = (x - 2)^2`$ even, odd or neither?
7. Is $`f(x) = \frac{x}{x^2 + 1}`$ even, odd or neither?
8. $`f`$ is even, and $`f(6) = 11`$. What is $`f(-6)`$?
9. $`f`$ is odd, and $`f(6) = 11`$. What is $`f(-6)`$?
10. $`f`$ is odd, and $`(-3, 8)`$ lies on its graph. Which other point has to lie on it?

:::solution Answers
1. Even. All exponents are even.
2. Odd. All exponents are odd.
3. Neither. The constant 1 counts as an even exponent.
4. Even, because $`|-x| = |x|`$.
5. Odd. The minus sign moves to the front.
6. Neither. It's the parabola moved to the side, and the y-axis isn't its mirror any more.
7. Odd. The sign changes above the line, and stays below it.
8. $`11`$, the same height.
9. $`-11`$, the opposite one.
10. $`(3, -8)`$. Both signs change.
:::

## Self-check

> [!CHECK]
> - What do you put in to test a function?
> - What does the graph of an odd function look like?
> - How can you show quickly that a function is neither?

## Checkpoint

So far, you've asked how high a graph is. Now ask how steep it is: [AT8](/tracks/algebra-2/at08-how-fast-it-changes).
