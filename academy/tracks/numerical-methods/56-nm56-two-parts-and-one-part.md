---
title: "NM56: Two parts and one part"
group: "Unit 4: Slopes and areas from numbers"
summary: Mix middles and edges, and you get Simpson's rule for free.
---
## What you'll learn

- where the numbers 1, 4, 1 of Simpson's rule come from
- why it's exact for more than parabolas
- how a rule from a wine cellar measures cones and balls

## The right mix

The edges are off by two parts on one side, and the middles by one part on the other side. So take the middles **twice** and the edges once:

```math
S = \frac{2M + T}{3}
```

For $`\frac{1}{x}`$ from 1 to 2 with a single strip, you had $`T = \frac{3}{4}`$ and $`M = \frac{2}{3}`$ in [NM55](/tracks/numerical-methods/nm55-middle-or-edges):

```math
\frac{2 \cdot \frac{2}{3} + \frac{3}{4}}{3} = \frac{25}{36} \approx 0.694444
```

The true area is 0.693147. The error is 0.0013. That's 20 times better than the middle alone, and you had all the numbers already.

## An old friend

Write it out for one strip from $`a`$ to $`b`$ with the middle $`m`$:

```math
S = \frac{b - a}{6} \cdot (f(a) + 4f(m) + f(b))
```

That's Simpson's rule from [CA50](/tracks/calculus/ca50-when-no-formula-helps). There, it came from a parabola through three points. Now it came from two errors that cancel. Both ways lead to the same numbers: 1, 4, 1.

```graph
alt: The curve y = 1/x from 1 to 2 and, dashed, the parabola through its points at 1, 1.5 and 2. They are almost the same.
title: A parabola through the ends and the middle
x: 0.7..2.4
y: 0.2..1.3
xstep: 0.5
ystep: 0.25
y = 1/x for x in 0.85..2.3
dashed curve (t, 1 - 2/3*(t - 1) + 1/3*(t - 1)(t - 1.5)) for t in 0.8..2.35
point (1, 1)
point (1.5, 2/3)
point (2, 0.5)
```

## Better than promised

A parabola through three points should be exact for polynomials up to $`x^2`$. Try $`x^3`$ from 0 to 2:

```math
\frac{2}{6} \cdot (0 + 4 \cdot 1 + 8) = 4
```

The true area is $`\frac{2^4}{4} = 4`$. It's exact, too! The middle is a mirror: around it, $`x^3`$ is too high on one side by as much as it's too low on the other. Only $`x^4`$ is off: the rule says $`\frac{2}{6} \cdot (0 + 4 + 16) = \frac{20}{3}`$, and the true area is $`\frac{32}{5}`$.

So Simpson has the **order 4**. Half the step leaves a sixteenth of the error. With the distance $`h`$ between two heights, the error is about

```math
\frac{(b - a)h^4}{180} f''''
```

where the four strokes stand for the fourth derivative.

## The rule for barrels

Johannes Kepler bought wine for his wedding in 1613, and he didn't trust the way in which the seller measured the barrels. So he wrote a book about it. His rule for the volume of a body with the height $`h`$ needs three areas, at the bottom, in the middle and at the top:

```math
V = \frac{h}{6} \cdot (A_1 + 4A_2 + A_3)
```

Try it on a cone. The tip has the area 0, and in the middle, the radius is half as large, so the area is a quarter of the base $`A`$:

```math
\frac{h}{6} \cdot \left(0 + 4 \cdot \frac{A}{4} + A\right) = \frac{A h}{3}
```

That's exactly the volume of a cone. The rule is also exact for balls, pyramids and cylinders, because their areas never need more than $`x^2`$.

> [!PITFALL]
> In a table with even steps, Simpson needs an **odd** number of heights, because every parabola uses three. The weights are 1, 4, 2, 4, ..., 2, 4, 1.

> [!TIP]
> `exactfor([0, 1, 2], [1/3, 4/3, 1/3], 0, 2)` ([try it](/math#exactfor%28%5B0%2C%201%2C%202%5D%2C%20%5B1%2F3%2C%204%2F3%2C%201%2F3%5D%2C%200%2C%202%29)) tests a rule on one power after the other. Give it the places, the weights and the range.

## Practice

1. $`M = 6`$ and $`T = 9`$. What's $`S`$?
2. The heights at 0, 3 and 6 are 2, 5 and 4. What's the area from 0 to 6?
3. What does Simpson with one strip say for $`x^2`$ from 0 to 3?
4. What does it say for $`x^4`$ from 0 to 1? Write a fraction.
5. The error is 0.008. You halve the step. What's left?
6. The heights 1, 2, 4, 3 and 1 have the step 3. What does Simpson say?
7. A barrel is 6 dm high. Its areas are 10, 16 and 10 dm². What's its volume in dm³?
8. A ball has the radius 3. The area in the middle is $`9\pi`$. By which number do you multiply π in its volume?
9. Up to which degree is Simpson's rule exact?

:::solution Answers
1. $`7`$. $`\frac{12 + 9}{3}`$
2. $`26`$. $`\frac{6}{6} \cdot (2 + 20 + 4)`$
3. $`9`$. $`\frac{3}{6} \cdot (0 + 9 + 9)`$
4. $`\frac{5}{24}`$. $`\frac{1}{6} \cdot \left(0 + \frac{4}{16} + 1\right)`$
5. $`0.0005`$. A sixteenth
6. $`30`$. $`\frac{3}{3} \cdot (1 + 8 + 8 + 12 + 1)`$
7. $`84`$. $`\frac{6}{6} \cdot (10 + 64 + 10)`$
8. $`36`$. $`\frac{6}{6} \cdot (0 + 4 \cdot 9 + 0)`$
9. $`3`$. One more than you'd expect
:::

## Self-check

> [!CHECK]
> - Why do the middles count twice in the mix?
> - Why is Simpson's rule exact for $`x^3`$?
> - Why does the cone come out exactly right?

## Checkpoint

You've mixed twice now, once for slopes and once for areas. Each mix had a better order than the ones before. What stops you from going on and on? [NM57](/tracks/numerical-methods/nm57-halve-mix-repeat).
