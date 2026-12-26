---
title: "AL58: Take the root on both sides"
group: "Unit 7: Quadratic equations"
summary: When x stands only inside a square, one step opens it. Don't lose the second solution.
---
## What you'll learn

- how to solve an equation where $`x`$ is inside a square
- why there are usually two solutions
- how to see that there's none

## Two numbers have the same square

Which numbers have the square 16? 4, and also -4. So taking the root in an equation gives two answers, and the sign $`\pm`$ (plus or minus) writes both at once:

```math
\begin{aligned}
x^2 &= 16 && \text{take the root} \\
x &= \pm 4
\end{aligned}
```

$`x = \pm 4`$ is short for $`x = 4 \text{ or } x = -4`$.

## A whole parenthesis in the square

Now $`(x - 3)^2 = 16`$. The same question: what has the square 16? This time it's $`x - 3`$ that is 4 or -4.

```math
\begin{aligned}
(x - 3)^2 &= 16 && \text{take the root} \\
x - 3 &= \pm 4 && \text{add 3} \\
x &= 3 \pm 4 && \text{work out both} \\
x &= 7 \text{ or } x = -1
\end{aligned}
```

Check: $`(7 - 3)^2 = 16`$ and $`(-1 - 3)^2 = 16`$.

You could multiply out and factor instead, but that's more work. And it doesn't help with the next one.

```graph
alt: The parabola y = (x - 3)^2 with its lowest point at (3, 0), and a level line at the height 16. They meet at (-1, 16) and at (7, 16), 4 steps to the left and to the right of 3.
title: (x - 3)^2 = 16
x: -3..9
y: -2..22
xstep: 1
ystep: 4
y = (x - 3)^2
y = 16
point (-1, 16) "-1"
point (7, 16) "7"
point (3, 0) "3"
```

The two solutions lie at the same distance from 3, one on each side. That's what $`3 \pm 4`$ says.

## When the root doesn't come out even

```math
\begin{aligned}
2(x + 1)^2 - 6 &= 8 && \text{add 6} \\
2(x + 1)^2 &= 14 && \text{divide by 2} \\
(x + 1)^2 &= 7 && \text{take the root} \\
x + 1 &= \pm \sqrt{7} && \text{subtract 1} \\
x &= -1 \pm \sqrt{7}
\end{aligned}
```

You undo everything from the outside in: first what's added, then the factor, then the square, and last what's inside. Leave $`\sqrt{7}`$ as it is. It's exact, and $`\sqrt{7} \approx 2.646`$ gives you the decimals when you need them: about 1.646 and -3.646.

With a number in front of the $`x`$, there's one more step at the end:

```math
\begin{aligned}
(2x - 1)^2 &= 9 && \text{take the root} \\
2x - 1 &= \pm 3 && \text{add 1} \\
2x &= 1 \pm 3 && \text{divide by 2} \\
x &= 2 \text{ or } x = -1
\end{aligned}
```

> [!PITFALL]
> The $`\pm`$ comes in when **you** take the root. $`\sqrt{16}`$ alone is only 4. Write the $`\pm`$ at once, or you'll forget half of the answer.

## One solution, or none

- $`(x + 4)^2 = 0`$: only 0 has the square 0, so $`x + 4 = 0`$, and -4 is the only solution.
- $`(x + 4)^2 = -9`$: a square is never negative. There's no solution, and nothing left to work out.

> [!TIP]
> This way works whenever $`x`$ stands in **one place only**. In $`x^2 + 6x = 7`$ it stands in two, so you can't take the root yet. The next lesson changes that.

## Practice

Solve.

1. $`x^2 = 81`$
2. $`(x - 5)^2 = 4`$
3. $`(x + 2)^2 = 49`$
4. $`(x - 1)^2 = 3`$
5. $`3(x + 4)^2 = 12`$
6. $`(x - 6)^2 + 5 = 5`$
7. $`(x + 1)^2 + 9 = 0`$
8. $`(2x + 3)^2 = 25`$
9. $`(x + 3)^2 = 20`$
10. $`\frac{1}{2} (x - 2)^2 = 8`$

:::solution Answers
1. $`x = \pm 9`$
2. $`x = 7 \text{ or } x = 3`$
3. $`x = 5 \text{ or } x = -9`$
4. $`x = 1 \pm \sqrt{3}`$
5. $`x = -2 \text{ or } x = -6`$. Divide by 3 first.
6. $`x = 6`$. The square has to be 0.
7. No solution, because the square would have to be -9.
8. $`x = 1 \text{ or } x = -4`$
9. $`x = -3 \pm 2\sqrt{5}`$, since $`\sqrt{20} = 2\sqrt{5}`$.
10. $`x = 6 \text{ or } x = -2`$, from $`(x - 2)^2 = 16`$.
:::

## Self-check

> [!CHECK]
> - What does $`x = 5 \pm 2`$ mean?
> - What do you do first in $`4(x - 1)^2 + 3 = 39`$?
> - When does such an equation have no solution?

## Checkpoint

A square with $`x`$ inside is easy to open. So why not **make** one? That's [AL59](/tracks/algebra/al59-complete-the-square).
