---
title: "AL68: All of algebra in one lesson"
group: "Unit 7: Quadratic equations"
summary: Seven units, a handful of ideas. See how they hang together, and try yourself on all of them.
---
## What you'll learn

- how the seven units belong together
- which few ideas everything rests on
- whether you're ready for what comes next

## Five ideas

You've done 68 lessons, but there were only a few ideas in them:

1. **A letter is a number** you don't know yet. So everything that's true for numbers is true for letters.
2. **What you do to one side, you do to the other.** That solves every linear equation.
3. **The distributive property.** Multiplying out goes one way, factoring goes back.
4. **A product is 0 only if a factor is 0.** That's why factoring solves equations.
5. **An equation is also a picture.** Its solutions are the places where two curves meet.

Even the quadratic formula is only number 2 and number 3, and one root.

## Which way for which equation?

| You see | Do this | Lesson |
|---|---|---|
| only $`x`$, no powers | collect the $`x`$, then divide | [AL6](/tracks/algebra/al06-letters-on-both-sides) |
| two letters, two equations | substitute, or add the equations | [AL18](/tracks/algebra/al18-substitution) |
| $`<`$ or $`>`$ | like an equation, but turn the sign for a negative factor | [AL22](/tracks/algebra/al22-solve-an-inequality) |
| $`x`$ in the exponent | the same base on both sides | [AL37](/tracks/algebra/al37-growth-and-decay) |
| $`x`$ only in a square | take the root, with $`\pm`$ | [AL58](/tracks/algebra/al58-take-the-root) |
| $`x^2`$ and $`x`$ | factor, or use the formula | [AL63](/tracks/algebra/al63-choose-your-way) |
| $`x^3`$ or more | one side 0, then factor | [AL56](/tracks/algebra/al56-solve-by-factoring) |

## One problem, many tools

Where does the line $`y = 2x + 1`$ meet the parabola $`y = x^2 - 2x + 4`$?

At a common point both heights are equal. So the system turns into one equation:

```math
\begin{aligned}
x^2 - 2x + 4 &= 2x + 1 && \text{bring everything to the left} \\
x^2 - 4x + 3 &= 0 && \text{factor} \\
(x - 1)(x - 3) &= 0 && \text{one factor is 0} \\
x &= 1 \text{ or } x = 3
\end{aligned}
```

Put them into the line: the points are $`(1, 3)`$ and $`(3, 7)`$.

```graph
alt: The parabola y = x^2 - 2x + 4 and the line y = 2x + 1. They meet at (1, 3) and at (3, 7).
title: x^2 - 2x + 4 = 2x + 1
x: -2..5
y: -1..12
xstep: 1
ystep: 2
y = x^2 - 2x + 4
y = 2x + 1
point (1, 3) "(1, 3)"
point (3, 7) "(3, 7)"
```

Units 1, 2, 5, 6 and 7 are all in there. That's how it will go from now on: the single steps become small, and you look at the whole.

> [!TIP]
> If something in the practice doesn't work, go back to its unit and repeat only that lesson. Forgetting is normal. The second time is much faster.

> [!PITFALL]
> The most common mistakes in algebra are the same from the first lesson to the last: a lost minus sign, a missing middle term, and dividing by something that can be 0. When a result is wrong, look for these three first.

## Practice

1. Solve $`4(x - 3) = 2x + 6`$.
2. $`y = 3x - 5`$ and $`y = -x + 7`$
3. Solve $`-2x + 5 \le 11`$.
4. Which line goes through $`(2, 1)`$ and $`(4, 7)`$?
5. Simplify $`\dfrac{12x^5}{3x^2}`$.
6. Simplify $`\sqrt{72}`$.
7. Multiply out $`(2x - 3)^2`$.
8. Factor $`3x^2 - 27`$ completely.
9. Shorten $`\dfrac{x^2 - 4}{x^2 + 2x}`$.
10. Solve $`2x^2 + 5x - 12 = 0`$.
11. Solve $`x^2 - 6x + 7 = 0`$.
12. What is the vertex of $`y = x^2 - 2x - 8`$?

:::solution Answers
1. $`x = 9`$
2. $`(3, 4)`$
3. $`x \ge -3`$. The sign turns around when you divide by -2.
4. $`y = 3x - 5`$
5. $`4x^3`$
6. $`6\sqrt{2}`$
7. $`4x^2 - 12x + 9`$
8. $`3(x + 3)(x - 3)`$
9. $`\frac{x - 2}{x}`$, for $`x \ne -2`$.
10. $`x = \frac{3}{2} \text{ or } x = -4`$
11. $`x = 3 \pm \sqrt{2}`$
12. $`(1, -9)`$
:::

## The last unit on one page

| You want | Do this | Lesson |
|---|---|---|
| to open a square | take the root, and write $`\pm`$ | AL58 |
| to make a square | add the square of half the number in front of $`x`$ | AL59 |
| to do that with a number in front | divide by it first | AL60 |
| to solve any quadratic equation | $`\dfrac{-b \pm \sqrt{b^2 - 4ac}}{2a}`$ | AL61 |
| the number of solutions | look at $`b^2 - 4ac`$ | AL62 |
| the shortest way | look before you multiply out | AL63 |
| the vertex | read it off $`a(x - h)^2 + k`$ | AL64 |
| the vertex without that form | $`-\dfrac{b}{2a}`$, then put it in | AL65 |
| the largest or smallest value | the height of the vertex | AL66 |
| an answer to a question in words | solve, then ask which solution fits | AL67 |

## Self-check

> [!CHECK]
> - Which of the five ideas could you explain to somebody else?
> - Which unit would you repeat first?
> - What does an equation look like as a picture?

## Checkpoint

**You've finished algebra.** From "what does the equals sign say" to a formula for every quadratic equation, one step at a time.

Play the [Quadratic equations](/decks/quadratic-equations) deck to make it stick. Geometry, algebra 2, trigonometry and calculus all build on what you know now.
