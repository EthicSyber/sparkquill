---
title: "AB74: Ruler and compass"
group: "Unit 5: Fields and codes"
summary: For two thousand years, people tried to double a cube and to split an angle into three. One line about degrees ends it.
---
## What you'll learn

- which numbers ruler and compass can reach
- why three famous problems have no solution
- which regular polygons you can draw

## Drawing is calculating

You have two points, 0 and 1, a ruler without marks, and a compass. New points come from lines and circles that cross. What do their coordinates look like?

- Two lines cross: solve linear equations. Plus, minus, times and divided are enough.
- A line and a circle, or two circles: solve a quadratic equation. You need one square root.

> [!NOTE]
> If you can construct a number with ruler and compass, its degree over $`\mathbb{Q}`$ is a power of 2.

> **Why?** Each step makes a field that has the degree 1 or 2 over the one before. By the tower rule, the whole tower has a power of 2 as its degree. The degree of the number divides it. ∎

## Three old questions

**Double a cube.** A cube with the edge 1 should get twice the volume. Its edge would be $`\sqrt[3]{2}`$, and that has the degree 3. Impossible.

**Split an angle into three.** Take 60°, which is easy to draw. A third is 20°. With the formula for $`\cos 3t`$, $`c = \cos 20^\circ`$ is a zero of

```math
8x^3 - 6x - 1
```

Only $`1, \frac{1}{2}, \frac{1}{4}, \frac{1}{8}`$ and their opposites could be fractions that are zeros, and none of them works. So it's irreducible, and $`c`$ has the degree 3. Impossible.

**Square a circle.** A square with the area of a circle of radius 1 has the side $`\sqrt{\pi}`$. But $`\pi`$ isn't algebraic at all, as Ferdinand von Lindemann proved in 1882. Impossible.

"Impossible" doesn't mean that nobody was clever enough. It means there's a proof, like for the puzzle in [AB08](/tracks/abstract-algebra/ab08-the-puzzle-that-cant-be-solved).

## Polygons

For a regular polygon with $`n`$ corners, you need the point $`w`$ on the unit circle that's one $`n`$-th of the way around. It's a zero of $`x^n - 1`$, and its minimal polynomial has the degree $`\varphi(n)`$.

> [!NOTE]
> You can construct a regular polygon with $`n`$ corners exactly if $`\varphi(n)`$ is a power of 2.

For a prime number $`p`$, $`\varphi(p) = p - 1`$. So $`p`$ has to be a power of 2 plus 1: 3, 5, 17, 257 and 65537. Nobody knows another one. They're called **Fermat primes**. In general, $`n`$ is a power of 2 times different Fermat primes.

Carl Friedrich Gauss found the 17 corners in 1796, when he was 18. After that, he decided to become a mathematician.

> [!PITFALL]
> The rule is about exact drawings with these two tools. With a marked ruler or by folding paper, you can split an angle into three. And of course, a drawing can come as close as you like.

> [!TIP]
> `rulerandcompass(17)` ([try it](/math#rulerandcompass%2817%29)) and `rulerandcompass(9)` ([try it](/math#rulerandcompass%289%29)) say whether a polygon is possible, and why.

## Practice

Can you construct a regular polygon with so many corners?

1. $`15`$
2. $`14`$
3. $`18`$
4. $`34`$

And now:

5. Can you construct an angle of 3°?
6. Can you construct an angle of 1°?
7. What's $`\varphi(51)`$?
8. How many of the numbers from 3 to 20 are possible as corners?
9. A cube should get 8 times the volume. Can you construct its edge?

:::solution Answers
1. Yes. $`15 = 3 \cdot 5`$, and $`\varphi(15) = 8`$.
2. No. $`\varphi(14) = 6`$.
3. No. 9 divides 18, and $`\varphi(18) = 6`$.
4. Yes. $`34 = 2 \cdot 17`$, and $`\varphi(34) = 16`$.
5. Yes. It belongs to 120 corners, and $`120 = 8 \cdot 3 \cdot 5`$.
6. No. It belongs to 360 corners, and 9 divides 360.
7. $`32`$. $`2 \cdot 16 = 32`$.
8. $`11`$. 3, 4, 5, 6, 8, 10, 12, 15, 16, 17 and 20.
9. Yes. It's $`\sqrt[3]{8} = 2`$.
:::

## Self-check

> [!CHECK]
> - Why does each step at most double the degree?
> - Why can't you split 60° into three equal parts?
> - What's special about 3, 5 and 17?
