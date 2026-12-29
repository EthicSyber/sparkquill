---
title: "MV25: Inside the fence"
group: "Unit 2: Peaks and valleys"
summary: In a region with an edge, there's always a highest and a lowest place. Where to look.
---
## What you'll learn

- when a highest and a lowest place must exist
- the three kinds of places to check
- how to check the edges of a rectangle

## A garden with a fence

You own a garden on a slope. Where's its highest point? If there's a hill inside, maybe on top of the hill. But if the garden is just a tilted plane, there's no level place at all. Then the highest point is somewhere at the **fence**.

You know this from curves: on an interval, you check the level places and both ends ([CA19](/tracks/calculus/ca19-the-highest-of-all)). A region has more than two ends. It has a whole edge.

> **A continuous function on a region that's bounded and has its edge has a highest and a lowest value. They are at a level place inside, on the edge, or at a corner.**

*Bounded* means that it doesn't go on forever. *Has its edge* means that the fence belongs to the garden. Without one of the two, the highest place may be missing.

## One example, from start to finish

$`f = x^2 - 2xy + 2y`$ on the rectangle $`0 \le x \le 3`$, $`0 \le y \le 2`$.

**Inside.** $`f_x = 2x - 2y = 0`$ and $`f_y = -2x + 2 = 0`$. So $`x = 1`$ and $`y = 1`$. That's in the garden: $`f(1, 1) = 1`$.

**Edges.** On each edge, one letter is fixed. That leaves a function of one letter:

| Edge | $`f`$ there | level at |
|---|---|---|
| $`y = 0`$ | $`x^2`$ | $`x = 0`$, a corner |
| $`x = 3`$ | $`9 - 4y`$ | nowhere |
| $`y = 2`$ | $`x^2 - 4x + 4 = (x - 2)^2`$ | $`x = 2`$, so $`f = 0`$ |
| $`x = 0`$ | $`2y`$ | nowhere |

**Corners.** $`f(0, 0) = 0`$, $`f(3, 0) = 9`$, $`f(3, 2) = 1`$, $`f(0, 2) = 4`$.

**Compare.** The largest number on the list is **9**, at the corner $`(3, 0)`$. The smallest is **0**, at $`(0, 0)`$ and at $`(2, 2)`$.

```graph
alt: A map of x² - 2xy + 2y in the rectangle from (0, 0) to (3, 2). The candidates are marked: (1, 1) inside, (2, 2) on the upper edge, and the four corners.
x: -0.5..3.6
y: -0.4..2.5
size: equal
levels x^2 - 2x*y + 2y at 0.3, 1, 2, 3, 5, 7
segment (0, 0) (3, 0)
segment (3, 0) (3, 2)
segment (3, 2) (0, 2)
segment (0, 2) (0, 0)
point (1, 1) "1"
point (2, 2) "0"
point (0, 0) "0"
point (3, 0) "9"
point (3, 2) "1"
point (0, 2) "4"
```

You don't need the number $`D`$ here at all. **You only compare values.** The level place $`(1, 1)`$ is a pass, by the way, so it had no chance.

> [!PITFALL]
> Check that a level place is really **inside** the region. If it's outside, throw it away, however nice it looks. And don't forget the corners: no derivative ever finds them.

> [!TIP]
> `within(x^2 - 2x*y + 2y, (0, 0), (3, 2))` ([try it](/math#within%28x%5E2%20-%202x%2Ay%20%2B%202y%2C%20%280%2C%200%29%2C%20%283%2C%202%29%29)) makes the whole list. Two points are opposite corners of a rectangle. Three or more are the corners of any shape.

## Practice

$`f = xy - x - y`$ on the triangle with the corners $`(0, 0)`$, $`(4, 0)`$ and $`(0, 4)`$:

1. Where's the level place inside?
2. How large is $`f`$ there?
3. On the slanted edge, $`y = 4 - x`$. How large does $`f`$ get there at most?
4. What's the smallest value in the whole triangle?
5. What's the largest value in the whole triangle?

Other regions:

6. $`f = x + y`$ on the rectangle from $`(0, 0)`$ to $`(2, 3)`$. What's the largest value?
7. $`f = x^2 + y^2`$ on the rectangle from $`(-1, 0)`$ to $`(2, 1)`$. What's the largest value?
8. What's the smallest value there?
9. $`f = (x - 5)^2 + y^2`$ on the square from $`(0, 0)`$ to $`(3, 3)`$. What's the smallest value?

:::solution Answers
1. $`(1, 1)`$. $`f_x = y - 1`$ and $`f_y = x - 1`$
2. $`-1`$
3. $`0`$. $`f = 4x - x^2 - 4 = -(x - 2)^2`$, highest at $`(2, 2)`$
4. $`-4`$. At the corners $`(4, 0)`$ and $`(0, 4)`$
5. $`0`$. At $`(0, 0)`$ and at $`(2, 2)`$
6. $`5`$. At the corner $`(2, 3)`$. A plane always has its highest value at a corner.
7. $`5`$. At the corner $`(2, 1)`$
8. $`0`$. At the origin. It lies on the lower edge.
9. $`4`$. The level place $`(5, 0)`$ is outside. The closest point of the square is $`(3, 0)`$.
:::

## Self-check

> [!CHECK]
> - Which three kinds of places are on the list?
> - Why don't you need $`D`$ for this?
> - What do you do with a level place outside the region?

## Checkpoint

Straight fences are easy, because one letter is fixed on them. But what about a round pond? [MV26](/tracks/multivariable-calculus/mv26-walk-along-the-edge).
