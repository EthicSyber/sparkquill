---
title: "CA86: A new letter, again"
group: "Unit 6: Differential equations"
summary: Substitution helped with integrals. It helps with equations, too.
---
## What you'll learn

- how $`v = \frac{y}{x}`$ makes the letters sortable
- how Bernoulli's trick turns a power of $`y`$ into a linear equation
- how to choose a new letter

## Only the quotient counts

*Solve $`y' = \frac{y}{x} + \frac{y^2}{x^2}`$.* You can't sort the letters, and it isn't linear. But on the right side, $`y`$ and $`x`$ only appear together, as $`\frac{y}{x}`$. Give that a letter:

```math
v = \frac{y}{x} \qquad y = x v \qquad y' = v + x v'
```

The last one is the product rule. Put it in:

```math
v + x v' = v + v^2 \qquad x v' = v^2
```

Now the letters can be sorted:

```math
\int \frac{1}{v^2} \, dv = \int \frac{1}{x} \, dx \qquad -\frac{1}{v} = \ln x + C
```

So $`v = -\frac{1}{\ln x + C}`$, and with $`y = xv`$:

```math
y = -\frac{x}{\ln x + C}
```

> **If the slope only depends on $`\frac{y}{x}`$, use $`v = \frac{y}{x}`$. Then the variables separate.**

How do you notice? Make $`x`$ and $`y`$ twice as large. If the slope stays the same, it works. In the slope field, all strokes on a line through the origin are parallel.

```graph
alt: The slope field of y' = (x - y)/(x + y). Along each line through the origin, all strokes are parallel. A solution runs through a movable point.
title: Along a dashed line, all strokes are parallel
x: 0.2..6
y: -4..4
xstep: 1
ystep: 1
drag A = (1, 1)
slopes (x - y)/(x + y)
follow (x - y)/(x + y) from A
dashed segment (0, 0) (6, 3)
dashed segment (0, 0) (6, -2)
```

## Bernoulli's trick

*Solve $`y' + y = e^x y^2`$.* Without the $`y^2`$ it would be linear. Divide by $`y^2`$:

```math
\frac{y'}{y^2} + \frac{1}{y} = e^x
```

Now look at $`v = \frac{1}{y}`$. Its derivative is $`v' = -\frac{y'}{y^2}`$, and that's just what stands there. So $`-v' + v = e^x`$, or

```math
v' - v = -e^x
```

That's linear, with the factor $`e^{-x}`$. You get $`(e^{-x} v)' = -1`$, so $`v = (C - x)e^x`$. And back:

```math
y = \frac{1}{(C - x)e^x}
```

> **For $`y' + p y = q y^n`$, use $`v = y^{1-n}`$. Then the equation is linear.**

For $`n = 2`$ it's $`v = \frac{1}{y}`$, and for $`n = 3`$ it's $`v = \frac{1}{y^2}`$. Jacob Bernoulli asked for this solution in 1695. Leibniz found the trick a year later.

## How to choose

| You see | Try |
|---|---|
| only $`\frac{y}{x}`$ | $`v = \frac{y}{x}`$ |
| linear, plus one power $`y^n`$ | $`v = y^{1-n}`$ |
| only $`x + y`$ together | $`v = x + y`$ |

For the last line, take $`y' = (x + y)^2`$. With $`v = x + y`$ it's $`v' = 1 + y' = 1 + v^2`$, so $`v = \tan(x + C)`$ and $`y = \tan(x + C) - x`$.

> [!PITFALL]
> Change $`y'`$, too. With $`y = xv`$, the derivative isn't $`v'`$ and not $`x v'`$. It's $`v + x v'`$.

> [!TIP]
> [`y' = y/x + y^2/x^2`](/math#y%27%20%3D%20y%2Fx%20%2B%20y%5E2%2Fx%5E2) and [`y' + y = e^x*y^2`](/math#y%27%20%2B%20y%20%3D%20e%5Ex%2Ay%5E2) find the new letter by themselves.

## Practice

1. Which letter helps with $`y' = \dfrac{y^2}{x^2} + 1`$?
2. Which letter helps with $`y' + 3y = x y^4`$?
3. Solve $`y' = \dfrac{x + y}{x}`$ for $`x > 0`$.
4. Solve $`y' = \dfrac{y}{x} + \dfrac{x}{y}`$ with $`y(1) = 2`$.
5. Solve $`y' + y = y^2`$ with $`y(0) = \dfrac{1}{3}`$.
6. Solve $`y' - y = -x y^2`$ with $`y(0) = \dfrac{1}{4}`$.
7. Solve $`y' = \dfrac{2y}{x} + \dfrac{y^2}{x^2}`$ with $`y(1) = 1`$.
8. Solve $`y' = (x + y)^2`$ with $`y(0) = 0`$.

:::solution Answers
1. $`v = \dfrac{y}{x}`$
2. $`v = y^{-3}`$, because $`1 - 4 = -3`$.
3. $`y = x \ln x + C x`$
4. $`y = x \sqrt{2 \ln x + 4}`$
5. $`y = \dfrac{1}{1 + 2e^x}`$
6. $`y = \dfrac{1}{x - 1 + 5e^{-x}}`$
7. $`y = \dfrac{x^2}{2 - x}`$
8. $`y = \tan x - x`$
:::

## Self-check

> [!CHECK]
> - How do you test whether only $`\frac{y}{x}`$ counts?
> - What does Bernoulli's trick get rid of?
> - What do you do with $`y'`$ when you change the letter?

## Checkpoint

So far, you knew how fast something changes. In physics, you often know how fast the **speed** changes: [CA87](/tracks/calculus/ca87-two-derivatives).
