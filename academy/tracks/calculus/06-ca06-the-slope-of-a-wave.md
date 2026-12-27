---
title: "CA6: The slope of a wave"
group: "Unit 1: Derivatives"
summary: The slope of the sine is the cosine. You can see it before you prove it.
---
## What you'll learn

- the derivatives of sine, cosine and tangent
- how to see them in the graph
- why angles have to be in radians

## Look first

Follow the sine and write down its slope. At 0 it climbs. At the top it's level. Then it falls, it's steepest where it crosses the axis, and at the bottom it's level again.

```graph
alt: The sine curve with a tangent at a movable point, and the cosine as a dashed curve. A filled point on the dashed curve is always as high as the tangent is steep.
title: The slope of the sine draws the cosine
x: -1..7
y: -2..2
xstep: pi/2
ystep: 1
slider a = 1 (0..6.2 step 0.1)
y = sin(x)
dashed curve (t, cos(t)) for t in -1..7
line (a, sin(a)) (a + 1, sin(a) + cos(a))
point (a, sin(a))
point (a, cos(a))
show "slope of the sine at a" = cos(a)
```

The slopes draw a new wave, a quarter turn ahead. That's the cosine:

```math
\frac{d}{dx} \sin x = \cos x \qquad \frac{d}{dx} \cos x = -\sin x
```

The minus makes sense, too: the cosine starts at the top, and the first thing it does is fall.

## Prove it

Take the sine of a sum ([TR28](/tracks/trigonometry/tr28-sums-of-angles)):

```math
\frac{\sin(x + h) - \sin x}{h} = \sin x \cdot \frac{\cos h - 1}{h} + \cos x \cdot \frac{\sin h}{h}
```

You know both limits from [PC48](/tracks/precalculus/pc48-squeezed):

```math
\lim_{h \to 0} \frac{\cos h - 1}{h} = 0 \qquad \lim_{h \to 0} \frac{\sin h}{h} = 1
```

So $`\sin x \cdot 0 + \cos x \cdot 1`$ is left, and that's $`\cos x`$.

## The tangent

It's a fraction, $`\frac{\sin x}{\cos x}`$, so use the quotient rule:

```math
\frac{d}{dx} \tan x = \frac{\cos x \cdot \cos x + \sin x \cdot \sin x}{\cos^2 x} = \frac{1}{\cos^2 x}
```

Above, Pythagoras makes it 1 ([TR24](/tracks/trigonometry/tr24-always-true)). This slope is never below 1: the tangent always climbs.

## Mix it with the other rules

```math
\begin{aligned}
\frac{d}{dx} (3\sin x - 4\cos x) &= 3\cos x + 4\sin x \\
\frac{d}{dx} (x^2 \sin x) &= 2x\sin x + x^2 \cos x
\end{aligned}
```

> [!PITFALL]
> All of this is true only in **radians**. In degrees, $`\frac{\sin h}{h}`$ goes to $`\frac{\pi}{180}`$, and every slope would drag this number along.

## Practice

Find the derivative in problems 1 to 5.

1. $`5\sin x`$
2. $`\sin x + \cos x`$
3. $`x\cos x`$
4. $`x^2 - 3\cos x`$
5. $`\dfrac{\sin x}{x}`$
6. How steep is $`y = \sin x`$ at $`x = \pi`$?
7. How steep is $`y = \tan x`$ at $`x = \dfrac{\pi}{4}`$?
8. What's the tangent to $`y = \sin x`$ at $`x = 0`$? Answer with an equation.

:::solution Answers
1. $`5\cos x`$
2. $`\cos x - \sin x`$
3. $`\cos x - x\sin x`$
4. $`2x + 3\sin x`$
5. $`\dfrac{x\cos x - \sin x}{x^2}`$
6. $`-1`$
7. $`2`$
8. $`y = x`$
:::

## Self-check

> [!CHECK]
> - Which of the two gets a minus?
> - How do you find the derivative of the tangent yourself?
> - What goes wrong with degrees?

## Checkpoint

What about the sine of 3x? For this you need the most useful rule of all: [CA7](/tracks/calculus/ca07-gears).
