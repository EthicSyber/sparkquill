---
title: "CA0: Two questions"
group: "Unit 1: Derivatives"
summary: Calculus answers two questions: how fast, and how much. This unit is about the first one.
---
## What you'll learn

- which two questions calculus answers
- what the derivative tells you about a graph
- the different ways to write a derivative

## How fast, and how much?

A car drives through a city. Two screens belong to it: one shows the distance so far, and one shows the speed right now.

- You see only the distance. *How fast is the car?* You need the **slope** of the distance.
- You see only the speed. *How far has it gone?* You need the **area** under the speed.

These two questions are all of calculus. The first one leads to **derivatives**, and the second one to **integrals**. You've met both at the end of precalculus. There, every answer took a limit and a lot of algebra. Now you get rules that do it in one line.

## What you know already

The slope of $`f`$ at a place is a limit ([PC51](/tracks/precalculus/pc51-a-slope-for-every-place)):

```math
f'(x) = \lim_{h \to 0} \frac{f(x + h) - f(x)}{h}
```

The new function $`f'`$ is the **derivative** of $`f`$. Read it as "f prime". For $`f(x) = x^2`$, the fraction is $`2x + h`$, and what's left is $`f'(x) = 2x`$.

Put in a number, and you get the slope there. At $`x = 3`$ the curve climbs with the slope $`f'(3) = 6`$, and at $`x = -1`$ it falls with the slope $`f'(-1) = -2`$.

## Read it from the graph

Move the slider and watch the number:

```graph
alt: The curve y = x cubed over 3 minus x with its tangent at a point that a slider moves from -2.5 to 2.5. The slope of the tangent is shown below. It is above 0 where the curve climbs, 0 at the hill at -1 and in the valley at 1, and below 0 in between.
title: The slope of a curve with a hill and a valley
x: -4..4
y: -4..4
xstep: 1
ystep: 1
slider a = 2 (-2.5..2.5 step 0.1)
y = x^3/3 - x
dashed line (a, a^3/3 - a) (a + 1, a^3/3 - a + a^2 - 1)
point (a, a^3/3 - a)
show "slope at a" = a^2 - 1
```

| The curve | The derivative |
|---|---|
| climbs | is above 0 |
| falls | is below 0 |
| is level for a moment | is 0 |
| is steep | is far from 0 |

## Four ways to write it

People invented calculus twice, and so there are several ways to write the same thing. For $`y = x^2`$:

```math
f'(x) = 2x \qquad y' = 2x \qquad \frac{dy}{dx} = 2x \qquad \frac{d}{dx} x^2 = 2x
```

- $`\frac{dy}{dx}`$ reminds you where it comes from: a small step up, divided by a small step to the side.
- $`\frac{d}{dx}`$ is an order: "take the derivative of what comes next".

> [!PITFALL]
> $`f(3)`$ and $`f'(3)`$ are different things. The first one says how high the curve is at 3, and the second one how steep it is there.

> [!TIP]
> [`diff(x^2)`](/math#diff%28x%5E2%29) gives you a derivative with all the steps, and `diffquotient(x^2)` shows the way with the limit.

## Practice

1. $`f(x) = x^2`$. What's $`f'(5)`$?
2. $`f(x) = x^2`$. Where is the slope $`-8`$? Answer with the place.
3. $`f(3) = 7`$ and $`f'(3) = 0`$. How steep is the curve at 3?
4. $`f'(4) = -2`$. Does the curve climb or fall at 4?
5. $`f(x) = 5x - 2`$. What's $`f'(x)`$?
6. The distance is $`s(t) = t^2`$ meters after $`t`$ seconds. How fast is it after 6 seconds, in meters per second?
7. You know the speed of a car at every moment. Do you need a slope or an area to find out how far it goes?
8. $`f(x) = x^2`$. What's $`f(3) + f'(3)`$?

:::solution Answers
1. $`10`$
2. $`-4`$
3. $`0`$. It's level there.
4. It falls, because the slope is below 0.
5. $`5`$. A line has the same slope everywhere.
6. $`12`$
7. An area.
8. $`15`$, because $`9 + 6 = 15`$.
:::

## Self-check

> [!CHECK]
> - Which two questions does calculus answer?
> - What does the derivative tell you where the curve is level?
> - How do you read d/dx?

## Checkpoint

No more limits for every power. There's a pattern: [CA1](/tracks/calculus/ca01-the-exponent-comes-down).
