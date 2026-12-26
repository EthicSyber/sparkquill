---
title: "GE1: Lengths and midpoints"
group: "Unit 1: Points, lines and angles"
summary: Parts of a segment add up to the whole, and that turns a drawing into an equation.
---
## What you'll learn

- why the parts of a segment add up
- what a midpoint is
- how to find a length with an equation

## A segment and its length

The segment $`AB`$ is a thing you can draw. Its **length** is a number, and it's written $`AB`$ too, without any sign on top. So $`AB = 7`$ means that $`A`$ and $`B`$ are 7 apart.

Two segments with the same length are called **congruent**. If you cut one out, you could lay it exactly on the other. In drawings, congruent segments get the same small stroke across them.

## Parts add up

If $`B`$ lies on the segment $`AC`$, then the two parts together make the whole:

```math
AB + BC = AC
```

```graph
alt: A segment from A to C with the point B on it. The part from A to B is 5 long, and the part from B to C is 3 long.
title: The parts make the whole
grid: none
x: -1..9
y: -1.5..1.5
point A = (0, 0)
point B = (5, 0)
point C = (8, 0)
segment A B "5"
segment B C "3"
```

Here that's $`5 + 3 = 8`$. It looks too simple to be worth a rule, but nearly every length in geometry is found this way: from two of the three numbers, you get the third.

*$`AC`$ is 20 long, and $`AB`$ is 13 long. How long is $`BC`$?*

```math
20 - 13 = 7
```

> [!PITFALL]
> The parts only add up when $`B`$ lies **between** the other two, on the segment. If $`B`$ is off to the side, the way over $`B`$ is a detour, and longer than $`AC`$.

You can see it here. Drag $`B`$ up and down, then put it on the segment:

```graph
alt: A segment from A to C, 8 long, and a point B that you can drag. The way from A over B to C is 8 long only when B lies on the segment.
grid: none
x: -1..9
y: -3..3
point A = (0, 0)
point C = (8, 0)
drag B = (5, 2) step 1
segment A C
segment A B
segment B C
show "AB + BC" = dist(A, B) + dist(B, C)
show "AC" = dist(A, C)
```

## The midpoint

The **midpoint** of a segment is the point on it that's equally far from both ends. It cuts the segment into two congruent halves.

```graph
alt: A segment from A to B with its midpoint M. Both halves have one stroke across them, because they are equally long.
title: The same stroke means the same length
grid: none
x: -1..9
y: -1.5..1.5
point A = (0, 0)
point M = (4, 0)
point B = (8, 0)
segment A B
equal A M
equal M B
```

If $`AB = 8`$, each half is 4 long. If you know that $`AM = 4`$, then the whole is $`2 \cdot 4 = 8`$.

## When a length has a letter in it

This is where your algebra comes in. *$`B`$ lies on the segment $`AC`$. $`AB`$ is $`x`$ long, $`BC`$ is $`2x + 3`$ long, and the whole is 24 long. How long are the parts?*

The parts add up to the whole, and that's an equation:

```math
\begin{aligned}
x + (2x + 3) &= 24 && \text{add like terms} \\
3x + 3 &= 24 && \text{subtract 3} \\
3x &= 21 && \text{divide by 3} \\
x &= 7
\end{aligned}
```

So $`AB`$ is 7 long, and $`BC`$ is $`2 \cdot 7 + 3 = 17`$ long. Check: $`7 + 17 = 24`$.

*$`M`$ is the midpoint of $`AB`$. One half is $`5x - 4`$ long, the other $`3x + 6`$. How long is $`AB`$?*

This time the two parts are equal, so that is your equation:

```math
\begin{aligned}
5x - 4 &= 3x + 6 && \text{subtract } 3x \\
2x - 4 &= 6 && \text{add 4} \\
2x &= 10 && \text{divide by 2} \\
x &= 5
\end{aligned}
```

One half is $`5 \cdot 5 - 4 = 21`$ long, and the other one is $`3 \cdot 5 + 6 = 21`$ long, as it must be. The whole is 42 long.

> [!TIP]
> Before you calculate, ask what the drawing tells you: do the parts **add up** to something you know, or are they **equal**? Those are two different equations. And when you have $`x`$, read the question again. It hardly ever asks for $`x`$ itself.

## Practice

$`B`$ lies on the segment $`AC`$.

1. $`AB`$ is 6 long, and $`BC`$ is 9 long. How long is $`AC`$?
2. $`AC`$ is 31 long, and $`BC`$ is 12 long. How long is $`AB`$?
3. $`AC`$ is 18 long, and $`B`$ is its midpoint. How long is $`AB`$?
4. $`AB`$ is 7.5 long, and $`B`$ is the midpoint. How long is $`AC`$?
5. $`AB`$ is $`x`$ long, $`BC`$ is $`x + 8`$ long, and $`AC`$ is 30 long. How long is $`AB`$?
6. $`AB`$ is $`3x`$ long, $`BC`$ is $`2x - 1`$ long, and $`AC`$ is 34 long. How long is $`BC`$?
7. $`B`$ is the midpoint. $`AB`$ is $`4x - 3`$ long, and $`BC`$ is $`2x + 7`$ long. How long is $`AC`$?
8. $`BC`$ is twice as long as $`AB`$, and $`AC`$ is 27 long. How long is $`BC`$?
9. $`A`$, $`B`$ and $`D`$ are three points. $`AB = 5`$, $`BD = 4`$ and $`AD = 8`$. Does $`B`$ lie on the segment $`AD`$?

:::solution Answers
1. 15, because $`6 + 9 = 15`$.
2. 19, because $`31 - 12 = 19`$.
3. 9, because $`18 \div 2 = 9`$.
4. 15, because $`2 \cdot 7.5 = 15`$.
5. 11. From $`x + (x + 8) = 30`$ comes $`x = 11`$.
6. 13. From $`3x + (2x - 1) = 34`$ comes $`x = 7`$, and $`2 \cdot 7 - 1 = 13`$.
7. 34. From $`4x - 3 = 2x + 7`$ comes $`x = 5`$. Each half is $`4 \cdot 5 - 3 = 17`$ long, and $`2 \cdot 17 = 34`$.
8. 18. From $`x + 2x = 27`$ comes $`x = 9`$, and $`2 \cdot 9 = 18`$.
9. No. The way over $`B`$ is $`5 + 4 = 9`$ long, and that's more than 8. So $`B`$ is off to the side.
:::

## Self-check

> [!CHECK]
> - When is $`AB + BC = AC`$ true, and when isn't it?
> - What do two segments with the same stroke have in common?
> - Which equation belongs to a midpoint?

## Checkpoint

You can say how far apart two points are. The other thing you can measure in a drawing is a turn: [GE2](/tracks/geometry/ge02-angles-and-degrees).
