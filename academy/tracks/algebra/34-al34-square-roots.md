---
title: "AL34: Square roots"
group: "Unit 4: Powers and roots"
summary: A square root undoes a square. That gives equations with two answers, and numbers that no fraction can hit.
---
## What you'll learn

- what $`\sqrt{x}`$ asks
- how to solve $`x^2 = 49`$, and why it has two solutions
- how to estimate a root in your head

## Which number was squared?

A square has an area of 49. How long is its side? 7, because $`7^2 = 49`$. That question has a sign:

```math
\sqrt{49} = 7
```

$`\sqrt{a}`$, the **square root** of $`a`$, is the number that's **not negative** and gives $`a`$ when you square it. A side of a square can't be $`-7`$ long, so by agreement the root means only the 7.

Learn the squares up to 15 by heart. They turn up everywhere:

| Number | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Square | 1 | 4 | 9 | 16 | 25 | 36 | 49 | 64 | 81 | 100 | 121 | 144 | 169 | 196 | 225 |

## Two answers

$`x^2 = 49`$ asks something else: **which numbers** have the square 49? Two of them do, because $`(-7)^2 = 49`$ as well.

```math
\begin{aligned}
x^2 &= 49 && \text{take the root, plus and minus} \\
x &= 7 \text{ or } x = -7
\end{aligned}
```

```graph
alt: The curve y = x^2, a valley with its lowest point at the origin, and a level line whose height you can change. The line meets the curve on the left and on the right, at the same distance from the middle.
title: x^2 = a
x: -5..5
y: -4..20
xstep: 1
ystep: 4
slider a = 9 (-3..16 step 1)
y = x^2
y = a
show "a" = a
```

Move the line. Above zero there are two solutions, at zero there's one, and below zero there's none: **no real number has a negative square**.

> [!PITFALL]
> The sign $`\sqrt{49}`$ is one number, 7. The equation $`x^2 = 49`$ has two solutions. The second one comes from you, not from the root sign.

Get the square alone first, as you did with the bars in [AL25](/tracks/algebra/al25-absolute-value-equations):

```math
\begin{aligned}
3x^2 - 5 &= 70 && \text{add 5 to both sides} \\
3x^2 &= 75 && \text{divide both sides by 3} \\
x^2 &= 25 && \text{take the root, plus and minus} \\
x &= 5 \text{ or } x = -5
\end{aligned}
```

If a whole parenthesis is squared, take the root first and then solve two short equations:

```math
\begin{aligned}
(x - 3)^2 &= 16 && \text{take the root, plus and minus} \\
x - 3 &= 4 \text{ or } x - 3 = -4 && \text{add 3 to both sides, in each part} \\
x &= 7 \text{ or } x = -1
\end{aligned}
```

## Roots that don't come out even

$`\sqrt{20}`$ isn't a whole number. But 20 is between 16 and 25, so its root is between 4 and 5, a bit closer to 4. A calculator says $`\sqrt{20} \approx 4.472`$.

It doesn't stop there, and it never repeats. The root of a whole number is either a whole number or can't be written as a fraction at all. Such numbers are called **irrational**. So $`\sqrt{20}`$ isn't an unfinished calculation: it **is** the exact answer, and 4.472 is only close.

> [!TIP]
> Leave the root in your answer unless the question asks for a decimal. $`x = \sqrt{20}`$ is exact, and you can still round it later. The other way round doesn't work.

## The root of a square

Squaring and taking the root undo each other, with one catch. Try $`x = -3`$: $`\sqrt{(-3)^2} = \sqrt{9} = 3`$. Not $`-3`$, but its distance from zero. You know a sign for that:

```math
\sqrt{x^2} = |x|
```

## Practice

Solve the equations, and work out the rest.

1. $`\sqrt{81}`$
2. $`\sqrt{\frac{4}{25}}`$
3. $`-\sqrt{36}`$
4. $`x^2 = 100`$
5. $`x^2 = -9`$
6. $`2x^2 = 72`$
7. $`x^2 + 4 = 4`$
8. $`x^2 - 1 = 12`$
9. $`(x + 2)^2 = 25`$
10. Between which two whole numbers is $`\sqrt{60}`$?

:::solution Answers
1. $`9`$
2. $`\frac{2}{5}`$
3. $`-6`$. The minus sign stands outside the root.
4. $`x = 10 \text{ or } x = -10`$
5. No solution. A square is never negative.
6. $`x = 6 \text{ or } x = -6`$, from $`x^2 = 36`$.
7. $`x = 0`$, the only one. Zero has no second sign.
8. $`x = \sqrt{13} \text{ or } x = -\sqrt{13}`$
9. $`x = 3 \text{ or } x = -7`$
10. Between $`7`$ and $`8`$, because 60 is between 49 and 64.
:::

## Self-check

> [!CHECK]
> - Why is $`\sqrt{25}`$ only 5, but $`x^2 = 25`$ has two solutions?
> - What is $`\sqrt{x^2}`$ for $`x = -8`$?
> - Which is exact, $`\sqrt{2}`$ or 1.41421356?

## Checkpoint

You can undo a square. Next: [AL35](/tracks/algebra/al35-simplify-roots), where $`\sqrt{50}`$ turns out to have a 5 inside.
