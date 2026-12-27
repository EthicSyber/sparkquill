---
title: "PC15: Stop the clock"
group: "Unit 2: Curves that move, points in space"
summary: Get rid of the time, and an equation in x and y is left.
---
## What you'll learn

- how to turn two formulas into one equation
- why sometimes only a part of the curve counts
- how to give any graph a clock

## Two become one

*Which curve is $`x = 2t + 1`$ and $`y = t^2`$?* The way of the point is some curve in $`x`$ and $`y`$. To see which one, get rid of $`t`$. Solve the easier equation for $`t`$:

```math
t = \frac{x - 1}{2}
```

Then put it into the other one, as in [AL18](/tracks/algebra/al18-substitution):

```math
y = \left(\frac{x - 1}{2}\right)^2 = \frac{(x - 1)^2}{4}
```

A parabola with the vertex $`(1, 0)`$. This is called **eliminating the parameter**.

> **Solve one equation for t, and put it into the other one.**

You can start with either of them, so choose the one without a square. For $`x = t^2 - 2t`$ and $`y = t + 1`$, the ladybug from [PC14](/tracks/precalculus/pc14-a-point-on-the-move), it's $`t = y - 1`$:

```math
\begin{aligned}
x &= (y - 1)^2 - 2(y - 1) \\
x &= y^2 - 4y + 3
\end{aligned}
```

## Only a part of it

*Which curve is $`x = \sqrt{t}`$ and $`y = t - 4`$?* From the first equation, $`t = x^2`$, so

```math
y = x^2 - 4
```

But be careful: $`x`$ is a root, and a root is never negative. The point only moves on the right half of this parabola.

```graph
alt: The parabola y = x squared minus 4, dashed. Only its right half, from (0, -4) on, is drawn as a solid line. A slider moves a point on it.
title: Half a parabola
size: equal
x: -5..5
y: -5..5
xstep: 1
ystep: 1
slider s = 4 (0..9 step 0.25)
dashed curve (t, t^2 - 4) for t in -3..3
curve (sqrt(t), t - 4) for t in 0..9
point P = (sqrt(s), s - 4)
show "time" = s
```

> [!PITFALL]
> When the clock is gone, the equation may draw more than the point ever visits. Look at the two formulas, and ask which $`x`$ and which $`y`$ can come out.

The direction gets lost, too. $`x = t`$, $`y = t^2`$ and $`x = -t`$, $`y = t^2`$ are the same parabola. One point runs through it to the right, and the other one to the left.

## You don't always need t itself

*$`x = e^t`$ and $`y = e^{2t}`$.* Because $`e^{2t}`$ is the square of $`e^t`$ ([AL31](/tracks/algebra/al31-powers-of-powers)), you see it at once:

```math
y = x^2
```

And as $`e^t`$ is always positive, it's only the part with $`x > 0`$.

## Give a graph a clock

The other direction is easy. For any function, let $`x`$ be the time. $`y = x^3 - x`$ becomes

```math
x = t \qquad y = t^3 - t
```

There are endlessly many ways, because the point may run faster or slower. $`x = 2t`$ and $`y = 8t^3 - 2t`$ is the same curve at twice the speed.

> [!TIP]
> [`eliminate(x = 2t + 1, y = t^2)`](/math#eliminate%28x%20=%202t%20+%201,%20y%20=%20t^2%29) in the math tools stops the clock for you, with the steps. It also says when only a part of the curve is drawn.

## Practice

Problems 1 to 4: get rid of $`t`$.

1. $`x = t + 2`$ and $`y = 3t`$
2. $`x = 2t`$ and $`y = t^2 + 1`$
3. $`x = t - 1`$ and $`y = \frac{1}{t}`$
4. $`x = \sqrt{t}`$ and $`y = t + 3`$
5. What's the smallest $`x`$ on the curve of problem 4?
6. $`x = t^2`$ and $`y = 2t`$. Write it as $`x = ...`$
7. $`x = t^2 + 1`$ and $`y = t^2 - 3`$. What's the equation?
8. What's the smallest $`x`$ on the curve of problem 7?
9. $`x = e^t`$ and $`y = e^{-t}`$. What's the equation?

:::solution Answers
1. $`y = 3x - 6`$, from $`t = x - 2`$.
2. $`y = \frac{x^2}{4} + 1`$
3. $`y = \frac{1}{x + 1}`$
4. $`y = x^2 + 3`$
5. $`0`$, because a root is never negative.
6. $`x = \frac{y^2}{4}`$
7. $`y = x - 4`$, because $`t^2 = x - 1`$.
8. $`1`$, because $`t^2`$ is never negative. So it isn't a whole line, but a ray.
9. $`y = \frac{1}{x}`$, only the branch with positive $`x`$.
:::

## Self-check

> [!CHECK]
> - Which of the two equations do you solve for $`t`$?
> - Why can the equation draw more than the point visits?
> - What gets lost when you stop the clock?

## Checkpoint

The simplest movement goes straight ahead: [PC16](/tracks/precalculus/pc16-lines-with-a-clock).
