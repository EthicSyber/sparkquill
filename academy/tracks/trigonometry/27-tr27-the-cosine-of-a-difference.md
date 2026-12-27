---
title: "TR27: The cosine of a difference"
group: "Unit 3: Identities"
summary: One picture with two points, and you have the formula from which all the others follow.
---
## What you'll learn

- why $`\cos(a - b)`$ isn't $`\cos a - \cos b`$
- the right formula, and its proof
- the exact cosine of 15°

## Not what you'd hope

It would be nice if you could pull the cosine into the brackets. But try 90° and 60°:

```math
\cos(90^\circ - 60^\circ) = \frac{\sqrt{3}}{2} \qquad \cos 90^\circ - \cos 60^\circ = -\frac{1}{2}
```

A cosine is no factor. It's a function, and the brackets hold what goes in.

## Two ways to measure a distance

Take two points on the unit circle, $`P`$ at the angle $`a`$ and $`Q`$ at the angle $`b`$. Now turn the picture back by $`b`$. $`Q`$ moves to $`(1, 0)`$, and $`P`$ moves to the angle $`a - b`$. A turn doesn't change distances:

```graph
alt: A unit circle with the points P at the angle a and Q at the angle b, joined by a segment. A second, dashed segment joins the same two points after a turn back by b, from (1, 0) to the point at a minus b. Two sliders move a and b, and both lengths are shown and always equal.
title: The same distance twice
size: equal
x: -2..2
y: -1.4..1.4
xstep: 1
ystep: 1
slider a = 130 (0..360 step 5)
slider b = 50 (0..360 step 5)
circle (0, 0) 1
point P = (cos(a°), sin(a°))
point Q = (cos(b°), sin(b°))
point R = (cos((a - b)°), sin((a - b)°))
point S = (1, 0)
segment P Q
dashed segment R S
show "From P to Q" = dist(P, Q)
show "After the turn" = dist(R, S)
```

Calculate the square of that distance in both pictures, with Pythagoras. In the first one:

```math
\begin{aligned}
d^2 &= (\cos a - \cos b)^2 + (\sin a - \sin b)^2 && \text{across and up} \\
(\cos a - \cos b)^2 &= \cos^2 a - 2\cos a \cos b + \cos^2 b && \text{the first square} \\
(\sin a - \sin b)^2 &= \sin^2 a - 2\sin a \sin b + \sin^2 b && \text{the second one} \\
d^2 &= 2 - 2(\cos a \cos b + \sin a \sin b) && \text{Pythagoras, twice}
\end{aligned}
```

And after the turn, from $`(1, 0)`$ to the point at $`a - b`$:

```math
\begin{aligned}
d^2 &= (\cos(a - b) - 1)^2 + \sin^2(a - b) && \text{across and up} \\
&= 2 - 2\cos(a - b) && \text{Pythagoras again}
\end{aligned}
```

Both are the same distance. Compare them, and you're done:

```math
\cos(a - b) = \cos a \cos b + \sin a \sin b
```

In words: cosine times cosine, **plus** sine times sine. The sign is the opposite of the one in the brackets.

## A new exact value

*What is $`\cos 15^\circ`$?* You know $`45^\circ - 30^\circ = 15^\circ`$, and all four values:

```math
\begin{aligned}
\cos 15^\circ &= \cos 45^\circ \cos 30^\circ + \sin 45^\circ \sin 30^\circ && \text{the formula} \\
&= \frac{\sqrt{2}}{2} \cdot \frac{\sqrt{3}}{2} + \frac{\sqrt{2}}{2} \cdot \frac{1}{2} && \text{the values} \\
&= \frac{\sqrt{6} + \sqrt{2}}{4} \approx 0.966 && \text{one denominator}
\end{aligned}
```

## Old friends

The formula contains things you know. Put $`a = 90^\circ`$ in:

```math
\cos(90^\circ - b) = 0 \cdot \cos b + 1 \cdot \sin b = \sin b
```

And with $`a = b`$, it says that $`\cos 0 = \cos^2 a + \sin^2 a`$. That's Pythagoras.

## Practice

1. Which formula is right for $`\cos(x - y)`$? Write it with sines and cosines of $`x`$ and $`y`$.
2. What is $`\cos 60^\circ \cos 30^\circ + \sin 60^\circ \sin 30^\circ`$?
3. What is $`\cos 80^\circ \cos 20^\circ + \sin 80^\circ \sin 20^\circ`$?
4. What is $`\cos 75^\circ \cos 75^\circ + \sin 75^\circ \sin 75^\circ`$?
5. What is $`\cos 105^\circ`$? Use $`135^\circ - 30^\circ`$.
6. Write $`\cos(x - \pi)`$ without a difference inside.
7. Write $`\cos\left(x - \frac{\pi}{3}\right)`$ with $`\cos x`$ and $`\sin x`$.
8. $`\cos a = \frac{3}{5}`$ and $`\cos b = \frac{12}{13}`$, both in the first quadrant. What is $`\cos(a - b)`$?

:::solution Answers
1. $`\cos x \cos y + \sin x \sin y`$
2. $`\frac{\sqrt{3}}{2}`$, because it's $`\cos 30^\circ`$.
3. $`\frac{1}{2}`$, because it's $`\cos 60^\circ`$.
4. $`1`$, because it's $`\cos 0^\circ`$.
5. $`\frac{\sqrt{2} - \sqrt{6}}{4}`$, from $`-\frac{\sqrt{2}}{2} \cdot \frac{\sqrt{3}}{2} + \frac{\sqrt{2}}{2} \cdot \frac{1}{2}`$.
6. $`-\cos x`$, because $`\cos \pi = -1`$ and $`\sin \pi = 0`$.
7. $`\frac{1}{2}\cos x + \frac{\sqrt{3}}{2}\sin x`$
8. $`\frac{56}{65}`$, from $`\frac{3}{5} \cdot \frac{12}{13} + \frac{4}{5} \cdot \frac{5}{13}`$.
:::

## Self-check

> [!CHECK]
> - Which two distances does the proof compare?
> - Which sign stands between the two products?
> - How do you get the exact cosine of 15°?

## Checkpoint

One formula is done. The other three follow in a few lines: [TR28](/tracks/trigonometry/tr28-sums-of-angles).
