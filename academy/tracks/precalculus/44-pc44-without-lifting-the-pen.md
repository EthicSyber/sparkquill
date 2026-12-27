---
title: "PC44: Without lifting the pen"
group: "Unit 4: Limits and rates of change"
summary: A function is continuous where its limit is its value. Everywhere else, it breaks.
---
## What you'll learn

- what continuous means
- the three kinds of breaks
- how to close a gap

## No surprises

The temperature outside can't be 10° now and 20° a moment later without everything in between. The price in the garage can. The temperature is **continuous**, and the price isn't.

> **A function is continuous at $`a`$ if** $`\lim_{x \to a} f(x) = f(a)`$.

That's three things in one line:

1. There's a value $`f(a)`$.
2. There's a limit at $`a`$, the same from both sides.
3. The two are equal.

If it's true on a whole stretch, you can draw the graph there without lifting the pen. Polynomials are continuous everywhere. Fractions, roots, logarithms and the functions of trigonometry are continuous wherever they have a value. That's why you can put the number in.

## Three ways to break


```graph
alt: Three pieces of a graph. At x = -3 one point is missing. At x = 0 the graph jumps from height 1 up to height 3. At x = 3 it shoots up on both sides of a dashed upright line.
title: Hole, jump and wall
x: -6..6
y: -1..8
xstep: 1
ystep: 1
y = 1 + (x + 3)^2/9 for -6..0
hollow point (-3, 1)
hollow point (0, 2)
point (0, 3)
y = 2.8 + 1.8/(x - 3)^2 for 0..2.99
y = 2.8 + 1.8/(x - 3)^2 for 3.01..6
dashed line (3, 0) (3, 1)
text (-3, 0.3) "hole"
text (-1, 3.6) "jump"
text (4.6, 7) "wall"
```

| Break | What happens | Can it be repaired? |
|---|---|---|
| **hole** | There's a limit, but no value, or a wrong one | Yes, with one point |
| **jump** | The two sides go to different numbers | No |
| **wall** | At least one side has no end | No |

$`\frac{x^2 - 4}{x - 2}`$ has a hole at 2. $`\frac{1}{x - 2}`$ has a wall there. Both have a 0 below, so look at the top as well.

## Close a hole

$`\frac{x^2 - 4}{x - 2}`$ goes to 4 at 2. So just decide that its value there is 4, and the new function is continuous. The limit tells you the only number that fits.

## Make the ends meet

*For which $`k`$ is this function continuous?*

```math
\begin{aligned}
f(x) = \begin{cases} x^2 + 1 & \text{for } x \le 2 \\ kx - 3 & \text{for } x > 2 \end{cases}
\end{aligned}
```

The two pieces are fine on their own. Only at 2 something can go wrong. From the left it's 5, and from the right $`2k - 3`$. They have to be equal:

```math
2k - 3 = 5
```

So $`k = 4`$. Move the second piece until it fits:

```graph
alt: The parabola x² + 1 up to x = 2, and a straight line after that. A slider k changes the slope of the line. At k = 4, the two pieces meet at (2, 5).
title: Slide k until the gap is 0
x: -3..5
y: -4..14
xstep: 1
ystep: 2
slider k = 2 (0..6 step 0.5)
y = x^2 + 1 for -3..2
y = k*x - 3 for 2..5
point (2, 5)
hollow point (2, 2k - 3)
show "gap at 2" = 2k - 8
```

> [!NOTE]
> Engineers do this all the time. Two pieces of a road or of a rail have to meet, and later you'll want them to meet with the same slope, too.

## Practice

1. Is $`f(x) = x^3 - 5x`$ continuous everywhere?
2. Where does $`\frac{x + 1}{x - 7}`$ break?
3. Which kind of break is it in problem 2: a hole, a jump or a wall?
4. Which kind of break has $`\frac{x^2 - 1}{x - 1}`$ at 1?
5. Which value at 1 closes the gap in problem 4?
6. A function is $`3x - 1`$ up to 2, and $`x + k`$ after that. For which $`k`$ is it continuous?
7. A function is $`kx^2`$ up to 3, and $`2x + 12`$ after that. For which $`k`$ is it continuous?
8. $`f(x) = \frac{x^2 - x - 6}{x - 3}`$, and $`f(3)`$ shall be chosen so that $`f`$ is continuous. What's $`f(3)`$?

:::solution Answers
1. Yes, like every polynomial.
2. At $`x = 7`$
3. A wall. The bottom is 0 there, and the top isn't.
4. A hole, because $`x - 1`$ cancels.
5. $`2`$
6. $`3`$
7. $`2`$
8. $`5`$
:::

## Self-check

> [!CHECK]
> - Which three things does "continuous at a" say?
> - Which kind of break can be repaired?
> - How do you find a number that makes two pieces meet?

## Checkpoint

No gaps means that nothing is skipped. That's a strong tool: [PC45](/tracks/precalculus/pc45-there-must-be-a-zero).
