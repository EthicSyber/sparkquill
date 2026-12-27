---
title: "PC9: Who heard it first?"
group: "Unit 1: Conic sections"
summary: Two people hear the same bang at different times. That puts it on a hyperbola.
---
## What you'll learn

- how to work with a hyperbola that isn't at the origin
- how a difference in time finds a place
- what the eccentricity of a hyperbola says

## Slide it

The rule is the same as for all curves: $`x - h`$ and $`y - k`$. *Which hyperbola is $`4x^2 - y^2 - 24x - 4y + 16 = 0`$?*

```math
\begin{aligned}
4(x^2 - 6x) - (y^2 + 4y) &= -16 \\
4(x - 3)^2 - 36 - (y + 2)^2 + 4 &= -16 \\
4(x - 3)^2 - (y + 2)^2 &= 16 \\
\frac{(x - 3)^2}{4} - \frac{(y + 2)^2}{16} &= 1
\end{aligned}
```

The center is $`(3, -2)`$, with $`a = 2`$ and $`b = 4`$. The vertices are $`(1, -2)`$ and $`(5, -2)`$. The asymptotes go through the center with the slopes 2 and -2:

```math
y + 2 = 2(x - 3) \qquad y + 2 = -2(x - 3)
```

> [!PITFALL]
> The minus in front of the second bracket counts for everything in it. Completing the square with 4 inside takes away 4, so you have to add it again.

## A bang in the night

Anna and Ben live 1,000 m apart. Both hear a bang, but Anna hears it 2 seconds earlier. Sound travels 340 m in a second. So the bang was $`2 \cdot 340 = 680`$ m nearer to Anna than to Ben.

All places with this difference lie on one branch of a hyperbola, with Anna and Ben in the foci:

- The difference is $`2a = 680`$, so $`a = 340`$.
- The foci are $`2c = 1000`$ apart, so $`c = 500`$.
- $`b^2 = c^2 - a^2 = 250000 - 115600 = 134400`$.

```math
\frac{x^2}{115600} - \frac{y^2}{134400} = 1
```

They know the curve, but not the place on it. A third person gives a second hyperbola, and the bang was where the two curves cross:

```graph
alt: Three people A, B and C hear a bang at P. One branch of a hyperbola belongs to A and B, and one branch of another one to A and C. Both go through P. A slider moves P sideways, and both curves follow.
title: Drag the bang
size: equal
x: -9..9
y: -6..9
xstep: 1
ystep: 1
point A = (-5, 0)
point B = (5, 0)
point C = (-5, 8)
drag P = (-3, 2) step 0.5
hollow point (0, 0)
segment A P
segment B P
segment C P
curve ((dist(A, P) - dist(B, P))/2/cos(t), sqrt(abs(25 - (dist(A, P) - dist(B, P))^2/4))*tan(t)) for t in -1.4..1.4
dashed curve (-5 + sqrt(abs(16 - (dist(A, P) - dist(C, P))^2/4))*tan(t), 4 + (dist(A, P) - dist(C, P))/2/cos(t)) for t in -1.4..1.4
show "nearer to A than to B by" = dist(B, P) - dist(A, P)
show "nearer to A than to C by" = dist(C, P) - dist(A, P)
```

Ships found their way like this for decades: radio stations sent signals at the same moment, and the differences put the ship on two hyperbolas. Satellite navigation is built on the same idea, in space instead of the plane.

> [!NOTE]
> If both hear it at the same time, the difference is 0. Then the place lies on the perpendicular bisector between them. That's the line in the middle, where the two branches would meet.

## The eccentricity

It's the same fraction as before, $`e = \frac{c}{a}`$. Because $`c`$ is larger than $`a`$, a hyperbola always has $`e > 1`$. Close to 1, the branches are narrow. The larger $`e`$, the flatter they open.

*For $`\frac{x^2}{16} - \frac{y^2}{9} = 1`$, it's $`e = \frac{5}{4}`$.*

Some comets come only once. They're so fast that the sun can't hold them, and their orbit is one branch of a hyperbola. In 2017, an object from another star came by, with an eccentricity of about 1.2.

## Practice

1. What's the center of $`\frac{(y - 5)^2}{9} - \frac{(x + 1)^2}{4} = 1`$?
2. What's the higher vertex of $`\frac{(y - 5)^2}{9} - \frac{(x + 1)^2}{4} = 1`$?
3. What's the standard form of $`x^2 - y^2 - 4x + 6y = 9`$?
4. What's the focus further to the right of $`\frac{(x - 2)^2}{9} - \frac{(y - 1)^2}{16} = 1`$?
5. What's the eccentricity of $`\frac{x^2}{144} - \frac{y^2}{25} = 1`$?
6. Two stations hear a signal at different times. The difference of the distances is 600 m. What's $`a`$ for the hyperbola, in meters?
7. The stations of problem 6 are 1,000 m apart. What's $`b`$, in meters?
8. You hear thunder 3 seconds earlier than a friend. By how many meters is the lightning nearer to you? Sound travels 340 m in a second.
9. Two microphones are 10 m apart. A clap is 6 m nearer to one of them. What's the equation of the hyperbola, with the microphones on the x-axis and the origin halfway?

:::solution Answers
1. $`(-1, 5)`$
2. $`(-1, 8)`$. It opens up and down, and $`a = 3`$.
3. $`\frac{(x - 2)^2}{4} - \frac{(y - 3)^2}{4} = 1`$, because $`9 + 4 - 9 = 4`$.
4. $`(7, 1)`$, because $`c = 5`$.
5. $`\frac{13}{12}`$
6. $`300`$
7. $`400`$, from $`\sqrt{500^2 - 300^2}`$.
8. $`1020`$
9. $`\frac{x^2}{9} - \frac{y^2}{16} = 1`$, because $`a = 3`$ and $`c = 5`$.
:::

## Self-check

> [!CHECK]
> - Why does one difference in time not give you a single place?
> - Which branch is the right one?
> - Why is the eccentricity of a hyperbola never less than 1?

## Checkpoint

You know all four curves. Now meet them without their names: [PC10](/tracks/precalculus/pc10-which-curve-is-it).
