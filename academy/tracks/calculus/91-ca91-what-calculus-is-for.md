---
title: "CA91: What calculus is for"
group: "Unit 6: Differential equations"
summary: One page with every method, and a look back at the whole track.
---
## What you'll learn

- how to choose a method for a differential equation
- how the whole track fits together
- where the road goes from here

## Which method?

Go down the list and take the first one that fits.

| The equation | What to do |
|---|---|
| $`y' = f(x)`$ | Integrate. |
| $`y' = g(x) \cdot h(y)`$ | Sort the letters, integrate twice. |
| $`y' + p y = q`$ | Multiply by $`e^{\int p \, dx}`$. |
| $`y' + p y = q y^n`$ | Use $`v = y^{1-n}`$. |
| $`y'`$ depends on $`\frac{y}{x}`$ | Use $`v = \frac{y}{x}`$. |
| $`a y'' + b y' + c y = 0`$ | Solve $`a r^2 + b r + c = 0`$. |
| with a push on the right | Guess one solution, and add the others. |
| none of these | Slope field and small steps. |

The last line is the most common one in real life. Most differential equations have no formula. But the picture always works, and so do the steps.

## One example from start to end

*A town with 1000 people gets a flu. 10 are ill at first, and the number grows by $`P' = 0.5P\left(1 - \frac{P}{1000}\right)`$ a day. When is half the town ill?*

Before any formula: it rests at 0 and at 1000, and 1000 is stable. It's fastest at 500. So you know the S.

The formula: $`C = \frac{990}{10} = 99`$, so

```math
P = \frac{1000}{1 + 99e^{-0.5t}}
```

Half the town is ill when $`99e^{-0.5t} = 1`$, so $`t = 2 \ln 99 \approx 9.2`$ days.

```graph
alt: The number of people who are ill climbs in an S from 10 to 1000. A point marks half the town after about 9.2 days, where the curve is steepest.
title: Nine days
x: -1..22
y: -100..1100
xstep: 5
ystep: 250
slopes 0.5y*(1 - y/1000)
y = 1000/(1 + 99e^(-0.5x)) for 0..22
point (9.19, 500) "half the town"
```

## The road you came

1. **Derivatives** say how fast something changes.
2. With them you find the best, the steepest and the closest.
3. **Integrals** add up endlessly many small parts. They undo derivatives.
4. With them you measure areas, volumes, lengths and work.
5. **Series** write functions as endless sums, so that a computer can work with them.
6. **Differential equations** turn it all around: you know the change, and you find the thing.

There's one idea behind all of them. Cut something into tiny pieces, do something easy with each piece, and let the pieces go to 0.

> [!TIP]
> For every type of problem in this unit, there's a tool in the [math tools](/math): `dsolve`, `issolution`, `rests`, `euler` and `ode`. You can also just type the equation. Use them to check your work, not to replace it.

## Practice

1. Which method fits $`y' = x^2 y^3`$?
2. Which method fits $`y' + x y = x^3`$?
3. Solve $`y' = 2x(y + 1)`$ with $`y(0) = 2`$.
4. Solve $`y' + 4y = 8`$ with $`y(0) = 5`$.
5. Solve $`x y' - y = x^2`$ with $`y(1) = 3`$.
6. Solve $`y'' - 7y' + 10y = 0`$.
7. Solve $`y'' + 36y = 0`$ with $`y(0) = 1`$ and $`y'(0) = 12`$.
8. Find one solution of $`y'' + y' + y = x`$.
9. Where does $`y' = (y - 1)(4 - y)`$ rest, and what's stable?
10. $`y' = x + y^2`$ with $`y(0) = 1`$. What's $`y(1)`$ with two of Euler's steps?

:::solution Answers
1. Sort the letters.
2. The integrating factor. It's $`e^{x^2/2}`$.
3. $`y = 3e^{x^2} - 1`$
4. $`y = 2 + 3e^{-4x}`$
5. $`y = x^2 + 2x`$
6. $`y = A e^{5x} + B e^{2x}`$
7. $`y = \cos(6x) + 2\sin(6x)`$
8. $`y = x - 1`$
9. $`y = 1`$, unstable, and $`y = 4`$, stable
10. $`2.875`$. After the first step it's 1.5.
:::

## Self-check

> [!CHECK]
> - Which question do you ask first when you see a differential equation?
> - Which unit of this track was the hardest? Which lesson would you read again?
> - Where in your own life does something change in proportion to itself?

## Checkpoint

Type your answers in the [Differential equations](/decks/differential-equations) deck, and get new problems on every run in [Endless differential equations](/decks/generate:differential-equations). Then take the [whole quiz](/decks/calculus-quiz) of the track.

You started with the question of how fast something changes at one moment. Now you can find a whole function from its change. That's calculus, all of it. From here on, there can be more than one variable: surfaces instead of curves, and slopes in every direction.
