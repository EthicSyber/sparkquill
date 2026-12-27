---
title: "CA59: What integrals are for"
group: "Unit 4: More ways to integrate"
summary: Cut it, describe one piece, add up: one idea behind the whole unit.
---
## What you'll learn

- how all the formulas of this unit come from one idea
- how to set up an integral that you've never seen before
- where to go from here

## One idea

Nobody has to memorize this unit. Every formula in it came about in the same way:

> **Cut the thing into tiny pieces. Describe one piece as if nothing changed on it. Add them all up.**

| You want | One piece | The integral |
|---|---|---|
| an area | a strip | $`\int \left(f(x) - g(x)\right) dx`$ |
| a volume | a disc or a ring | $`\int \pi \left(f(x)\right)^2 \, dx`$ |
| a volume around the y-axis | a shell | $`\int 2\pi x \cdot f(x) \, dx`$ |
| a length | the long side of a triangle | $`\int \sqrt{1 + \left(f'(x)\right)^2} \, dx`$ |
| a surface | a thin ring | $`\int 2\pi f(x) \sqrt{1 + \left(f'(x)\right)^2} \, dx`$ |
| work | force times a tiny way | $`\int F(x) \, dx`$ |
| an area around a center | a slice of pizza | $`\int \frac{r^2}{2} \, d\theta`$ |

## One you haven't seen

*A round city has the radius 5 kilometers. In the center live 9,000 people per square kilometer, and it gets less toward the edge: $`9000 - 1800x`$ at the distance $`x`$. How many people live there?*

No formula fits. Cut it into something on which nothing changes. The number of people depends on the distance from the center, so take thin **rings**. A ring at the distance $`x`$ has the area $`2\pi x \, dx`$. Multiply by the people per square kilometer:

```math
\int_0^5 (9000 - 1800x) \cdot 2\pi x \, dx = 2\pi \left[4500x^2 - 600x^3\right]_0^5 = 75000\pi \approx 236000
```

About 236,000 people. The mathematics was easy. The step that counts is choosing the pieces.

## And when you have the integral?

1. Simplify, then look for a substitution.
2. By parts, a fraction to take apart, waves, a triangle ([CA49](/tracks/calculus/ca49-which-way-in)).
3. Watch out for walls and infinite ends ([CA51](/tracks/calculus/ca51-all-the-way-to-infinity), [CA52](/tracks/calculus/ca52-walls-and-gaps)).
4. If nothing works, take decimals ([CA50](/tracks/calculus/ca50-when-no-formula-helps)).
5. Estimate whether the answer makes sense.

> [!PITFALL]
> The most common mistake is not in the calculation. It's a piece on which something still changes. If the force depends on the height, cut along the height. If the density depends on the distance from the center, cut into rings.

## Practice

1. $`\int x e^{-x} \, dx`$
2. $`\int \dfrac{1}{x^2 - 9} \, dx`$
3. $`\int_0^{\pi/2} \cos^2 x \, dx`$
4. $`\int_0^2 x^2 \sqrt{4 - x^2} \, dx`$
5. $`\int_0^{\infty} x e^{-x^2} \, dx`$
6. $`\int_0^4 \dfrac{1}{\sqrt{4 - x}} \, dx`$
7. The area below $`y = \dfrac{1}{\sqrt{x^2 + 1}}`$ from 0 to 1 spins around the x-axis. What's the volume?
8. The area below $`y = x^3`$ from 0 to 1 spins around the y-axis. What's the volume?
9. How long is $`y = \dfrac{(x^2 + 2)^{3/2}}{3}`$ from 0 to 3?
10. A spring needs 30 newtons to be stretched by $`0.1`$ meters. How much work is it to stretch it by $`0.2`$ meters?
11. Where does the area below $`y = 6 - 2x`$ from 0 to 3 balance?

:::solution Answers
1. $`-x e^{-x} - e^{-x} + C`$
2. $`\dfrac{1}{6} \ln\left|\dfrac{x - 3}{x + 3}\right| + C`$
3. $`\dfrac{\pi}{4}`$
4. $`\pi`$
5. $`\dfrac{1}{2}`$
6. $`4`$
7. $`\dfrac{\pi^2}{4}`$
8. $`\dfrac{2\pi}{5}`$
9. $`12`$
10. $`6`$ joules, with $`k = 300`$.
11. $`(1, 2)`$
:::

## Self-check

> [!CHECK]
> - Which three steps lead to every formula in this unit?
> - How do you choose the pieces?
> - Which method do you want to practice more?

## Checkpoint

Type your answers in the [Integrals at work](/decks/integrals-at-work) deck, and get new problems on every run in [Endless integration](/decks/generate:integration). Then take the [whole quiz](/decks/calculus-quiz) again.

Next come sums without an end: how a calculator knows $`\sin 1`$, and how a polynomial can replace almost any function.
