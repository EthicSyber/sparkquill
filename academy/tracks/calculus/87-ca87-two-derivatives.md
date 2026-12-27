---
title: "CA87: Two derivatives"
group: "Unit 6: Differential equations"
summary: Try an exponential function, and the equation turns into a quadratic one.
---
## What you'll learn

- how to solve $`a y'' + b y' + c y = 0`$
- why you may add solutions
- what to do when there's only one zero

## Guess, and be right

Which function is a mix of its own derivatives? Exponential functions are the best candidates, because $`e^{rx}`$ stays $`e^{rx}`$, and each derivative only brings down an $`r`$.

*Solve $`y'' - y' - 6y = 0`$.* Put in $`y = e^{rx}`$:

```math
r^2 e^{rx} - r e^{rx} - 6 e^{rx} = 0
```

The factor $`e^{rx}`$ is never 0, so divide by it:

```math
r^2 - r - 6 = 0 \qquad (r - 3)(r + 2) = 0
```

This is the **characteristic equation**. It gives $`r = 3`$ and $`r = -2`$, so $`e^{3x}`$ and $`e^{-2x}`$ are two solutions.

> **A differential equation has become a quadratic one.** For $`a y'' + b y' + c y = 0`$, solve $`a r^2 + b r + c = 0`$.

## Mix them

If two functions solve the equation, so does their sum, and so does any multiple. That's because derivatives of sums are sums, and there's a 0 on the right. So

```math
y = A e^{3x} + B e^{-2x}
```

And that's all of them. An equation of the order 2 needs two building blocks and two open numbers.

## Two facts

*Which solution has $`y(0) = 1`$ and $`y'(0) = 8`$?* The derivative is $`y' = 3A e^{3x} - 2B e^{-2x}`$. At 0, all the exponential functions are 1:

```math
A + B = 1 \qquad 3A - 2B = 8
```

So $`A = 2`$ and $`B = -1`$, and $`y = 2e^{3x} - e^{-2x}`$.

## Only one zero

*Solve $`y'' - 4y' + 4y = 0`$.* The quadratic is $`(r - 2)^2 = 0`$, so there's only $`e^{2x}`$. Where's the second building block? It's $`x e^{2x}`$. Check it:

```math
y = x e^{2x} \qquad y' = (2x + 1)e^{2x} \qquad y'' = (4x + 4)e^{2x}
```

Put it in: $`4x + 4 - 4(2x + 1) + 4x = 0`$. So

```math
y = (A + B x) e^{2x}
```

> **Two real zeros: $`A e^{r_1 x} + B e^{r_2 x}`$. One zero: $`(A + Bx)e^{rx}`$.**

```graph
alt: The solution of y'' + 3y' + 2y = 0 with the height 1 at the start and a slope s you can choose. For every s the curve ends up at 0. With a large slope, it first climbs to a peak. With a very negative one, it dips below 0 once and comes back.
title: Same height at the start, another slope
x: -0.5..5
y: -1.5..2
xstep: 1
ystep: 0.5
slider s = 0 (-6..4 step 0.5)
y = (2 + s)*e^(-x) - (1 + s)*e^(-2x) for 0..5
dashed line (0, 1) (1, 1 + s)
point (0, 1)
show "slope at the start" = s
```

What about $`r^2 + 9 = 0`$? No real zeros. But you've learned to calculate with $`i`$ for a reason. That's the next lesson.

> [!PITFALL]
> Put in both facts **after** you have the general solution. And $`y'(0)`$ needs the derivative of the whole solution, with the factors 3 and −2.

> [!TIP]
> [`y'' - y' - 6y = 0, y(0) = 1, y'(0) = 8`](/math#y%27%27%20-%20y%27%20-%206y%20%3D%200%2C%20y%280%29%20%3D%201%2C%20y%27%280%29%20%3D%208) shows the quadratic and both equations.

## Practice

Find all solutions, or the one that fits the facts.

1. $`y'' - 5y' + 6y = 0`$
2. $`y'' - 9y = 0`$
3. $`y'' + 6y' + 9y = 0`$
4. $`y'' + 4y' = 0`$
5. $`y'' + 3y' + 2y = 0`$ with $`y(0) = 1`$ and $`y'(0) = 0`$
6. $`y'' - y = 0`$ with $`y(0) = 4`$ and $`y'(0) = 2`$
7. $`y'' - 2y' + y = 0`$ with $`y(0) = 3`$ and $`y'(0) = 5`$
8. $`2y'' - 5y' + 2y = 0`$
9. Which equation $`y'' + b y' + c y = 0`$ has the solutions $`e^x`$ and $`e^{4x}`$?

:::solution Answers
1. $`y = A e^{3x} + B e^{2x}`$
2. $`y = A e^{3x} + B e^{-3x}`$
3. $`y = (A + Bx) e^{-3x}`$
4. $`y = A + B e^{-4x}`$
5. $`y = 2e^{-x} - e^{-2x}`$
6. $`y = 3e^x + e^{-x}`$
7. $`y = (3 + 2x) e^x`$
8. $`y = A e^{2x} + B e^{x/2}`$
9. $`y'' - 5y' + 4y = 0`$
:::

## Self-check

> [!CHECK]
> - Why does $`e^{rx}`$ work so well?
> - Why are there two open numbers?
> - What's the second building block when there's only one zero?

## Checkpoint

Pull at a spring and let go. No exponential function swings back and forth. Or does it? [CA88](/tracks/calculus/ca88-springs-and-swings).
