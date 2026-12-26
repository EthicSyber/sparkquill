---
title: "AT11: When there's no way back"
group: "Unit 1: Functions"
summary: If two numbers go to the same place, nobody can say where you came from. Leave out half of them, and the way back exists.
---
## What you'll learn

- which functions have an inverse
- how to see it on the graph
- how a smaller domain makes an inverse possible

## Two ways in, no way back

Let $`f(x) = x^2`$. Both 3 and -3 give 9. Now somebody tells you that 9 came out. What went in? You can't know.

A function has to give **one** result. A way back that leads to 3 **and** to -3 isn't a function.

> **A function is one-to-one if different numbers always give different results. Exactly those functions have an inverse.**

$`2x + 3`$ is one-to-one, and so is $`x^3`$. But $`x^2`$ and $`|x|`$ aren't, and no other even function is, as soon as it takes in a number and its opposite.

## The level line test

The same height at two places means that a level line meets the graph twice:

> **If some level line meets the graph more than once, the function has no inverse.**

```graph
alt: The curve y = x³/4 - 2x and a level dashed line that a slider moves up and down. Near the middle, the line meets the curve three times.
title: A line that meets the curve three times
x: -5..5
y: -6..6
xstep: 1
ystep: 1
slider c = 1 (-5..5 step 0.5)
y = x^3/4 - 2x
dashed line (0, c) (1, c)
```

So there are two tests, and it's easy to mix them up:

| Line | It asks |
|---|---|
| upright | Is it a function at all? One place, one height. |
| level | Does it have an inverse? One height, one place. |

They belong together: the reflection over $`y = x`$ turns level lines into upright ones.

> [!TIP]
> A function that only goes up, or only goes down, is always one-to-one. It never comes back to an old height.

## Cut it in half

Nobody forces you to allow every number. Take $`x^2`$, but only for $`x \ge 0`$. Now 9 can only come from 3. Half the parabola is one-to-one, and its inverse is something you know well:

> **The square root is the inverse of $`x^2`$ for $`x \ge 0`$.**

```graph
alt: The right half of the parabola y = x², the root of x, and the dashed line y = x between them.
title: Half a parabola and its mirror image
size: equal
x: -2..7
y: -1..6
xstep: 1
ystep: 1
y = x^2 for 0..3 "x²"
y = sqrt(x) for 0..7 "√x"
dashed line (0, 0) (1, 1)
point (2, 4)
point (4, 2)
```

That's also why $`\sqrt{9}`$ is only 3 and not -3. Somebody had to choose one half, and everybody agreed on the right one.

*Find the inverse of $`f(x) = (x - 1)^2 + 2`$ for $`x \ge 1`$.*

```math
\begin{aligned}
y &= (x - 1)^2 + 2 \\
y - 2 &= (x - 1)^2 \\
\sqrt{y - 2} &= x - 1 \\
x &= \sqrt{y - 2} + 1
\end{aligned}
```

In the third row, there would be a $`\pm`$. But for $`x \ge 1`$, the part $`x - 1`$ isn't negative, so only the plus is left. The inverse is $`\sqrt{x - 2} + 1`$.

> [!PITFALL]
> The same the other way around: the inverse of $`\sqrt{x}`$ is $`x^2`$, but **only for $`x \ge 0`$**. A root never gives -3, so there's no way back from -3. Write the domain next to the rule.

## Practice

1. Is $`f(x) = 9 - 4x`$ one-to-one?
2. Is $`f(x) = |x| + 2`$ one-to-one?
3. Is $`f(x) = x^3 + 5`$ one-to-one?
4. Is $`f(x) = x^4`$ one-to-one?
5. $`f(x) = x^2 - 6x`$ gives -5 at $`x = 1`$. At which other place does it give -5?
6. What's the inverse of $`f(x) = x^2 - 4`$ for $`x \ge 0`$?
7. What's the inverse of $`f(x) = (x + 3)^2`$ for $`x \ge -3`$?
8. What's the inverse of $`f(x) = \sqrt{x - 5}`$, and for which $`x`$?
9. What's the inverse of $`f(x) = x^2`$ for $`x \le 0`$?
10. $`f(x) = x^2 - 8x + 3`$ is one-to-one for $`x \ge c`$. What's the smallest possible $`c`$?

:::solution Answers
1. Yes. It's a slanted line.
2. No. Both 1 and -1 give 3.
3. Yes. It only goes up.
4. No. Both 1 and -1 give 1.
5. At $`x = 5`$, from $`x^2 - 6x + 5 = 0`$.
6. $`f^{-1}(x) = \sqrt{x + 4}`$
7. $`f^{-1}(x) = \sqrt{x} - 3`$
8. $`f^{-1}(x) = x^2 + 5`$, for $`x \ge 0`$, because a root never gives a negative number.
9. $`f^{-1}(x) = -\sqrt{x}`$. This time, the left half counts, so you need the minus.
10. $`c = 4`$, the place of the vertex. From there on, it only goes up.
:::

## Self-check

> [!CHECK]
> - What does one-to-one mean?
> - What does the level line test ask, and what does the upright one ask?
> - Why is $`\sqrt{9}`$ only 3?

## Checkpoint

You know the parts now. In the last lesson of this unit, you build functions yourself: [AT12](/tracks/algebra-2/at12-a-function-for-a-question).
