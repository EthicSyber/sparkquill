---
title: "AL27: Half of the plane"
group: "Unit 3: Inequalities"
summary: An inequality with two letters is true on one side of a line. Draw the line, test one point, and shade.
---
## What you'll learn

- what the solutions of an inequality with x and y look like
- when the edge belongs to them
- how to find the right side with one test

## One line cuts the plane in two

The equation $`y = x + 1`$ is a line. On the line, $`y`$ is **equal** to $`x + 1`$. So everywhere else it's either more or less, and that's how it splits the plane:

- **above** the line, $`y > x + 1`$
- **below** the line, $`y < x + 1`$

Take $`x = 2`$. The line is at height 3 there. The point $`(2, 4)`$ is higher, and $`4 > 2 + 1`$ is true. Every point above it is a solution too, and it's the same for every other $`x`$.

```graph
alt: The dashed line y = x + 1. Everything above the line is shaded.
title: y > x + 1
x: -5..5
y: -5..5
y > x + 1
point (2, 4) "(2, 4)"
```

The solutions are points now, not numbers, and together they fill **half of the plane**.

## Dashed or solid

The edge is what the ends were on the number line:

- $`<`$ and $`>`$: the points on the line don't count. Draw it **dashed**.
- $`\le`$ and $`\ge`$: they count. Draw it **solid**.

```graph
alt: The solid line y = -2x + 3. Everything below the line is shaded.
title: y <= -2x + 3
x: -5..5
y: -5..5
y <= -2x + 3
```

## Get y alone, then look at the sign

When $`y`$ is alone on the left, the sign tells you the side: $`>`$ is above, $`<`$ is below. To get there, use what you know from [AL23](/tracks/algebra/al23-when-the-sign-turns-around):

```math
\begin{aligned}
2x - 3y &\le 6 && \text{subtract } 2x \text{ from both sides} \\
-3y &\le -2x + 6 && \text{divide both sides by } -3 \text{, turn the sign} \\
y &\ge \frac{2}{3}x - 2
\end{aligned}
```

So the line has the slope $`\frac{2}{3}`$ and the intercept $`-2`$, it's solid, and the solutions are **above** it, although the inequality started with $`\le`$.

## Or test one point

There's a second way that needs no solving for $`y`$. All the points on one side behave the same, so testing **one** of them is enough. The easiest is $`(0, 0)`$, as long as it isn't on the line.

For $`2x - 3y \le 6`$: $`2 \cdot 0 - 3 \cdot 0 = 0`$, and $`0 \le 6`$ is true. So the side with $`(0, 0)`$ is the right one. Move the point and watch the number: it's 6 on the line, and it only passes 6 when you cross it.

```graph
alt: The solid line 2x - 3y = 6 with the part above it shaded, and a point to move. Below the graph stands the value of 2x - 3y at the point.
title: 2x - 3y <= 6
x: -6..6
y: -5..5
y >= 2x/3 - 2
drag A = (0, 0) step 0.5
show "2x - 3y at A" = 2*A_x - 3*A_y
```

> [!PITFALL]
> Don't decide by the sign while $`y`$ isn't alone. "It says $`\le`$, so it's below" is right only when $`y`$ is alone, with nothing negative in front.

## Lines without y or without x

$`x > 2`$ in the plane is everything to the **right** of an upright line, whatever $`y`$ is. $`y \le 1`$ is everything on or below a flat line.

```graph
alt: The dashed upright line x = 2. Everything to the right of it is shaded.
title: x > 2
x: -5..5
y: -5..5
x > 2
```

It depends on the question whether $`x > 2`$ means a piece of the number line or half of the plane. With one unknown it's the first, with two it's the second.

## Practice

1. Is $`(1, 5)`$ a solution of $`y > 3x + 1`$?
2. Is $`(2, 7)`$ a solution of $`y > 3x + 1`$?
3. Is $`(-1, 2)`$ a solution of $`4x + 3y \le 2`$?
4. Dashed or solid, above or below: $`y < 5x - 2`$?
5. Dashed or solid, above or below: $`x + y \ge 4`$?
6. Dashed or solid, above or below: $`6x - 2y > 8`$?
7. Solve for $`y`$: $`3x + y < 7`$
8. Solve for $`y`$: $`x - 4y \ge 12`$
9. Solve for $`y`$: $`-5x + 2y \le 10`$
10. Is $`(0, 0)`$ on the shaded side of $`7x - 2y > 3`$?

:::solution Answers
1. Yes. $`3 \cdot 1 + 1 = 4`$, and 5 is more than 4.
2. No. $`3 \cdot 2 + 1 = 7`$: the point is on the line, and the line doesn't count.
3. Yes. $`4 \cdot (-1) + 3 \cdot 2 = 2`$: it's on the line, and here the line counts.
4. Dashed, below.
5. Solid, above, because $`y \ge -x + 4`$.
6. Dashed, below, because $`y < 3x - 4`$. The sign turned.
7. $`y < -3x + 7`$
8. $`y \le \frac{1}{4}x - 3`$. You divide by $`-4`$, so the sign turns.
9. $`y \le \frac{5}{2}x + 5`$
10. No. It would say $`0 > 3`$.
:::

## Self-check

> [!CHECK]
> - Why is one test point enough for a whole side?
> - When can't you use $`(0, 0)`$ as the test point?
> - What do a dashed edge and a hollow end have in common?

## Checkpoint

You can draw everything one inequality allows. Next: [AL28](/tracks/algebra/al28-systems-of-inequalities), where several of them have to be true at once.
