---
title: "TR45: Above the line"
group: "Unit 4: Inverse functions and equations"
summary: An inequality with a wave has whole stretches as its solution. The circle shows you where they begin and end.
---
## What you'll learn

- how to solve $`\sin x > c`$ and the like
- how to write stretches that repeat
- what's different about the tangent

## Equation first

*Solve $`\sin x > \frac{1}{2}`$ for $`0 \le x < 2\pi`$.* Draw the wave and the level line:

```graph
alt: The graph of the sine from 0 to 2 pi with a level dashed line at the height c. Points mark where they meet. Between the two points, a stretch of the axis is marked. It shows where the wave is above the line. With c at one half, it runs from pi over 6 to 5 pi over 6.
title: Where is the sine above c?
x: -0.3..6.6
y: -1.6..1.6
xstep: pi/2
ystep: 1
slider c = 0.5 (0..0.9 step 0.1)
y = sin(x) for 0..6.2832
dashed line (0, c) (1, c)
point (asin(c), c)
point (pi - asin(c), c)
segment (asin(c), 0) (pi - asin(c), 0)
dashed segment (asin(c), 0) (asin(c), c)
dashed segment (pi - asin(c), 0) (pi - asin(c), c)
```

The wave is above the line **between** the two meetings, $`\frac{\pi}{6}`$ and $`\frac{5\pi}{6}`$. So the solution is a stretch:

```math
\frac{\pi}{6} < x < \frac{5\pi}{6}
```

> **Solve the equation first. Its solutions cut the turn into pieces. In each piece, test one number.**

It's the plan you know from quadratic inequalities, and it always works, because a wave can only change sides where it meets the line.

## All stretches

Without a limit for $`x`$, the stretch comes back in every turn. Add $`2\pi n`$ at **both** ends:

```math
\frac{\pi}{6} + 2\pi n < x < \frac{5\pi}{6} + 2\pi n
```

## A cosine

*Solve $`\cos x \ge \frac{\sqrt{2}}{2}`$.* On the circle, that's the part to the right, from $`-\frac{\pi}{4}`$ up to $`\frac{\pi}{4}`$. The sign $`\ge`$ lets the ends in:

```math
-\frac{\pi}{4} + 2\pi n \le x \le \frac{\pi}{4} + 2\pi n
```

If the task asks for $`0 \le x < 2\pi`$, that one piece runs over the start and falls into two: $`0 \le x \le \frac{\pi}{4}`$ or $`\frac{7\pi}{4} \le x < 2\pi`$.

> [!PITFALL]
> Always go to the right, from the smaller angle to the larger one. "From $`\frac{7\pi}{4}`$ to $`\frac{\pi}{4}`$" is no stretch. Write $`-\frac{\pi}{4}`$ for the start, or split it.

## A tangent

*Solve $`\tan x < 1`$.* The tangent repeats after $`\pi`$, and in every branch it comes up from the asymptote. So the stretch starts **at the asymptote**, which never belongs to it:

```math
-\frac{\pi}{2} + \pi n < x < \frac{\pi}{4} + \pi n
```

## Always or never

- $`\sin x < 2`$ is true for all real numbers.
- $`\cos x > 1`$ is never true.
- $`\sin x \ge 1`$ is true only at single places: $`x = \frac{\pi}{2} + 2\pi n`$.

> [!TIP]
> `solve(2sin(x) > 1, 0 <= x < 2pi)` in the [math tools](/math#solve%282sin%28x%29%20%3E%201,%200%20%3C=%20x%20%3C%202pi%29) shows the steps. Leave out the stretch, and you get the answer with $`n`$.

## Practice

1. Solve $`\sin x > \frac{\sqrt{2}}{2}`$ for $`0 \le x < 2\pi`$.
2. Solve $`\sin x < 0`$ for $`0 \le x < 2\pi`$.
3. Solve $`\cos x < \frac{1}{2}`$ for $`0 \le x < 2\pi`$.
4. Solve $`2\cos x + 1 \le 0`$ for $`0 \le x < 2\pi`$.
5. Solve $`\sin x < \frac{1}{2}`$ for $`0 \le x < 2\pi`$.
6. Find all solutions of $`\cos x > 0`$.
7. Find all solutions of $`\tan x > 0`$.
8. Find all solutions of $`\sin x \ge \frac{\sqrt{3}}{2}`$.
9. Solve $`\sin 2x > 0`$ for $`0 \le x < 2\pi`$.

:::solution Answers
1. $`\frac{\pi}{4} < x < \frac{3\pi}{4}`$
2. $`\pi < x < 2\pi`$
3. $`\frac{\pi}{3} < x < \frac{5\pi}{3}`$
4. $`\frac{2\pi}{3} \le x \le \frac{4\pi}{3}`$
5. $`0 \le x < \frac{\pi}{6}`$ or $`\frac{5\pi}{6} < x < 2\pi`$
6. $`-\frac{\pi}{2} + 2\pi n < x < \frac{\pi}{2} + 2\pi n`$
7. $`\pi n < x < \frac{\pi}{2} + \pi n`$
8. $`\frac{\pi}{3} + 2\pi n \le x \le \frac{2\pi}{3} + 2\pi n`$
9. $`0 < x < \frac{\pi}{2}`$ or $`\pi < x < \frac{3\pi}{2}`$
:::

## Self-check

> [!CHECK]
> - What do you solve first?
> - Where does $`+ 2\pi n`$ belong in a stretch?
> - Where can a stretch for the tangent begin?

## Checkpoint

Now all of it together, with a harbor, a wheel and a long day: [TR46](/tracks/trigonometry/tr46-when-is-it-deep-enough).
