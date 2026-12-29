---
title: "NM72: Around the sun"
group: "Unit 5: Simulating motion"
summary: One rule for the pull, and out come circles, ellipses and comets.
---
## What you'll learn

- how to write gravity as a rule for a simulation
- how to take a leapfrog step in a plane
- what decides if a planet stays or leaves

## The rule

The sun is at the origin. It pulls a planet at the distance $`r`$ with

```math
a = \frac{G M}{r^2}
```

At twice the distance, the pull is four times weaker. $`G M`$ says how heavy the sun is. To keep the numbers small, we measure everything so that $`G M = 1`$. Then the earth's distance is 1, and a year is $`2\pi`$ long.

The pull has a direction, too: straight to the sun. The arrow from the planet to the sun is $`(-x, -y)`$, and it's $`r`$ long. So divide by $`r`$ once more:

```math
x'' = -\frac{x}{r^3} \qquad y'' = -\frac{y}{r^3} \qquad r = \sqrt{x^2 + y^2}
```

The state has four numbers: two for the place, and two for the speed.

## One step

Energy stays, and we want many years. So take the leapfrog from [NM71](/tracks/numerical-methods/nm71-speed-first). The planet is at $`(1, 0)`$ and flies up with the speed $`(0, 1)`$. The step is $`h = 0.1`$:

1. The pull is $`(-1, 0)`$. Half a push makes the speed $`(-0.05, 1)`$.
2. A whole step for the place leads to $`(0.995, 0.1)`$.
3. Compute the pull there, and do the other half of the push.

The planet falls toward the sun all the time. But it also flies sideways, so it keeps missing it. That's what an orbit is.

```graph
alt: A sun at the origin and a planet that starts at (1, 0). A slider sets the speed at the start. With the speed 1, the way is a circle. A faster start gives a long ellipse to the left, a slower one gives a small ellipse.
title: Change the speed at the start
x: -2.9..1.4
y: -1.9..1.9
size: equal
slider s = 1.2 (0.7..1.2 step 0.05)
dashed curve (cos(t), sin(t)) for t in 0..2pi
curve (s^2 cos(t)/(1 + (s^2 - 1)cos(t)), s^2 sin(t)/(1 + (s^2 - 1)cos(t))) for t in 0..2pi
point (0, 0) "sun"
hollow point (1, 0)
show "speed at the start" = s
show "one turn takes" = 2pi*(1/(2 - s^2))^1.5
```

## What the speed decides

| Speed at $`(1, 0)`$ | Way |
|---|---|
| less than 1 | an ellipse that comes closer to the sun |
| 1 | a circle |
| between 1 and $`\sqrt{2}`$ | an ellipse that goes farther out |
| $`\sqrt{2}`$ or more | it leaves and never comes back |

The energy tells you which one: $`\frac{v^2}{2} - \frac{1}{r}`$. If it's negative, the planet is caught. If it isn't, it's gone.

## Kepler was right

Around 1610, Johannes Kepler found his laws in tables of the sky, without any idea why they're true. Your simulation knows only the pull, and gets all of them:

1. The planets move on ellipses, with the sun in a focus.
2. Close to the sun, a planet is fast. Far away, it's slow. The line to the sun sweeps the same area in the same time.
3. If one planet is $`a`$ times as far away as another one, its year is $`a^{1.5}`$ times as long.

Jupiter is 5.2 times as far away as the earth. $`5.2^{1.5} \approx 11.86`$, and its year really takes almost 12 of ours.

## More than one planet

With a sun and one planet, there's a formula. With three bodies, there's no formula that helps you in general. The rule is still easy: every body pulls every other one. So simulate it. That's how space probes find their way to Mars.

> [!PITFALL]
> When two bodies come very close, the pull gets huge, and equal steps are too long. The planet then shoots away with energy from nowhere. Take shorter steps there, as in [NM68](/tracks/numerical-methods/nm68-steps-that-fit).

> [!TIP]
> `orbit([1, 0], [0, 1.2], 1, 15, 400)` ([try it](/math#orbit%28%5B1%2C%200%5D%2C%20%5B0%2C%201.2%5D%2C%201%2C%2015%2C%20400%29)) follows a planet for about one turn. It also tells you the nearest and the farthest distance.

## Practice

Take $`G M = 1`$, unless it says something else.

1. How strong is the pull at the distance 2?
2. How strong is it at the distance 0.5?
3. A planet is at $`(0, 2)`$. In which direction does it get pulled?
4. $`G M = 125`$, and a planet is at $`(3, 4)`$. What's the acceleration?
5. A planet at the distance 1 has the speed 1. What's $`\frac{v^2}{2} - \frac{1}{r}`$?
6. Another one at the same place has the speed 1.5. Does it stay?
7. A planet is 4 times as far from the sun as the earth. How long is its year?
8. How many numbers are in the state of the sun, the earth and the moon in a plane?
9. Where is a comet slowest?

:::solution Answers
1. $`0.25`$. $`\frac{1}{2^2} = 0.25`$
2. $`4`$. $`\frac{1}{0.5^2} = 4`$
3. Straight down, to the sun.
4. $`(-3, -4)`$. $`r = 5`$ and $`r^3 = 125`$.
5. $`-0.5`$. It's negative, so the planet stays.
6. No. $`\frac{1.5^2}{2} - 1 = 0.125`$, and that isn't negative.
7. $`8`$ years. $`4^{1.5} = 8`$
8. $`12`$. Each of the three has two numbers for the place and two for the speed.
9. At its farthest point from the sun.
:::

## Self-check

> [!CHECK]
> - Why is there an $`r^3`$ in the rule?
> - What tells you if a planet stays?
> - Which method fits for many years, and why?
