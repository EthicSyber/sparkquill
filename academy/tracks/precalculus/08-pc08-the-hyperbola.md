---
title: "PC8: The hyperbola"
group: "Unit 1: Conic sections"
summary: A minus instead of a plus, and the curve runs off to infinity, along two lines.
---
## What you'll learn

- what stays the same along a hyperbola
- how to read off its vertices, foci and asymptotes
- how to draw one with the help of a box

## The difference stays the same

For an ellipse, you **add** the distances from two foci. For a hyperbola, you **subtract** them:

```graph
alt: A hyperbola with two branches and the foci F and G at (-5, 0) and (5, 0). A slider moves the point P along the right branch. The distances from P to both foci are shown, and their difference is always 8.
title: The difference is always 8
size: equal
x: -10..10
y: -6..6
xstep: 1
ystep: 1
slider s = 0.7 (-1.5..1.5 step 0.1)
curve (4/cos(t), 3*tan(t)) for t in -1.2..1.2
curve (-4/cos(t), 3*tan(t)) for t in -1.2..1.2
point F = (-5, 0)
point G = (5, 0)
point P = (2*(2.71828^s + 2.71828^(-s)), 1.5*(2.71828^s - 2.71828^(-s)))
segment F P
segment G P
show "to F" = dist(F, P)
show "to G" = dist(G, P)
show "difference" = dist(F, P) - dist(G, P)
```

> **A hyperbola is made of all points whose distances from two foci have the same difference.** Nearer to one focus gives one branch, and nearer to the other gives the second.

## The equation

It's the equation of an ellipse with a minus:

```math
\frac{x^2}{a^2} - \frac{y^2}{b^2} = 1
```

Put in $`y = 0`$, and you get $`x = a`$ or $`x = -a`$. These are the two **vertices**. Put in $`x = 0`$, and you'd need $`y^2 = -b^2`$. That's impossible, so the curve never meets the y-axis. There's a gap between the branches.

If the minus is at $`x^2`$, the branches open up and down:

```math
\frac{y^2}{a^2} - \frac{x^2}{b^2} = 1
```

> **The letter with the plus tells you the direction, and** $`a^2`$ **is the number below it.** It doesn't have to be the larger one.

## The foci

This time the foci lie outside the vertices, so $`c`$ is larger than $`a`$, and the minus becomes a plus:

```math
c^2 = a^2 + b^2
```

*For $`\frac{x^2}{16} - \frac{y^2}{9} = 1`$, $`c`$ is $`\sqrt{16 + 9} = 5`$. The foci are $`(5, 0)`$ and $`(-5, 0)`$.* That's the drawing above.

> [!PITFALL]
> For an ellipse it's $`a^2 - b^2`$, and for a hyperbola $`a^2 + b^2`$. The signs are exactly opposite to the ones in the equations. Remember where the foci are: inside the vertices or outside.

## Two lines it never reaches

Solve for $`y`$, far to the right:

```math
y = \frac{b}{a}\sqrt{x^2 - a^2}
```

If $`x`$ is large, the $`a^2`$ hardly matters, and the root is nearly $`x`$. For $`x = 1000`$ and $`a = 4`$, it's 999.992. So the curve gets closer and closer to two lines, its **asymptotes** ([AT33](/tracks/algebra-2/at33-far-out)):

```math
y = \frac{b}{a}x \qquad y = -\frac{b}{a}x
```

If the branches open up and down, $`y`$ is above, so the slope is $`\frac{a}{b}`$. In both cases, it's the root of the number below $`y^2`$ divided by the root of the number below $`x^2`$.

## Draw it with a box

Draw a box that goes $`a`$ to the sides and $`b`$ up and down. Its diagonals are the asymptotes. The branches start at the middle of two sides and bend toward the diagonals:

```graph
alt: The hyperbola x squared over a squared minus y squared over b squared equals 1, with a dashed box from -a to a and from -b to b. The diagonals of the box are the asymptotes. Two sliders change a and b.
title: The box and its diagonals
size: equal
x: -9..9
y: -6..6
xstep: 1
ystep: 1
slider a = 3 (1..5 step 0.5)
slider b = 2 (1..4 step 0.5)
curve (a/cos(t), b*tan(t)) for t in -1.4..1.4
curve (-a/cos(t), b*tan(t)) for t in -1.4..1.4
dashed segment (-a, b) (a, b)
dashed segment (a, b) (a, -b)
dashed segment (a, -b) (-a, -b)
dashed segment (-a, -b) (-a, b)
dashed line (-a, -b) (a, b)
dashed line (-a, b) (a, -b)
show "slope of the asymptotes" = b/a
```

## Practice

1. What's the vertex with positive $`x`$ of $`\frac{x^2}{36} - \frac{y^2}{64} = 1`$?
2. What's the focus with positive $`x`$ of $`\frac{x^2}{36} - \frac{y^2}{64} = 1`$?
3. What's the slope of the rising asymptote of $`\frac{x^2}{36} - \frac{y^2}{64} = 1`$?
4. What's the focus with positive $`y`$ of $`\frac{y^2}{144} - \frac{x^2}{25} = 1`$?
5. What's the slope of the rising asymptote of $`\frac{y^2}{4} - \frac{x^2}{25} = 1`$?
6. What's the standard form of $`9x^2 - 4y^2 = 36`$?
7. How far apart are the two vertices of $`y^2 - 4x^2 = 16`$?
8. A hyperbola has the vertices $`(3, 0)`$ and $`(-3, 0)`$ and the foci $`(5, 0)`$ and $`(-5, 0)`$. What's its equation?
9. By how much do the distances from a point on $`\frac{x^2}{49} - \frac{y^2}{15} = 1`$ to the two foci differ?

:::solution Answers
1. $`(6, 0)`$
2. $`(10, 0)`$, from $`\sqrt{36 + 64}`$.
3. $`\frac{4}{3}`$, from $`\frac{8}{6}`$.
4. $`(0, 13)`$, from $`\sqrt{144 + 25}`$. It opens up and down.
5. $`\frac{2}{5}`$
6. $`\frac{x^2}{4} - \frac{y^2}{9} = 1`$
7. $`8`$, because it's $`\frac{y^2}{16} - \frac{x^2}{4} = 1`$, and $`2a`$ is $`2 \cdot 4`$.
8. $`\frac{x^2}{9} - \frac{y^2}{16} = 1`$, because $`25 - 9 = 16`$.
9. $`14`$. At a vertex, you can see it: the difference is $`2a`$.
:::

## Self-check

> [!CHECK]
> - How do you see in which direction the branches open?
> - Why is $`c`$ larger than $`a`$ here?
> - What do you need the box for?

## Checkpoint

A curve of equal differences finds ships, phones and thunderstorms: [PC9](/tracks/precalculus/pc09-who-heard-it-first).
