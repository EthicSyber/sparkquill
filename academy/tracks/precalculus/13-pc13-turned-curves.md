---
title: "PC13: Turned curves"
group: "Unit 1: Conic sections"
summary: A term with xy means that the curve is turned. Turn the axes, and it's gone.
---
## What you'll learn

- what the term $`xy`$ does to a curve
- how to tell the kind of curve with one number
- how to turn the axes until the equation is simple

## A curve you know

The graph of $`y = \frac{1}{x}`$ has two branches and two asymptotes. Isn't that a hyperbola? Its equation is $`xy = 1`$, and that has no squares at all. But the degree is 2, so it belongs to the family. Its axis isn't level or upright, though. It goes up at 45°.

Turn your head by 45°. In terms of the new axes $`u`$ and $`v`$, a point has the coordinates

```math
x = \frac{u - v}{\sqrt{2}} \qquad y = \frac{u + v}{\sqrt{2}}
```

That's the turn from [TR67](/tracks/trigonometry/tr67-angles-add), with $`\cos 45^\circ = \sin 45^\circ = \frac{1}{\sqrt{2}}`$. Multiply both:

```math
xy = \frac{(u - v)(u + v)}{2} = \frac{u^2}{2} - \frac{v^2}{2}
```

So $`xy = 1`$ is $`\frac{u^2}{2} - \frac{v^2}{2} = 1`$. It **is** a hyperbola, with $`a = \sqrt{2}`$. Its vertices are $`\sqrt{2}`$ from the center, at $`(1, 1)`$ and $`(-1, -1)`$.

## The general equation

```math
Ax^2 + Bxy + Cy^2 + Dx + Ey + F = 0
```

> **If** $`B`$ **isn't 0, the curve is turned.**

Now you can't compare $`A`$ and $`C`$ alone. But there's a number that doesn't change when you turn the axes, and you've met it before:

| $`B^2 - 4AC`$ | The curve |
|---|---|
| negative | ellipse or circle |
| 0 | parabola |
| positive | hyperbola |

As always, a few such equations only draw lines, a point or nothing. *For $`xy = 1`$, it's $`1^2 - 4 \cdot 0 \cdot 0 = 1`$: a hyperbola. For $`x^2 + xy + y^2 = 3`$, it's $`1 - 4 = -3`$: an ellipse.*

## How far to turn

With a turn by the angle $`\theta`$, the term with $`uv`$ disappears if

```math
\tan 2\theta = \frac{B}{A - C}
```

If $`A = C`$, the denominator is 0, and the angle is 45°. You get this from the formulas for the double angle ([TR30](/tracks/trigonometry/tr30-twice-the-angle)): the new number in front of $`uv`$ is $`B\cos 2\theta - (A - C)\sin 2\theta`$, and that has to be 0.

*$`x^2 + xy + y^2 = 3`$:* here $`A = C`$, so turn by 45°. The squares give $`x^2 + y^2 = u^2 + v^2`$, because turning changes no distance. And you know $`xy`$ from above:

```math
\begin{aligned}
u^2 + v^2 + \frac{u^2 - v^2}{2} &= 3 \\
\frac{3u^2}{2} + \frac{v^2}{2} &= 3 \\
\frac{u^2}{2} + \frac{v^2}{6} &= 1
\end{aligned}
```

An ellipse that goes $`\sqrt{2}`$ along the u-axis and $`\sqrt{6}`$ along the v-axis:

```graph
alt: The ellipse x squared plus xy plus y squared equals 3. A slider turns the dashed axes u and v from 0 to 90 degrees. At 45 degrees, they are the axes of the ellipse, and the number in front of uv is 0.
title: Turn the axes
size: equal
x: -4..4
y: -3..3
xstep: 1
ystep: 1
slider w = 20 (0..90 step 5)
curve ((sqrt(2)*cos(t) - sqrt(6)*sin(t))/sqrt(2), (sqrt(2)*cos(t) + sqrt(6)*sin(t))/sqrt(2)) for t in 0..2pi
dashed segment (-3*cos(w°), -3*sin(w°)) (3*cos(w°), 3*sin(w°)) "u"
dashed segment (3*sin(w°), -3*cos(w°)) (-3*sin(w°), 3*cos(w°)) "v"
show "in front of uv" = cos(2*w*pi/180)
```

> [!TIP]
> By hand, that's fine for 45°. For other angles, let the math tools do it: [`conic(5x^2 + 4x*y + 8y^2 = 36)`](/math#conic%285x^2%20+%204x*y%20+%208y^2%20=%2036%29) finds the angle, the new equation and all parts.

## Looking back at the unit

You started with a flashlight and a wall. Here's what came out of it:

| Curve | What stays the same | Where you find it |
|---|---|---|
| circle | the distance from one point | wheels, ripples |
| ellipse | the sum of two distances | orbits, whispering galleries |
| parabola | the distance from a point and a line | dishes, throws, bridges |
| hyperbola | the difference of two distances | navigation, fast comets |

And one equation of degree 2 holds them all.

## Practice

Problems 1 to 4: which kind of curve is it?

1. $`xy = 5`$
2. $`x^2 + 4xy + 4y^2 - 3x = 0`$
3. $`3x^2 - 2xy + 2y^2 = 8`$
4. $`x^2 + 5xy + 2y^2 = 1`$
5. How far are the vertices of $`xy = 8`$ from the center?
6. By how many degrees do you turn the axes for $`2x^2 + 3xy + 2y^2 = 7`$, from 0° to 90°?
7. What's $`xy = 3`$ in terms of $`u`$ and $`v`$, after a turn by 45°?
8. How long is the long axis of $`x^2 + xy + y^2 = 3`$, exactly?
9. What's $`\tan 2\theta`$ for $`4x^2 + 6xy - 4y^2 = 5`$?

:::solution Answers
1. A hyperbola, because $`1 - 0`$ is positive.
2. A parabola, because $`16 - 16 = 0`$.
3. An ellipse, because $`4 - 24 = -20`$.
4. A hyperbola, because $`25 - 8 = 17`$.
5. $`4`$, because it's $`\frac{u^2}{16} - \frac{v^2}{16} = 1`$.
6. $`45^\circ`$, because $`A = C`$.
7. $`\frac{u^2}{6} - \frac{v^2}{6} = 1`$
8. $`2\sqrt{6}`$
9. $`\frac{3}{4}`$, from $`\frac{6}{8}`$.
:::

## Self-check

> [!CHECK]
> - What does a term with $`xy`$ tell you?
> - Which number tells you the kind of curve, even if it's turned?
> - Why is $`y = \frac{1}{x}`$ a conic section?

## Checkpoint

That's the whole family. You've finished unit 1. Play the [Conic Sections](/decks/conic-sections) deck, where you type the answers, and [Endless conic sections](/decks/generate:conics) for new curves on every run.
