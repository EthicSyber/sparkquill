---
title: "CA14: Slopes of slopes"
group: "Unit 1: Derivatives"
summary: Take the derivative again, and you learn how the slope itself changes. That's acceleration.
---
## What you'll learn

- what a second derivative is
- what it says about motion and about graphs
- which functions come back after a few derivatives

## Again

The derivative is a function, so it has a derivative, too. For $`f(x) = x^4 - 2x^3`$:

```math
f'(x) = 4x^3 - 6x^2 \qquad f''(x) = 12x^2 - 12x \qquad f'''(x) = 24x - 12
```

$`f''`$ is the **second derivative**. Read it as "f double prime". You may also see $`\frac{d^2y}{dx^2}`$. After three primes people write a number: $`f^{(4)}(x) = 24`$.

Each time, the degree gets 1 smaller. After enough steps, every polynomial ends at 0.

## Place, speed, acceleration

| What it says | In symbols |
|---|---|
| where it is | $`s(t)`$ |
| how fast it is | $`v(t) = s'(t)`$ |
| how its speed changes | $`a(t) = v'(t) = s''(t)`$ |

You feel the second derivative in your stomach. At a steady 100 km/h you feel nothing. You only feel it when the speed changes, on the gas or on the brake.

A ball flies up and is $`h(t) = 30t - 5t^2`$ meters high after $`t`$ seconds. Its speed is $`h'(t) = 30 - 10t`$, and its acceleration is $`h''(t) = -10`$, all the time. That's gravity. It pulls down while the ball climbs, and even at the top, where the speed is 0.

## Which way it bends

If the slope grows, the curve bends upward, like a bowl. If the slope shrinks, it bends downward, like a hill.

```graph
alt: The curve y = x cubed over 3 minus x and its tangent at a movable point. Left of 0, the curve lies below its tangent and bends downward. Right of 0, it lies above and bends upward. The second derivative is shown below.
title: Below 0 it bends down, above 0 it bends up
x: -4..4
y: -4..4
xstep: 1
ystep: 1
slider a = 1 (-2.4..2.4 step 0.1)
y = x^3/3 - x
dashed line (a, a^3/3 - a) (a + 1, a^3/3 - a + a^2 - 1)
point (a, a^3/3 - a)
show "slope" = a^2 - 1
show "second derivative" = 2a
```

| $`f''(x)`$ | The curve | Example |
|---|---|---|
| above 0 | bends upward | $`x^2`$ |
| below 0 | bends downward | $`-x^2`$ |

## In circles

The exponential $`e^x`$ stays the same forever. The sine comes back after four steps:

```math
\sin x \to \cos x \to -\sin x \to -\cos x \to \sin x
```

Look at the second step: $`f''(x) = -f(x)`$. The sine is always pulled back toward 0, and the more, the further away it is. That's how a spring works, and a pendulum, and a string of a guitar. So all of them swing in sine waves.

> [!TIP]
> [`diff(x^4 - 2x^3, x, 3)`](/math#diff%28x%5E4%20-%202x%5E3%2C%20x%2C%203%29) takes three derivatives and shows each of them.

## Practice

1. $`f(x) = x^5`$. What's $`f''(x)`$?
2. $`f(x) = 3x^2 - 8x + 1`$. What's $`f''(x)`$?
3. $`f(x) = \cos x`$. What's $`f''(x)`$?
4. $`f(x) = e^{2x}`$. What's $`f'''(x)`$?
5. $`f(x) = \ln x`$. What's $`f''(x)`$?
6. A car has driven $`s(t) = t^3`$ meters after $`t`$ seconds. What's its acceleration at 2 seconds, in m/s²?
7. Does $`y = x^4 - 6x^2`$ bend upward or downward at $`x = 0`$?
8. What's the 40th derivative of $`\sin x`$?

:::solution Answers
1. $`20x^3`$
2. $`6`$
3. $`-\cos x`$
4. $`8e^{2x}`$
5. $`-\dfrac{1}{x^2}`$
6. $`12`$
7. Downward, because the second derivative is $`-12`$ there.
8. $`\sin x`$, because 40 is a multiple of 4.
:::

## Self-check

> [!CHECK]
> - What's the second derivative of a place?
> - Which way does a curve bend if its slope grows?
> - After how many steps does the sine come back?

## Checkpoint

You have every rule there is. One look at all of them: [CA15](/tracks/calculus/ca15-every-rule-on-one-page).
