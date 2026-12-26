---
title: "AT2: What may go in"
group: "Unit 1: Functions"
summary: The domain is every number a function can take. Two things stop you: dividing by 0, and the square root of a negative number.
---
## What you'll learn

- what the domain of a function is
- how to find it for fractions and roots
- when a story makes the domain smaller

## Some numbers don't work

Put 5 into $`f(x) = \dfrac{1}{x - 5}`$. You'd have to divide by 0, and that has no result. So 5 may not go in. Every other number may.

> **The domain of a function is the set of all numbers that may go in.**

When nobody says anything else, take **every** number for which the rule gives a result. With what you know so far, only two things can go wrong:

1. The part below a fraction line is **0**.
2. The part under a square root is **negative**.

So the domain of $`f`$ is $`x \ne 5`$.

## Fractions: the bottom isn't 0

*What's the domain of $`\dfrac{x + 1}{x^2 - 9}`$?* Find out where the bottom is 0, and leave those numbers out:

```math
\begin{aligned}
x^2 - 9 &= 0 \\
(x - 3)(x + 3) &= 0 \\
x &= 3 \text{ or } x = -3
\end{aligned}
```

The domain is $`x \ne 3 \text{ and } x \ne -3`$. What stands above the line doesn't matter. A 0 up there is fine.

> [!PITFALL]
> Look for the domain **before** you shorten. $`\dfrac{x^2 - 4}{x - 2}`$ shortens to $`x + 2`$, but 2 still may not go in. The graph is a straight line with a **hole** at 2.

```graph
alt: The straight line y = x + 2, with a hollow point at (2, 4).
title: y = (x² - 4)/(x - 2)
x: -4..6
y: -2..8
xstep: 1
ystep: 1
y = x + 2
hollow point (2, 4)
```

## Roots: nothing negative inside

*What's the domain of $`\sqrt{3x - 6}`$?* The part under the root has to be 0 or more:

```math
\begin{aligned}
3x - 6 &\ge 0 && \text{add 6} \\
3x &\ge 6 && \text{divide by 3} \\
x &\ge 2
\end{aligned}
```

So 2 may go in, and everything above it. A minus sign in front of $`x`$ turns the inequality around, as you know from [AL23](/tracks/algebra/al23-when-the-sign-turns-around): the domain of $`\sqrt{5 - x}`$ is $`x \le 5`$.

A **cube** root takes every number, because $`\sqrt[3]{-8} = -2`$ is no problem.

## Both at once

*What's the domain of $`\dfrac{\sqrt{x + 4}}{x - 1}`$?* Both rules have to hold: $`x \ge -4`$ because of the root, and $`x \ne 1`$ because of the fraction. Together:

```math
x \ge -4 \text{ and } x \ne 1
```

When the root itself stands below the line, 0 isn't allowed either. So the domain of $`\dfrac{1}{\sqrt{x}}`$ is $`x > 0`$.

> [!TIP]
> Two questions are enough: is there a **fraction** line, and is there an even **root**? If there's neither, as in every polynomial, all real numbers may go in.

## When the story decides

A ticket costs 12 dollars, so $`n`$ tickets cost $`f(n) = 12n`$. The formula takes -3 and 2.5, but the story doesn't: only whole numbers from 0 up make sense. And if the hall has 200 seats, it stops at 200.

So for a function from real life, ask what the letter **means**.

## Practice

1. What's the domain of $`\frac{7}{x + 2}`$?
2. What's the domain of $`\frac{x}{x^2 - 16}`$?
3. What's the domain of $`\sqrt{x - 9}`$?
4. What's the domain of $`\sqrt{8 - 2x}`$?
5. What's the domain of $`x^3 - 5x + 1`$?
6. What's the domain of $`\frac{4}{x^2 + 1}`$?
7. What's the domain of $`\frac{1}{\sqrt{x + 3}}`$?
8. What's the domain of $`\frac{\sqrt{x}}{x - 6}`$?
9. What's the domain of $`\frac{x^2 - 5x}{x - 5}`$?
10. A rectangle has a perimeter of 20 and the width $`x`$, so its area is $`x(10 - x)`$. Which widths make sense?

:::solution Answers
1. $`x \ne -2`$
2. $`x \ne 4 \text{ and } x \ne -4`$. The $`x`$ above the line may be 0.
3. $`x \ge 9`$
4. $`x \le 4`$. Dividing by -2 turns the sign around.
5. All real numbers. There's no fraction and no root.
6. All real numbers. $`x^2 + 1`$ is never 0.
7. $`x > -3`$. The root may not be 0, because it stands below the line.
8. $`x \ge 0 \text{ and } x \ne 6`$
9. $`x \ne 5`$. You could shorten it to $`x`$, but 5 still may not go in.
10. $`0 < x < 10`$. Both sides need a length above 0.
:::

## Self-check

> [!CHECK]
> - Which two things can keep a number out?
> - Why do you look for the domain before you shorten a fraction?
> - When is the domain smaller than the formula allows?

## Checkpoint

That's what goes in. The other end of the machine is a question of its own: [AT3](/tracks/algebra-2/at03-what-can-come-out).
