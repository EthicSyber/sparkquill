---
title: "NM53: Two poor guesses, one good one"
group: "Unit 4: Slopes and areas from numbers"
summary: If you know how an error shrinks, you can take it away.
---
## What you'll learn

- how to mix two estimates so that their errors cancel
- how to do it for any order
- how to see how good a result is, without knowing the true value

## Take the error away

You estimate a slope from both sides. With the step $`h`$, you get 1.6, and with half of it, you get 1.15. You don't know the true value $`T`$. But you know that half the step leaves a **quarter** of the error.

The second estimate is closer by 0.45. That's the $`\frac{3}{4}`$ of the error that went away. So the last quarter is a third of it, 0.15. Take it away, too:

```math
1.15 - \frac{0.45}{3} = 1
```

That's the better guess: 1. It's better than both numbers that it's made of.

```graph
alt: Two estimates against the square of the step. The points for the step and half of it are on a line. Where the line meets the vertical axis, at the step 0, is the better value.
title: Read the line at 0
x: -0.15..1.2
y: 0.9..1.8
xstep: 0.25
ystep: 0.2
line (1, 1.6) (0.25, 1.15)
point (1, 1.6) "h"
point (0.25, 1.15) "h/2"
point (0, 1) "at the step 0"
```

In the picture, the estimates are drawn against $`h^2`$. There, they're almost on a line. You go along it to $`h^2 = 0`$, to the step that no computer can take.

## The formula

Call the estimates $`A`$ for the step $`h`$ and $`B`$ for half of it. For the order 2, the mix is

```math
\frac{4B - A}{3}
```

Check it: $`\frac{4 \cdot 1.15 - 1.6}{3} = 1`$. The numbers 4 and $`-1`$ add up to 3, so it's a mix whose weights add up to 1, but one of them is negative.

For the order $`p`$, half the step leaves $`\frac{1}{2^p}`$ of the error. So:

| Order | Mix |
|---|---|
| 1 | $`2B - A`$ |
| 2 | $`\frac{4B - A}{3}`$ |
| 4 | $`\frac{16B - A}{15}`$ |

This is **Richardson extrapolation**. Lewis Fry Richardson used it more than a hundred years ago, when he tried to work out the weather by hand.

## A real one

For the slope of $`e^x`$ at 0, both sides give

- $`h = 0.1`$: 1.0016675, off by 0.0017
- $`h = 0.05`$: 1.0004167, off by 0.0004

The mix gives 0.9999998. Its error is 2000 times smaller than that of the better one, and it cost only two more values.

If you write it out, you'll find an old friend: the stencil with five places from [NM50](/tracks/numerical-methods/nm50-more-neighbors). Nobody had to solve five equations this time.

## Do it again

The mix has an error, too. For both sides, it shrinks like $`h^4`$. So with three estimates, you can mix twice: first with 4 and 3, then with 16 and 15. That gives a triangle of numbers, as in [NM35](/tracks/numerical-methods/nm35-no-formula-needed).

## A free error check

The difference of the two estimates tells you how good they are. For the order 2, the better one is off by about $`\frac{B - A}{3}`$. You don't need the true value for this. **Programs do exactly that** when they tell you how large their error is.

> [!PITFALL]
> This only works if the error really shrinks as you think. Check it with three estimates: for the order 2, the differences should shrink to about a quarter. If they don't, there's a corner or noise, and the mix makes it worse.

> [!TIP]
> `richardson([1.6, 1.15], 2)` ([try it](/math#richardson%28%5B1.6%2C%201.15%5D%2C%202%29)) mixes for you. Give it the values for $`h`$, $`\frac{h}{2}`$ and so on, and the order.

## Practice

1. Two estimates of the order 2 are 5 for $`h`$ and 4.25 for half of it. What's the mix?
2. The order is 1, and the estimates are 2.4 and 2.2. What's the mix?
3. The order is 4, and the estimates are 1 and 2.5. What's the mix?
4. The order is 2, and the estimates are 7.9 and 8.2. By how much is the better one off, about?
5. What does the mix say?
6. Three estimates are 10, 6 and 5. By which factor do the differences shrink?
7. Which order does this mean?
8. Mix the last two of them.
9. A rule has the order 3. By which number do you multiply the better estimate?

:::solution Answers
1. $`4`$. $`\frac{17 - 5}{3}`$
2. $`2`$. $`4.4 - 2.4`$
3. $`2.6`$. $`\frac{40 - 1}{15}`$
4. $`0.1`$. $`\frac{8.2 - 7.9}{3}`$
5. $`8.3`$. $`8.2 + 0.1`$
6. $`4`$. From 4 to 1
7. $`2`$. $`2^2 = 4`$
8. $`\frac{14}{3}`$. $`\frac{20 - 6}{3}`$
9. $`8`$. And then you divide by 7.
:::

## Self-check

> [!CHECK]
> - Which part of the error is still there after you've halved the step?
> - Why do you have to know the order?
> - How do you find out how good an estimate is, if nobody knows the true value?

## Checkpoint

That's enough about slopes. The other big question is the area. It starts simple: you have a table with values, and the steps aren't even. [NM54](/tracks/numerical-methods/nm54-areas-from-a-table).
