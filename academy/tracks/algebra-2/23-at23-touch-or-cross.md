---
title: "AT23: Touch, cross or flatten"
group: "Unit 3: Polynomials, fractions and roots"
summary: How often a zero counts decides what the graph does there. With that and the two ends, you can sketch any product.
---
## What you'll learn

- how a graph behaves at a zero that counts more than once
- how to sketch a polynomial that's written as a product

## Close to a zero

Take $`(x - 1)^k (x + 2)`$, and look at it very close to 1. The factor $`x + 2`$ is almost 3 there, and hardly changes. So everything depends on $`(x - 1)^k`$. Move $`k`$:

```graph
alt: The curve y = (x - 1)^k times (x + 2), divided by 2. For k = 1 it cuts straight through the x-axis at 1. For k = 2 it only touches the axis at 1 and turns back up. For k = 3 it crosses at 1, but lies flat for a moment.
title: y = (x - 1)^k (x + 2) / 2
x: -4..4
y: -6..8
xstep: 1
ystep: 2
slider k = 2 (1..5 step 1)
y = (x - 1)^k*(x + 2)/2
point (1, 0)
```

- $`k = 1`$: the curve **crosses** the axis.
- $`k = 2`$: it **touches** the axis and turns back.
- $`k = 3`$: it crosses, but it's **flat** for a moment.
- $`k = 4`$ is like 2, and $`k = 5`$ like 3, only flatter.

**Why?** A number to an even power is never negative, so the sign can't change. With an odd power, a negative number stays negative. And close to 1, $`x - 1`$ is tiny, so every further factor makes the result a lot smaller. That's what makes it flat.

> **At a zero that counts an odd number of times, the graph crosses the axis. With an even number, it touches it and turns back.**

## Sketch a product

*Sketch $`y = -(x + 1)^2 (x - 2)`$.* Four questions are enough:

1. **Where are the zeros?** At -1 and 2.
2. **What happens there?** -1 counts twice, so the curve touches. 2 counts once, so it crosses.
3. **Where are the ends?** The leading term is $`-x^3`$. So it comes from the top left, and leaves at the bottom right ([AL47](/tracks/algebra/al47-graphs-and-zeros)).
4. **Where does it cut the y-axis?** Put in 0: $`-(0 + 1)^2 (0 - 2) = 2`$.

Now there's only one way to connect everything:

```graph
alt: The curve y = -(x + 1)^2 (x - 2). It comes from the top left, touches the x-axis at -1, rises through (0, 2) to a hill, crosses the x-axis at 2 and falls to the bottom right.
title: y = -(x + 1)^2 (x - 2)
x: -4..4
y: -6..8
xstep: 1
ystep: 2
y = -(x + 1)^2*(x - 2)
point (-1, 0) "touches"
point (2, 0) "crosses"
point (0, 2)
```

> [!PITFALL]
> For the leading term, multiply only the leading terms of the factors: $`-(x)^2 \cdot x = -x^3`$. You don't have to multiply out the rest.

## How many hills and valleys?

Between two neighboring zeros, the curve has to turn around. A line never turns, and a parabola turns once. In general, a polynomial of degree $`n`$ turns **at most $`n - 1`$ times**. Calculus shows you why, and where exactly.

> [!TIP]
> Read it backward, too. If a curve turns three times, its degree is at least 4.

## Practice

1. Does $`y = (x - 5)^4`$ cross the x-axis at 5, or touch it?
2. Does $`y = x^3 (x - 2)`$ cross the x-axis at 0, or touch it?
3. Where does $`y = (x + 1)^2 (x - 3)`$ cross the x-axis?
4. Where does $`y = (x + 1)^2 (x - 3)`$ cut the y-axis?
5. Where do the two ends of $`y = -2(x - 1)(x + 4)^2`$ go?
6. Where do the two ends of $`y = 3x^4 - x + 1`$ go?
7. A curve of degree 3 touches the x-axis at -2 and crosses it at 3. The leading coefficient is 1. Which polynomial is it, as a product?
8. Is $`x^2 (x - 1)^3`$ positive or negative between 0 and 1?
9. How often can a polynomial of degree 5 turn, at most?
10. A curve turns four times. Which degree does it have at least?

:::solution Answers
1. It touches. 4 is even.
2. It crosses, and it's flat there. 3 is odd.
3. Only at 3. At -1 it touches.
4. At $`-3`$, from $`1^2 \cdot (-3)`$.
5. The left one goes up and the right one down. The leading term is $`-2x^3`$.
6. Both go up.
7. $`(x + 2)^2 (x - 3)`$
8. Negative. $`x^2`$ is positive there, and $`(x - 1)^3`$ is negative.
9. 4 times.
10. 5
:::

## Self-check

> [!CHECK]
> - What does the graph do at a triple zero?
> - Why can't the sign change at a double zero?
> - Which four questions do you ask for a sketch?

## Checkpoint

From a product, you can sketch the graph. But what if you only have the long form? Then you have to find the zeros first, and that takes many divisions. There's a much faster way to do those: [AT24](/tracks/algebra-2/at24-a-faster-division).
