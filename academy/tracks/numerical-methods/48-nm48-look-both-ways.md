---
title: "NM48: Look both ways"
group: "Unit 4: Slopes and areas from numbers"
summary: A slope from both sides is much better than a slope from one side.
---
## What you'll learn

- how to estimate a slope from two values
- why it pays to look back and ahead
- how fast the error shrinks

## How fast is the train?

A train reports how far it has gone: 40 km at 9 minutes, 42 km at 10 minutes and 46 km at 11 minutes. How fast is it at 10 minutes?

- **Ahead:** from 10 to 11, it went 4 km in a minute.
- **Back:** from 9 to 10, it went 2 km in a minute.
- **Both sides:** from 9 to 11, it went 6 km in 2 minutes. That's 3 km in a minute.

The train is getting faster. So the first number is too large, the second one is too small, and the third one is the best guess.

## Three formulas

You know the slope as a limit from [PC50](/tracks/precalculus/pc50-the-line-that-touches). A computer can't take a limit. It takes a small step $`h`$ and stops there:

| Way | Formula |
|---|---|
| Ahead | $`\frac{f(x + h) - f(x)}{h}`$ |
| Back | $`\frac{f(x) - f(x - h)}{h}`$ |
| Both sides | $`\frac{f(x + h) - f(x - h)}{2h}`$ |

The last one is also called the **central difference**. Its two points are two steps apart, so you divide by $`2h`$.

```graph
alt: The curve y = x^3/3 near the place 1. A slider changes the step. The line through the points one step before and one step after 1 is almost parallel to the tangent. The line to the next point alone is steeper.
title: The true slope is 1 (dashed)
x: -0.6..2.4
y: -0.6..3.4
xstep: 1
ystep: 1
slider h = 0.8 (0.1..1 step 0.1)
y = x^3/3 for x in -0.5..2.1
dashed line (1, 1/3) (2, 4/3)
line (1 - h, (1 - h)^3/3) (1 + h, (1 + h)^3/3)
point (1 - h, (1 - h)^3/3)
point (1 + h, (1 + h)^3/3)
hollow point (1, 1/3)
show "one side" = ((1 + h)^3 - 1)/(3h)
show "both sides" = ((1 + h)^3 - (1 - h)^3)/(6h)
```

Move the slider. The line through both neighbors turns into the tangent's direction long before the line to one side does.

## How much better?

Take $`\sin x`$ at 1. The true slope is $`\cos 1 \approx 0.540302`$.

| Step | Error ahead | Error with both sides |
|---|---|---|
| $`0.1`$ | $`0.0429`$ | $`0.0009`$ |
| $`0.01`$ | $`0.00422`$ | $`0.000009`$ |

A step that's ten times smaller makes the first error ten times smaller. But it makes the second one **a hundred times** smaller. The first way has the order 1, the second one has the order 2, as you know it from [NM14](/tracks/numerical-methods/nm14-fewer-steps).

## Why

Near $`x`$, a smooth curve is a line plus a bend plus smaller things. That's Taylor's idea from [CA70](/tracks/calculus/ca70-everything-from-one-point):

```math
f(x + h) = f(x) + h f'(x) + \frac{h^2}{2} f''(x) + \dots
```

```math
f(x - h) = f(x) - h f'(x) + \frac{h^2}{2} f''(x) - \dots
```

The bend is the same on both sides. Subtract the two lines, and it's gone. What's left is a much smaller error:

```math
\frac{f(x + h) - f(x - h)}{2h} \approx f'(x) + \frac{h^2}{6} f'''(x)
```

So for every parabola, both sides together give exactly the right slope, no matter how large the step is.

> [!PITFALL]
> At a corner, both sides together tell a nice lie. For $`\sqrt{x^2}`$ at 0, they say 0, but there's no slope at all. If the two single sides don't agree even for small steps, be careful.

> [!TIP]
> `bothsides(sin(x), 1, 0.1)` ([try it](/math#bothsides%28sin%28x%29%2C%201%2C%200.1%29)) compares all three ways with the true slope.

## Practice

1. $`f(x) = x^2`$. What's the slope at 3 with one step ahead and $`h = 1`$?
2. And with one step back?
3. And from both sides?
4. $`f(x) = x^3`$. What do both sides say at 2 with $`h = 1`$?
5. The true slope there is 12. What do you get with $`h = 0.1`$?
6. A pool has 30 cm of water at 2 o'clock and 42 cm at 4 o'clock. How fast does it rise at 3 o'clock, in cm per hour?
7. An error with both sides is 0.04. You halve the step. What's the error then, about?
8. And if the error of a single side is 0.04, and you halve the step?
9. $`f(x) = 2x^2 - 5x + 1`$. What do both sides say at 4 with $`h = 2`$?

:::solution Answers
1. $`7`$. $`16 - 9`$
2. $`5`$. $`9 - 4`$
3. $`6`$. $`\frac{16 - 4}{2}`$, and that's exactly right.
4. $`13`$. $`\frac{27 - 1}{2}`$
5. $`12.01`$. The error is $`h^2`$ here.
6. $`6`$. $`\frac{42 - 30}{2}`$
7. $`0.01`$. A quarter
8. $`0.02`$. Half
9. $`11`$. For a parabola, it's exact: $`4 \cdot 4 - 5`$.
:::

## Self-check

> [!CHECK]
> - Why do you divide by two steps, not by one?
> - What cancels when you look both ways?
> - Why isn't that enough at a corner?

## Checkpoint

You've subtracted the values on both sides, and the bend was gone. What if you add them? Then the slope is gone, and the bend is all that's left. [NM49](/tracks/numerical-methods/nm49-the-bend-from-three-points).
