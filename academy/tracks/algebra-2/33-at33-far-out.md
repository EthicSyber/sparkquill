---
title: "AT33: Far out"
group: "Unit 3: Polynomials, fractions and roots"
summary: Far away from 0, only the leading terms count. They tell you which line the graph follows.
---
## What you'll learn

- how to find the horizontal asymptote
- what happens when the numerator has the higher degree

## Which terms still count?

*What does $`y = \frac{2x + 1}{x - 3}`$ do for a very large $`x`$?* At a million, the 1 and the 3 don't matter any more. To see it, divide every term above and below by $`x`$:

```math
\frac{2x + 1}{x - 3} = \frac{2 + \frac{1}{x}}{1 - \frac{3}{x}}
```

$`\frac{1}{x}`$ and $`\frac{3}{x}`$ get as close to 0 as you like. So $`y`$ gets close to $`\frac{2}{1} = 2`$. The level line $`y = 2`$ is a **horizontal asymptote**, on the left and on the right:

```graph
alt: The two branches of y = (2x + 1)/(x - 3). Far to the left and far to the right they get close to the dashed level line y = 2. At the dashed upright line x = 3 the graph breaks.
title: y = (2x + 1)/(x - 3)
x: -12..18
y: -10..14
xstep: 3
ystep: 2
y = (2x + 1)/(x - 3)
dashed segment (-12, 2) (18, 2)
dashed segment (3, -10) (3, 14)
text (-9, 3) "y = 2"
text (5.2, -6) "x = 3"
```

## Compare the degrees

| Degree above | Example | Far out |
|---|---|---|
| **lower** than below | $`\frac{5x}{x^2 + 1}`$ | gets close to $`y = 0`$ |
| **the same** | $`\frac{3x^2 - 1}{2x^2 + 5}`$ | gets close to $`y = \frac{3}{2}`$, the leading coefficients |
| **higher** | $`\frac{x^2 + 1}{x - 1}`$ | goes up or down without end |

> [!PITFALL]
> A graph never touches a vertical asymptote, but it may cross a horizontal one. $`\frac{5x}{x^2 + 1}`$ is 0 at 0, so it crosses the line $`y = 0`$ there. An asymptote only says what happens far out.

## A line that isn't level

When the degree above is higher by exactly 1, divide:

```math
\frac{x^2 + 1}{x - 1} = x + 1 + \frac{2}{x - 1}
```

Far out, the fraction at the end gets close to 0. So the graph gets close to the line $`y = x + 1`$, a **slant asymptote**:

```graph
alt: The two branches of y = (x^2 + 1)/(x - 1). Far out they follow the dashed rising line y = x + 1. At the dashed upright line x = 1 the graph breaks.
title: y = (x^2 + 1)/(x - 1)
x: -8..10
y: -10..14
xstep: 2
ystep: 2
y = (x^2 + 1)/(x - 1)
dashed line (0, 1) (1, 2)
text (7.6, 6.4) "y = x + 1"
dashed segment (1, -10) (1, 14)
text (2.4, -6) "x = 1"
```

> **The quotient is what the graph follows. The remainder is how far it's still away.**

> [!TIP]
> This covers the other two cases as well. $`\frac{2x + 1}{x - 3} = 2 + \frac{7}{x - 3}`$, and the quotient 2 is the horizontal asymptote.

## What it's good for

The amount of a medicine in the blood after $`t`$ hours may be $`\frac{20t}{t^2 + 4}`$. The degree below is higher, so it goes back to 0. The cost per copy of a book that costs 5,000 dollars to make and 3 dollars to print is $`\frac{5000 + 3x}{x}`$. For a lot of copies, it gets close to 3 dollars, and never quite reaches it.

## Practice

1. Which horizontal asymptote does $`y = \frac{3}{x - 2}`$ have?
2. Which horizontal asymptote does $`y = \frac{4x - 1}{2x + 5}`$ have?
3. Which horizontal asymptote does $`y = \frac{x^2 + 1}{3x^2 - x}`$ have?
4. Which horizontal asymptote does $`y = \frac{x}{x^2 - 1}`$ have?
5. Which horizontal asymptote does $`y = \frac{1 - 6x}{3x + 2}`$ have?
6. Which horizontal asymptote does $`y = 5 + \frac{1}{x}`$ have?
7. Which slant asymptote does $`y = \frac{x^2 + 3x}{x - 1}`$ have?
8. Which slant asymptote does $`y = \frac{2x^2 - 1}{x}`$ have?
9. Does $`y = \frac{x^3}{x - 1}`$ have a slant asymptote?
10. Where does $`y = \frac{x - 4}{x^2 + 1}`$ cross its horizontal asymptote?

:::solution Answers
1. $`y = 0`$
2. $`y = 2`$
3. $`y = \frac{1}{3}`$
4. $`y = 0`$
5. $`y = -2`$
6. $`y = 5`$
7. $`y = x + 4`$, from $`x + 4 + \frac{4}{x - 1}`$.
8. $`y = 2x`$
9. No. The degree above is higher by 2, so the graph follows a parabola.
10. At $`x = 4`$. The asymptote is $`y = 0`$.
:::

## Self-check

> [!CHECK]
> - Which three cases are there?
> - Why do the smaller terms stop counting?
> - What does the quotient of the division tell you?

## Checkpoint

Zeros, breaks, and the far ends: that's all you need for the whole picture. [AT34](/tracks/algebra-2/at34-draw-a-fraction).
