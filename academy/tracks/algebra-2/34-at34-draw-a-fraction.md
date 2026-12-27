---
title: "AT34: Draw a fraction"
group: "Unit 3: Polynomials, fractions and roots"
summary: Five short questions give you the graph of a rational function. And the graph solves inequalities with fractions.
---
## What you'll learn

- how to sketch a rational function
- how to solve an inequality with a fraction

## Five questions

*Sketch $`y = \dfrac{x - 4}{x - 2}`$.*

1. **Does something cancel?** No, so there's no hole.
2. **Where is it 0?** Where the **numerator** is 0: at 4.
3. **Where does it break?** Where the **denominator** is 0: at $`x = 2`$.
4. **Where does it cut the y-axis?** For $`x = 0`$: $`\frac{-4}{-2} = 2`$.
5. **What happens far out?** The degrees are the same, so it gets close to $`y = 1`$.

Draw the two asymptotes first, dashed. They divide the plane, and the points show you where the branches are:

```graph
alt: The two branches of y = (x - 4)/(x - 2). The left one goes through (0, 2) and shoots up at the dashed upright line x = 2. The right one comes from below, crosses the x-axis at 4, and gets close to the dashed level line y = 1.
title: y = (x - 4)/(x - 2)
x: -6..10
y: -6..8
xstep: 2
ystep: 2
y = (x - 4)/(x - 2)
dashed segment (2, -6) (2, 8)
dashed segment (-6, 1) (10, 1)
text (3.1, 5) "x = 2"
text (8, 1.6) "y = 1"
point (4, 0)
point (0, 2)
```

> [!TIP]
> Divide, and you see where the shape comes from. $`\frac{x - 4}{x - 2} = 1 - \frac{2}{x - 2}`$. That's the graph of $`\frac{1}{x}`$, moved 2 to the right, stretched and flipped, and moved 1 up ([AT5](/tracks/algebra-2/at05-slide-a-graph)).

## Inequalities with fractions

*Where is $`\dfrac{x - 4}{x - 2} > 0`$?* A fraction can change its sign in **two** kinds of places: at a zero, and at a break. So here the borders are 4 and 2. Test one number in each part:

| Part | Test number | Above | Below | Fraction |
|---|---|---|---|---|
| $`x < 2`$ | 0 | − | − | + |
| $`2 < x < 4`$ | 3 | − | + | − |
| $`x > 4`$ | 5 | + | + | + |

The answer is $`x < 2 \text{ or } x > 4`$. You can see it in the graph, too.

## First a 0 on one side

*Solve $`\dfrac{3}{x - 1} \ge 1`$.*

```math
\frac{3}{x - 1} - 1 = \frac{3 - (x - 1)}{x - 1} = \frac{4 - x}{x - 1}
```

The borders are 4 and 1. The fraction is positive only between them. At 4 it's 0, and that counts. At 1 it has no value, so that never counts. The answer is $`1 < x \le 4`$.

> [!PITFALL]
> Don't multiply an inequality by $`x - 1`$. If $`x - 1`$ is negative, the sign turns around, and you don't know whether it is. In an **equation** it was fine, here it isn't.

## Practice

1. Where is $`y = \frac{x + 6}{x - 1}`$ equal to 0?
2. Where does $`y = \frac{x + 6}{x - 2}`$ cut the y-axis?
3. Where is $`y = \frac{x^2 - 4}{x + 2}`$ equal to 0?
4. Which two asymptotes does $`y = \frac{1}{x - 3} + 2`$ have?
5. Solve $`\frac{x - 1}{x + 2} < 0`$.
6. Solve $`\frac{1}{x} > 0`$.
7. Solve $`\frac{2}{x - 3} \ge 1`$.
8. Solve $`\frac{x + 1}{x - 4} > 1`$.
9. Solve $`\frac{x}{x^2 - 9} \le 0`$.
10. A rational function is 0 only at 1. Its asymptotes are $`x = -1`$ and $`y = 2`$. Find one that fits.

:::solution Answers
1. At $`x = -6`$
2. At $`y = -3`$
3. At $`x = 2`$. At -2, there's a hole.
4. $`x = 3`$ and $`y = 2`$
5. $`-2 < x < 1`$
6. $`x > 0`$
7. $`3 < x \le 5`$
8. $`x > 4`$, because it's the same as $`\frac{5}{x - 4} > 0`$.
9. $`x < -3 \text{ or } 0 \le x < 3`$
10. $`y = \frac{2(x - 1)}{x + 1}`$
:::

## Self-check

> [!CHECK]
> - Which five questions do you ask?
> - At which places can a fraction change its sign?
> - Why does a zero of the denominator never belong to the answer?

## Checkpoint

That's all about fractions. The last part of this unit is about something else that $`x`$ can hide under, and that's a root. [AT35](/tracks/algebra-2/at35-equations-with-roots).
