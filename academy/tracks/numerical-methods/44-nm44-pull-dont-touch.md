---
title: "NM44: Pull, don't touch"
group: "Unit 3: Curves through points"
summary: Bézier curves follow points that they never reach.
---
## What you'll learn

- how a Bézier curve is built from its points
- what the points in the middle do
- where you see these curves every day

## Drag it

Around 1960, two car makers in France had the same problem: how do you tell a machine the shape of a car door? Pierre Bézier at Renault and Paul de Casteljau at Citroën found the same answer. You describe a curve by a few points that **pull** at it.

```graph
alt: A curve from (0, 0) to (6, 0). Two points B and C can be dragged. The curve starts toward B and arrives from C, but it goes through neither of them.
title: Pull at B and C
x: -1..7
y: -2..6
size: equal
xstep: 1
ystep: 1
drag B = (1, 4) step 0.5
drag C = (5, 4) step 0.5
curve (3(1 - t)^2*t*B_x + 3(1 - t)*t^2*C_x + 6t^3, 3(1 - t)^2*t*B_y + 3(1 - t)*t^2*C_y) for t in 0..1
dashed segment (0, 0) B
dashed segment C (6, 0)
point (0, 0)
point (6, 0)
```

The curve starts at the first point and ends at the last one. The two in between pull it toward them, but it doesn't touch them. Designers love that, because the curve does what the hand expects.

## Weights again

The curve is a mix of its points, as so often in this unit. For each point, there's a weight that depends on the time $`t`$ from 0 to 1. With four points $`A`$, $`B`$, $`C`$ and $`D`$, it's

```math
(1 - t)^3 \cdot A + 3(1 - t)^2 t \cdot B + 3(1 - t)t^2 \cdot C + t^3 \cdot D
```

You use it once for $`x`$ and once for $`y`$, as with every curve that has a clock, see [PC14](/tracks/precalculus/pc14-a-point-on-the-move).

```graph
alt: Four weights from t = 0 to t = 1. The first falls from 1 to 0, the last rises from 0 to 1, and the two in between are hills with their tops at one third and two thirds.
title: Who pulls when?
x: -0.1..1.1
y: -0.1..1.1
xstep: 0.5
ystep: 0.5
y = (1 - x)^3 for x in 0..1
y = 3*x*(1 - x)^2 for x in 0..1
y = 3*x^2*(1 - x) for x in 0..1
y = x^3 for x in 0..1
```

The numbers 1, 3, 3, 1 come from $`(a + b)^3`$. With three points, they're 1, 2, 1, and the weights are $`(1 - t)^2`$, $`2(1 - t)t`$ and $`t^2`$. They always add up to 1, because $`(1 - t) + t = 1`$.

## An example

Take $`(0, 0)`$, $`(1, 2)`$ and $`(3, 0)`$:

```math
x = 2(1 - t)t \cdot 1 + t^2 \cdot 3 = t^2 + 2t
```

```math
y = 2(1 - t)t \cdot 2 = 4t - 4t^2
```

At half time, that's $`\left(\frac{5}{4}, 1\right)`$. The point in the middle has the height 2, but the curve only gets up to 1.

## What you can rely on

- **It starts and ends at its outer points.** At $`t = 0`$, all weights but the first are 0.
- **It starts toward the second point** and arrives from the one before the last. So you see the slopes in your drawing.
- **It never leaves the shape around its points.** All weights are 0 or positive, so it's a true mix. It can't swing up as the polynomials in [NM37](/tracks/numerical-methods/nm37-more-points-more-trouble) do.
- **You can move the points instead of the curve.** Turn or stretch the points, and the curve turns and stretches with them.

The letters that you're reading are made of such curves. TrueType fonts use three points for each piece, and many others use four. The pen tool in drawing programs does, too, and `cubic-bezier(0.25, 0.1, 0.25, 1)` in CSS tells a web page how something should move.

> [!PITFALL]
> $`t`$ isn't the distance. At $`t = \frac{1}{2}`$, you aren't always halfway along the curve.

> [!TIP]
> `bezier([0, 0], [1, 2], [3, 0])` ([try it](/math#bezier%28%5B0%2C%200%5D%2C%20%5B1%2C%202%5D%2C%20%5B3%2C%200%5D%29)) gives you the formulas. Try it with four points, or with points in space.

## Practice

1. A curve has the points $`(2, 1)`$, $`(4, 5)`$ and $`(6, 1)`$. Where is it at $`t = 0`$?
2. Where is it at $`t = \frac{1}{2}`$?
3. Does it go through $`(4, 5)`$?
4. For four points, what's the weight of the second one at $`t = \frac{1}{2}`$? Write a fraction.
5. What do all weights add up to?
6. For three points, what's the weight of the first one at $`t = \frac{1}{4}`$? Write a fraction.
7. A curve has the points $`(0, 0)`$, $`(0, 4)`$, $`(4, 4)`$ and $`(4, 0)`$. How high is it at $`t = \frac{1}{2}`$?
8. A curve has the points $`(1, 1)`$, $`(3, 7)`$ and $`(9, 2)`$. What's its slope at the start?
9. All points of a curve have a height between 2 and 5. Can the curve reach the height 6?

:::solution Answers
1. $`(2, 1)`$. That's the first point.
2. $`(4, 3)`$. $`\frac{1}{4}`$ of both ends and $`\frac{1}{2}`$ of the middle
3. No. It only gets pulled there.
4. $`\frac{3}{8}`$. $`3 \cdot \frac{1}{4} \cdot \frac{1}{2}`$
5. $`1`$.
6. $`\frac{9}{16}`$. $`\left(\frac{3}{4}\right)^2`$
7. $`3`$. $`\left(\frac{3}{8} + \frac{3}{8}\right) \cdot 4`$
8. $`3`$. It starts toward $`(3, 7)`$, so $`\frac{7 - 1}{3 - 1}`$.
9. No. A mix of heights stays between the lowest and the highest one.
:::

## Self-check

> [!CHECK]
> - Which of its points does the curve go through?
> - In which direction does it start?
> - Why can't it swing out of the shape around its points?

## Checkpoint

The formula is fine for paper. A computer that draws a page full of letters needs something even simpler. Paul de Casteljau found it: only lines, one after another. [NM45](/tracks/numerical-methods/nm45-line-after-line).
