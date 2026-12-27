---
title: "CA78: Step by step"
group: "Unit 6: Differential equations"
summary: Go a small step along the slope, look again, and go on. That's how computers do it.
---
## What you'll learn

- how to follow a slope field with a pencil: Euler's method
- how large the error is, and what makes it smaller
- why some step sizes go completely wrong

## Walk along the tangent

You start at $`y(0) = 1`$, and you know $`y' = x + y`$. What's $`y(1)`$?

At the start, the slope is $`0 + 1 = 1`$. For a short time, that's nearly right. So go a step of the width $`h = 0.25`$ along the tangent. Then look at the slope again. That's **Euler's method**:

> **new $`y`$ = old $`y`$ + $`h \cdot`$ slope**

| x | y | Slope x + y | Step up |
|---|---|---|---|
| 0 | 1 | 1 | 0.25 |
| 0.25 | 1.25 | 1.5 | 0.375 |
| 0.5 | 1.625 | 2.125 | 0.53125 |
| 0.75 | 2.15625 | 2.90625 | 0.7265625 |
| 1 | 2.8828125 | | |

So $`y(1) \approx 2.88`$. The right value is $`2e - 2 \approx 3.44`$.

```graph
alt: The four straight steps from the point (0, 1) to (1, 2.88), and the real solution above them. The gap grows with every step.
title: Always a bit behind
x: -0.1..1.2
y: 0..4
xstep: 0.25
ystep: 1
slopes x + y
follow x + y from (0, 1) "solution"
segment (0.0000, 1.0000) (0.2500, 1.2500)
segment (0.2500, 1.2500) (0.5000, 1.6250)
segment (0.5000, 1.6250) (0.7500, 2.1562)
segment (0.7500, 2.1562) (1.0000, 2.8828)
point (0, 1)
point (0.25, 1.25)
point (0.5, 1.625)
point (0.75, 2.15625)
point (1, 2.8828125)
```

The solution bends up, and a tangent doesn't. So here each step lands too low.

## Smaller steps

| Steps | Value | Error |
|---|---|---|
| 4 | 2.883 | 0.554 |
| 10 | 3.187 | 0.249 |
| 100 | 3.410 | 0.027 |
| 1000 | 3.434 | 0.003 |

Ten times as many steps make the error about ten times smaller. That's honest, but slow.

There's a better way. Look at the slope at the start of the step, in its middle and at its end, and take a clever average. That's the method of **Runge and Kutta** from around 1900. With ten times as many steps, its error is ten thousand times smaller. Weather, orbits, crash tests: most of it runs on methods like that.

## When steps are too large

*Follow $`y' = -10y`$ from $`y(0) = 1`$ with $`h = 0.25`$.* Each step multiplies $`y`$ by $`1 - 10 \cdot 0.25 = -1.5`$. So you get 1, −1.5, 2.25, −3.375 and so on. But the real solution $`e^{-10x}`$ quietly goes to 0.

The steps jump over the goal, and each time a bit further. With $`h = 0.05`$, the factor is $`0.5`$, and all is well.

> [!PITFALL]
> Take the slope at the **start** of the step, with the old $`x`$ and the old $`y`$. If you change $`x`$ first, you get another method and other numbers.

> [!TIP]
> [`euler(y' = x + y, y(0) = 1, 1, 4)`](/math#euler%28y%27%20%3D%20x%20%2B%20y%2C%20y%280%29%20%3D%201%2C%201%2C%204%29) shows the table, and [`ode(x + y, (0, 1), 1)`](/math#ode%28x%20%2B%20y%2C%20%280%2C%201%29%2C%201%29) uses the method of Runge and Kutta.

## Practice

Use Euler's method.

1. $`y' = y`$ with $`y(0) = 1`$. What's $`y(1)`$ with two steps?
2. $`y' = 2x`$ with $`y(0) = 0`$. What's $`y(3)`$ with three steps?
3. $`y' = x - y`$ with $`y(0) = 2`$. What's $`y(0.5)`$ with one step?
4. $`y' = x y`$ with $`y(1) = 2`$. What's $`y(2)`$ with two steps?
5. $`y' = -2y`$ with $`y(0) = 1`$. What's $`y(2)`$ with two steps? The real value is $`e^{-4}`$.
6. $`y' = y`$ with $`y(0) = 1`$. Which formula gives $`y(1)`$ with $`n`$ steps?
7. With 50 steps, the error is 0.04. About how large is it with 200 steps?
8. A solution bends down everywhere. Are Euler's steps too high or too low?

:::solution Answers
1. $`1.5^2 = 2.25`$
2. 6. The steps go up by 0, 2 and 4.
3. $`2 + 0.5 \cdot (-2) = 1`$
4. $`5.25`$. After the first step it's 3.
5. 1. The steps are far too large.
6. $`\left(1 + \dfrac{1}{n}\right)^n`$. With more and more steps, it goes to $`e`$.
7. About 0.01
8. Too high, because the tangent lies above the curve.
:::

## Self-check

> [!CHECK]
> - What does one step of Euler's method do?
> - What happens to the error when you take twice as many steps?
> - How can a method run away although the solution goes to 0?

## Checkpoint

Numbers are fine. But sometimes you get a formula, and it only takes sorting: [CA79](/tracks/calculus/ca79-each-letter-to-its-side).
