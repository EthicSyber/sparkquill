---
title: "AT32: Where a graph breaks"
group: "Unit 3: Polynomials, fractions and roots"
summary: A graph can't pass a zero of the denominator. Either it shoots up or down there, or it only has a hole.
---
## What you'll learn

- what a vertical asymptote is
- how to tell it from a hole

## Close to a forbidden number

$`y = \frac{1}{x - 2}`$ has no value at 2. What happens close by?

| $`x`$ | 1.9 | 1.99 | 1.999 | 2.001 | 2.01 | 2.1 |
|---|---|---|---|---|---|---|
| $`y`$ | -10 | -100 | -1000 | 1000 | 100 | 10 |

Dividing by a tiny number gives a huge one. From the right the curve shoots up, and from the left it dives down. It gets closer and closer to the upright line $`x = 2`$, and never reaches it:

```graph
alt: The two branches of y = 1/(x - 2). To the left of the dashed upright line x = 2 the curve dives down, and to the right of it, it comes down from the top. Far out, both branches get close to the x-axis.
title: y = 1/(x - 2)
x: -3..7
y: -6..6
xstep: 1
ystep: 1
y = 1/(x - 2)
dashed segment (2, -6) (2, 6)
text (2.8, -4) "x = 2"
```

Such a line is called an **asymptote**, here a **vertical** one.

> **Where the denominator is 0 and the numerator isn't, there's a vertical asymptote.**

A fraction that has a polynomial above and below, such as this one, belongs to the **rational functions**.

## Both sides up?

At a zero, how often it counts decides whether the graph crosses the axis ([AT23](/tracks/algebra-2/at23-touch-or-cross)). It's the same here. $`(x - 2)^2`$ is positive on both sides of 2, so $`\frac{1}{(x - 2)^2}`$ goes **up** on both sides:

```graph
alt: The curve y = 1/(x - 2)^2. On both sides of the dashed upright line x = 2 it goes up.
title: y = 1/(x - 2)^2
x: -3..7
y: -2..10
xstep: 1
ystep: 2
y = 1/(x - 2)^2
dashed segment (2, -2) (2, 10)
```

## Or only a hole

When the numerator is 0 as well, factor and cancel first ([AL57](/tracks/algebra/al57-shorten-fractions)):

```math
\frac{x^2 - 9}{x^2 + 5x + 6} = \frac{(x - 3)(x + 3)}{(x + 2)(x + 3)} = \frac{x - 3}{x + 2}
```

- $`x + 2`$ is still below. So $`x = -2`$ is a vertical asymptote.
- $`x + 3`$ is gone. Close to -3, nothing happens. The curve goes on, and only one point is missing. That's a **hole**. For its height, put -3 into the short form: $`\frac{-3 - 3}{-3 + 2} = 6`$.

> **A factor that cancels completely leaves a hole. One that stays below makes an asymptote.**

> [!PITFALL]
> Completely, that means. In $`\frac{x - 1}{(x - 1)^2}`$ one $`x - 1`$ cancels, but another one stays below. So there's an asymptote at 1, and no hole.

> [!NOTE]
> In the [math tools](/math), type `asymptotes((x^2 - 9)/(x^2 + 5x + 6))`. The holes are in the answer, too.

## Practice

1. Which vertical asymptote does $`y = \frac{3}{x + 4}`$ have?
2. Which vertical asymptotes does $`y = \frac{x + 1}{x^2 - 9}`$ have?
3. Which vertical asymptote does $`y = \frac{x}{x^2 - 3x}`$ have?
4. Which vertical asymptote does $`y = \frac{x - 1}{(x - 1)^2}`$ have?
5. Does $`y = \frac{5}{x^2 + 1}`$ have a vertical asymptote?
6. Where does $`y = \frac{x^2 - 4}{x - 2}`$ have a hole?
7. Where does $`y = \frac{x}{x^2 - 3x}`$ have a hole?
8. Does $`y = \frac{1}{(x - 5)^2}`$ go up or down just to the left of 5?
9. Does $`y = \frac{1}{5 - x}`$ go up or down just to the right of 5?
10. For which $`k`$ does $`y = \frac{x^2 - k}{x - 3}`$ have a hole?

:::solution Answers
1. $`x = -4`$
2. $`x = 3`$ and $`x = -3`$
3. $`x = 3`$
4. $`x = 1`$
5. No. The denominator is never 0 for a real number.
6. At $`(2, 4)`$, because it's $`x + 2`$ everywhere else.
7. At $`(0, -\frac{1}{3})`$
8. Up. A square is positive.
9. Down. $`5 - x`$ is negative there.
10. $`k = 9`$. The numerator has to be 0 at 3 as well.
:::

## Self-check

> [!CHECK]
> - What does a vertical asymptote tell you about the graph?
> - How do you find the height of a hole?
> - When does a graph go up on both sides?

## Checkpoint

You know what happens close to a forbidden number. And very far away from everything? [AT33](/tracks/algebra-2/at33-far-out).
