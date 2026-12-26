---
title: "AL67: Quadratic equations in words"
group: "Unit 7: Quadratic equations"
summary: Areas, falling things and growth. The equation often has two solutions, and you decide which one fits.
---
## What you'll learn

- where quadratic equations turn up
- how to get from a text to the equation
- how to choose between two solutions

## Four steps

1. **Name** what you're looking for.
2. **Write** what you know as an equation.
3. **Solve** it, in the way that fits.
4. **Look back:** which solutions make sense? Then answer the question in words.

A square turns up when you multiply two things that both depend on $`x`$: length times width, price times number, time times speed.

## Around a pool

A pool is 8 meters long and 5 meters wide. A path of the same width runs all the way around it. Pool and path together cover 88 square meters. How wide is the path?

Call the width $`x`$. The path is on both sides, so everything is $`2x`$ longer and $`2x`$ wider:

```graph
alt: A rectangle 8 by 5 inside a larger one. The space between them has the same width x on all four sides. It isn't drawn to scale.
title: A pool and a path
size: equal
x: -3..11
y: -3..8
xstep: 100
ystep: 100
polygon (-1.5, -1.5) (9.5, -1.5) (9.5, 6.5) (-1.5, 6.5)
polygon (0, 0) (8, 0) (8, 5) (0, 5) "8 by 5"
point (8.75, 2.5) "x"
```

```math
\begin{aligned}
(8 + 2x)(5 + 2x) &= 88 && \text{multiply out} \\
4x^2 + 26x + 40 &= 88 && \text{subtract 88, divide by 2} \\
2x^2 + 13x - 24 &= 0 && \text{use the formula} \\
x &= \frac{-13 \pm \sqrt{361}}{4} && \sqrt{361} = 19 \\
x &= \frac{3}{2} \text{ or } x = -8
\end{aligned}
```

A path can't be -8 meters wide, so it's 1.5 meters. Check: $`11 \cdot 8 = 88`$.

> [!PITFALL]
> The path is at both ends. It's $`8 + 2x`$, not $`8 + x`$. A sketch shows it at once.

## Something falls

After $`t`$ seconds, a stone has fallen about $`5t^2`$ meters. If it's thrown upward from 20 meters with 15 meters per second, its height is $`20 + 15t - 5t^2`$. When does it hit the ground? When the height is 0:

```math
\begin{aligned}
20 + 15t - 5t^2 &= 0 && \text{divide by -5} \\
t^2 - 3t - 4 &= 0 && \text{factor} \\
(t - 4)(t + 1) &= 0 && \text{one factor is 0} \\
t &= 4 \text{ or } t = -1
\end{aligned}
```

After 4 seconds. The -1 lies before the throw, so it doesn't count.

> [!NOTE]
> The exact number is close to 4.9 on the ground of the earth, and 5 makes it easy to work with. Air slows things down too, and this equation leaves it out.

## The same growth twice

1,000 dollars grew to 1,210 in two years, by the same percentage each year. In [AL37](/tracks/algebra/al37-growth-and-decay) you multiplied by the same factor every time. Call the yearly part $`r`$:

```math
\begin{aligned}
1000 (1 + r)^2 &= 1210 && \text{divide by 1000} \\
(1 + r)^2 &= 1.21 && \text{take the root} \\
1 + r &= \pm 1.1 && \text{subtract 1} \\
r &= 0.1 \text{ or } r = -2.1
\end{aligned}
```

It grew by 10% a year. A loss of 210% isn't possible.

> [!TIP]
> Don't throw the second solution away without looking. If you ask for a number, or for a time on the way up and down, both may be right.

## Practice

Write the equation, solve it, and answer the question.

1. The square of a number is 30 more than the number. Which numbers can it be?
2. A rectangle is 5 cm longer than it's wide, and has an area of 84 square centimeters. How wide is it?
3. A stone falls from a height of 45 meters. After how many seconds does it land?
4. A ball is thrown upward from the ground with 20 meters per second. When is it 15 meters high?
5. 1,000 dollars grew to 1,440 in two years, by the same percentage each year. Which percentage?
6. A picture of 20 by 30 cm gets a frame of the same width all around. Together they cover 1,064 square centimeters. How wide is the frame?
7. Two numbers have the sum 10 and the product 22. What are they?
8. In a group, everybody shakes hands with everybody else once. That makes 66 handshakes. How many people are there?

:::solution Answers
1. $`n^2 = n + 30`$, so $`n = 6 \text{ or } n = -5`$. Both are right.
2. $`x(x + 5) = 84`$, so $`x = 7 \text{ or } x = -12`$. It's 7 cm wide.
3. $`45 - 5t^2 = 0`$, so $`t = 3 \text{ or } t = -3`$. After 3 seconds.
4. $`20t - 5t^2 = 15`$, so $`t = 1 \text{ or } t = 3`$. After 1 second on the way up, and after 3 seconds on the way down.
5. $`1000 (1 + r)^2 = 1440`$, so $`r = 0.2 \text{ or } r = -2.2`$. By 20%.
6. $`(20 + 2x)(30 + 2x) = 1064`$, so $`x = 4 \text{ or } x = -29`$. It's 4 cm wide.
7. $`x(10 - x) = 22`$, so $`x = 5 \pm \sqrt{3}`$. One is $`5 + \sqrt{3}`$, and the other $`5 - \sqrt{3}`$.
8. $`\frac{1}{2} n(n - 1) = 66`$, so $`n = 12 \text{ or } n = -11`$. 12 people. Each one shakes $`n - 1`$ hands, and every handshake was counted twice.
:::

## Self-check

> [!CHECK]
> - Why is it $`2x`$ around the pool, and not $`x`$?
> - When can both solutions be right?
> - What's the last step?

## Checkpoint

One lesson is left. [AL68](/tracks/algebra/al68-all-of-algebra) puts everything from AL0 on into one picture.
