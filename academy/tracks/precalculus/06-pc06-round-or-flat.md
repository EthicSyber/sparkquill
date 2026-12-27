---
title: "PC6: Round or flat"
group: "Unit 1: Conic sections"
summary: One number between 0 and 1 says how flat an ellipse is.
---
## What you'll learn

- how to find the foci of an ellipse that stands upright
- what the eccentricity says
- how to work with an ellipse that isn't at the origin

## Lying or standing

In $`\frac{x^2}{9} + \frac{y^2}{25} = 1`$, the larger number is below $`y^2`$. So this ellipse is higher than it is wide, and its long axis is upright. The foci always lie on the **long** axis:

```math
c = \sqrt{25 - 9} = 4
```

They're at $`(0, 4)`$ and $`(0, -4)`$.

> $`a^2`$ **is always the larger number, and the letter above it tells you where the long axis and the foci are.**

## The eccentricity

How flat is an ellipse? It isn't a question of size. What counts is how far the foci are from the center, compared with the vertices:

```math
e = \frac{c}{a}
```

This is the **eccentricity**. It's between 0 and 1, because $`c`$ is smaller than $`a`$. Pull the pins apart, and see what happens:

```graph
alt: An ellipse with the long axis 10 and the foci F and G. A slider changes the eccentricity from 0 to 0.98. At 0, both foci are in the center and the curve is a circle. Near 1, the foci are almost at the ends and the curve is flat.
title: The same length, more and more flat
size: equal
x: -7..7
y: -5.5..5.5
xstep: 1
ystep: 1
slider c = 0.6 (0..0.98 step 0.02)
curve (5*cos(t), 5*sqrt(1 - c^2)*sin(t)) for t in 0..2pi
point F = (-5*c, 0)
point G = (5*c, 0)
show "eccentricity" = c
show "short axis" = 10*sqrt(1 - c^2)
```

At $`e = 0`$, both foci are in the center, and it's a circle. Up to about 0.3, you can hardly see a difference. Only close to 1 does it get really flat.

*For $`\frac{x^2}{169} + \frac{y^2}{144} = 1`$, $`c`$ is $`\sqrt{169 - 144} = 5`$, so $`e = \frac{5}{13}`$.*

> [!NOTE]
> This $`e`$ has nothing to do with the number $`e \approx 2.718`$ from algebra 2. It's only the same letter.

## Anywhere in the plane

Slide the center to $`(h, k)`$, and everything else comes along:

```math
\frac{(x - h)^2}{a^2} + \frac{(y - k)^2}{b^2} = 1
```

*What's $`4x^2 + 9y^2 - 16x + 18y = 11`$?* Complete both squares. This time there are numbers in front, so put them outside the brackets first:

```math
\begin{aligned}
4(x^2 - 4x) + 9(y^2 + 2y) &= 11 \\
4(x - 2)^2 - 16 + 9(y + 1)^2 - 9 &= 11 \\
4(x - 2)^2 + 9(y + 1)^2 &= 36 \\
\frac{(x - 2)^2}{9} + \frac{(y + 1)^2}{4} &= 1
\end{aligned}
```

The center is $`(2, -1)`$, with $`a = 3`$ and $`b = 2`$. The vertices are 3 to the left and to the right of the center: $`(-1, -1)`$ and $`(5, -1)`$.

> [!PITFALL]
> Inside the bracket, you complete with 4. But there's a 4 in front of the bracket, so it's really $`4 \cdot 4 = 16`$.

## How large is its area?

A circle with the radius 1 has the area $`\pi`$. Stretch it $`a`$ times to the sides and $`b`$ times up, and the area grows by both:

```math
A = \pi ab
```

For $`a = b`$, it's the area of a circle. The way **around** an ellipse is a different story. There's no formula for it with roots and fractions, and it takes calculus to find it.

## Practice

1. What's the eccentricity of $`\frac{x^2}{25} + \frac{y^2}{16} = 1`$?
2. How far are the foci of $`\frac{x^2}{64} + \frac{y^2}{289} = 1`$ from the center?
3. What's the center of $`\frac{(x + 3)^2}{4} + \frac{(y - 6)^2}{9} = 1`$?
4. An ellipse has the long axis 20 and the eccentricity 0.6. How far are the foci from the center?
5. An ellipse has the long axis 20 and the eccentricity 0.6. How long is its short axis?
6. What's the standard form of $`x^2 + 4y^2 - 6x + 8y + 9 = 0`$?
7. What's the area of $`\frac{x^2}{36} + \frac{y^2}{4} = 1`$?
8. Which one is flatter: $`\frac{x^2}{4} + y^2 = 1`$ or $`\frac{x^2}{100} + \frac{y^2}{64} = 1`$?
9. An ellipse has the foci $`(1, 2)`$ and $`(7, 2)`$ and the long axis 10. What's its equation?

:::solution Answers
1. $`\frac{3}{5}`$
2. $`15`$, from $`\sqrt{289 - 64}`$. They're on the y-axis.
3. $`(-3, 6)`$
4. $`6`$, because $`a = 10`$ and $`c = 0.6 \cdot 10`$.
5. $`16`$, because $`b = \sqrt{100 - 36} = 8`$.
6. $`\frac{(x - 3)^2}{4} + (y + 1)^2 = 1`$
7. $`12\pi`$, from $`\pi \cdot 6 \cdot 2`$.
8. The first one. Its eccentricity is $`\frac{\sqrt{3}}{2} \approx 0.87`$, and the other one has $`\frac{6}{10}`$.
9. $`\frac{(x - 4)^2}{25} + \frac{(y - 2)^2}{16} = 1`$. The center is halfway, and $`c = 3`$.
:::

## Self-check

> [!CHECK]
> - How do you see whether an ellipse lies or stands?
> - What does the eccentricity 0 mean?
> - Why do you multiply by the number in front when you complete a square in a bracket?

## Checkpoint

The most famous ellipse of all takes a year to go around: [PC7](/tracks/precalculus/pc07-planets-and-whispers).
