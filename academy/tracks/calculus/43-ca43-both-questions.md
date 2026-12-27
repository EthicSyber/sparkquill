---
title: "CA43: Both questions"
group: "Unit 3: Integrals"
summary: Everything about integrals in one place, with a mixed practice.
---
## What you'll learn

- how the ideas of this unit fit together
- which tool to reach for first
- where to go from here

## One theorem, two directions

"How fast?" and "how much?" undo each other. That's the whole unit in one sentence:

```math
\frac{d}{dx} \int_a^x f(t) \, dt = f(x) \qquad\qquad \int_a^b f(x) \, dx = F(b) - F(a)
```

```graph
alt: Above, the curve f(x) = cos x. Below, moved down by 3, its antiderivative sin x. Where f is above its axis, the lower curve climbs. Where f is 0, at pi/2 and 3pi/2, the lower curve has a hill and a valley.
title: The upper curve is the slope of the lower one
x: 0..6.6
y: -4.5..1.5
xstep: pi/2
ystep: 1
y = cos(x) for 0..2pi
y = sin(x) - 3 for 0..2pi
dashed segment (0, -3) (2pi, -3)
dashed segment (pi/2, 0) (pi/2, -2)
dashed segment (3pi/2, 0) (3pi/2, -4)
point (pi/2, 0)
point (pi/2, -2)
point (3pi/2, 0)
point (3pi/2, -4)
text (0.5, 1.2) "f"
text (0.5, -1.9) "F"
```

## The way through an integral

1. **Rewrite it.** Roots and fractions become powers, brackets get multiplied out, fractions get split.
2. **Look at the table** ([CA31](/tracks/calculus/ca31-rules-in-reverse)).
3. **Look for an inside** whose derivative is there as a factor, and substitute ([CA38](/tracks/calculus/ca38-gears-in-reverse)).
4. **With limits:** is there symmetry, or a shape you know ([CA34](/tracks/calculus/ca34-the-long-s), [CA35](/tracks/calculus/ca35-cut-flip-and-mirror))? If not, put in the limits and subtract ([CA37](/tracks/calculus/ca37-two-values-are-enough)).
5. **Check** by taking the derivative, or with an estimate.

## What do they want to know?

| Question | What to do |
|---|---|
| which function has this slope and this value | find the family, then $`C`$ |
| how much came together | integrate the rate |
| how far did it go in all | integrate the absolute value |
| the area between two curves | upper minus lower, cut at the crossings |
| the average | integral divided by the width |
| how fast an area grows | the height at the edge |

> [!PITFALL]
> The three most common mistakes: no $`+\,C`$ in an indefinite integral, no brackets around the second value in a definite one, and a missing factor after a substitution. Taking the derivative finds the first and the last one.

## What you can't do yet

Try $`\int x e^x \, dx`$. There's no inside whose derivative is a factor. Products like this need the **product rule** backwards. And fractions like $`\int \frac{1}{x^2 - 1} \, dx`$ need to be taken apart first. That's the next unit.

And then there are functions such as $`e^{-x^2}`$, the bell curve of statistics. It has an antiderivative, its area function, but nobody can write it with the functions you know. It has been **proved** that there's no formula. Decimals are all you can get, and they're good enough.

## Practice

1. $`\int (4x^3 - 6x + 1) \, dx`$
2. $`\int_1^2 \left(x^2 + \dfrac{1}{x^2}\right) dx`$
3. $`\int \sin(4x) \, dx`$
4. $`\int_0^1 \dfrac{x}{x^2 + 1} \, dx`$
5. $`F'(x) = 6x^2`$ and $`F(1) = 7`$. Find $`F(x)`$.
6. Take the derivative of $`\int_2^x \ln(t^2 + 1) \, dt`$.
7. How large is the area between $`y = x^2`$ and $`y = 2x`$?
8. What's the average value of $`e^x`$ from 0 to 2?
9. $`v(t) = 3t^2 - 12`$ from 0 to 3. What are the displacement and the distance?
10. $`\int_{-2}^{2} (x^3 + 3x^2) \, dx`$

:::solution Answers
1. $`x^4 - 3x^2 + x + C`$
2. $`\dfrac{17}{6}`$
3. $`-\dfrac{\cos(4x)}{4} + C`$
4. $`\dfrac{\ln 2}{2}`$
5. $`2x^3 + 5`$
6. $`\ln(x^2 + 1)`$
7. $`\dfrac{4}{3}`$
8. $`\dfrac{e^2 - 1}{2}`$
9. The displacement is $`-9`$, the distance is $`23`$.
10. $`16`$
:::

## Self-check

> [!CHECK]
> - What does the fundamental theorem say, in your own words?
> - What do you try first when you see an integral?
> - Which kind of problem do you want to practice more?

## Checkpoint

Play the [Integrals](/decks/integrals) deck, where you type the answers, and [Endless integrals](/decks/generate:integrals) for new ones on every run. Then go through the [whole quiz](/decks/calculus-quiz) once more.
