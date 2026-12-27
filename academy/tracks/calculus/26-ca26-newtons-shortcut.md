---
title: "CA26: Newton's shortcut"
group: "Unit 2: What derivatives are good for"
summary: Slide down the tangent to the axis, and do it again. A few steps give you ten correct digits.
---
## What you'll learn

- how to solve equations that have no formula
- why the method is so fast
- when it goes wrong

## Down the tangent

$`x^3 + x = 1`$ has a solution, but there's no handy formula for it. In [PC45](/tracks/precalculus/pc45-there-must-be-a-zero) you trapped such a zero by cutting a stretch in half again and again. That's safe, but slow.

Here's a better idea. Start with a guess. The curve is hard, but its tangent is a line, and a line meets the axis where you want. That place is your next guess.

```graph
alt: The curve y = x squared minus 2 with a point that a slider moves from 0.5 to 3, and the tangent there, which goes down to the axis. The place where it meets the axis is marked and shown as the next guess. From everywhere it lands close to the square root of 2.
title: Slide down the tangent
x: -1..4
y: -3..7
xstep: 1
ystep: 1
slider a = 2.5 (0.5..3 step 0.1)
y = x^2 - 2
dashed line (a, a^2 - 2) (a + 1, a^2 - 2 + 2a)
point (a, a^2 - 2)
point (a - (a^2 - 2)/(2a), 0)
show "guess" = a
show "next guess" = a - (a^2 - 2)/(2a)
```

The tangent at $`x`$ has to go down by $`f(x)`$, and its slope is $`f'(x)`$. So the step to the side is $`\frac{f(x)}{f'(x)}`$:

```math
x_{\text{next}} = x - \frac{f(x)}{f'(x)}
```

That's **Newton's method**.

## The root of 2 by hand

$`\sqrt{2}`$ is a zero of $`f(x) = x^2 - 2`$, with $`f'(x) = 2x`$. Start at 1:

| Step | $`x`$ | Next |
|---|---|---|
| 1 | $`1`$ | $`1 - \frac{-1}{2} = 1.5`$ |
| 2 | $`1.5`$ | $`1.5 - \frac{0.25}{3} = 1.4166667`$ |
| 3 | $`1.4166667`$ | $`1.4142157`$ |
| 4 | $`1.4142157`$ | $`1.4142136`$ |

After four steps, all the digits are right. Near the zero, every step **doubles** the number of correct digits. Calculators find roots this way.

For the equation at the top, bring everything to one side: $`f(x) = x^3 + x - 1`$. Start at 1, and after a few steps you're at $`0.6823278`$.

## When it goes wrong

- **A level tangent** never meets the axis. $`f'(x) = 0`$ means you'd divide by 0.
- **Going in circles.** For $`f(x) = x^3 - 2x + 2`$, the guess 0 leads to 1, and 1 leads back to 0, forever.
- **The wrong zero.** A flat tangent throws you far away, and you may end up at another zero.

The cure is always the same: start closer. A quick drawing or a change of sign shows you where.

> [!PITFALL]
> The equation has to say "$`= 0`$". For $`\cos x = x`$, use $`f(x) = \cos x - x`$.

> [!TIP]
> [`newton(x^3 + x = 1, 1)`](/math#newton%28x%5E3%20%2B%20x%20%3D%201%2C%201%29) shows every step in a table.

## Practice

1. $`f(x) = x^2 - 3`$. Start at 2 and take one step.
2. Take one more step. Round to four decimals.
3. $`f(x) = x^3 - 10`$. Start at 2 and take one step.
4. $`f(2) = 1`$ and $`f'(2) = 5`$. What's the next guess after 2?
5. $`f(x) = x^3 + x - 1`$. Start at 1 and take one step.
6. Solve $`e^x = 3`$. Start at 1 and take one step.
7. $`f(x) = x^2 - 4x + 1`$. Why can't you start at 2?
8. $`f(x) = 2x - 6`$. How many steps do you need, wherever you start?

:::solution Answers
1. $`\dfrac{7}{4}`$
2. $`1.7321`$. That's already $`\sqrt{3}`$ to four decimals.
3. $`\dfrac{13}{6}`$
4. $`\dfrac{9}{5}`$
5. $`\dfrac{3}{4}`$
6. $`\dfrac{3}{e}`$, because $`1 - \frac{e - 3}{e} = \frac{3}{e}`$.
7. The tangent is level there, so it never meets the axis.
8. $`1`$. The tangent is the line itself.
:::

## Self-check

> [!CHECK]
> - Where does the next guess come from?
> - How fast does the number of correct digits grow?
> - What do you do when the method goes wrong?

## Checkpoint

Tangents can also settle a fight between two functions: [CA27](/tracks/calculus/ca27-when-limits-fight).
