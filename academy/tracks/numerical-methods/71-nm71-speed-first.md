---
title: "NM71: Speed first"
group: "Unit 5: Simulating motion"
summary: Change the speed, then use the new speed for the place. That small swap keeps the energy.
---
## What you'll learn

- a tiny change that cures Euler's spring
- the leapfrog method, which is used for planets and molecules
- when to take it, and when to take RK4

## Swap two lines

Here's Euler's step from [NM70](/tracks/numerical-methods/nm70-the-spring-that-wont-stop), and next to it almost the same:

| Euler | Speed first |
|---|---|
| new $`x = x + h \cdot v`$ | new $`v = v - h \cdot x`$ |
| new $`v = v - h \cdot x`$ | new $`x = x + h \cdot`$ **new** $`v`$ |

On the right, the speed goes first, and the place then uses the **new** speed. That's all. It still looks at the push only once per step.

*Start at $`x = 1`$ and $`v = 0`$, with $`h = 0.5`$:* the new speed is $`0 - 0.5 \cdot 1 = -0.5`$. The new place is $`1 + 0.5 \cdot (-0.5) = 0.75`$.

```graph
alt: A circle with the radius 1, and 13 steps where the speed goes first. The steps form a closed ring like a slightly squeezed circle. They don't spiral out.
title: Speed first, with large steps of 0.5
x: -1.5..1.5
y: -1.4..1.4
size: equal
curve (cos(t), sin(t)) for t in 0..2pi
segment (1, 0) (0.75, -0.5)
segment (0.75, -0.5) (0.3125, -0.875)
segment (0.3125, -0.875) (-0.2031, -1.0312)
segment (-0.2031, -1.0312) (-0.668, -0.9297)
segment (-0.668, -0.9297) (-0.9658, -0.5957)
segment (-0.9658, -0.5957) (-1.0222, -0.1128)
segment (-1.0222, -0.1128) (-0.8231, 0.3983)
segment (-0.8231, 0.3983) (-0.4181, 0.8098)
segment (-0.4181, 0.8098) (0.0913, 1.0189)
segment (0.0913, 1.0189) (0.5779, 0.9733)
segment (0.5779, 0.9733) (0.9201, 0.6843)
segment (0.9201, 0.6843) (1.0322, 0.2242)
segment (1.0322, 0.2242) (0.8863, -0.2919)
point (1, 0)
point (0.75, -0.5)
point (0.3125, -0.875)
point (-0.2031, -1.0312)
point (-0.668, -0.9297)
point (-0.9658, -0.5957)
point (-1.0222, -0.1128)
point (-0.8231, 0.3983)
point (-0.4181, 0.8098)
point (0.0913, 1.0189)
point (0.5779, 0.9733)
point (0.9201, 0.6843)
point (1.0322, 0.2242)
```

No spiral! The points stay on a closed ring. It isn't quite the circle, but it doesn't grow, not even after a million turns.

## Why it stays

This method doesn't keep $`x^2 + v^2`$. But it keeps something that's very close to it, exactly:

```math
x^2 + v^2 - h x v
```

Try it with the step above: at the start, it's 1. Then it's $`0.75^2 + 0.5^2 + 0.5 \cdot 0.75 \cdot 0.5 = 1`$. So the energy can swing a little, but it can never run away.

## The leapfrog

One small thing is left. The place and the speed are half a step apart. Split the push in two halves, and they're in time:

1. half a step for the speed
2. a whole step for the place
3. half a step for the speed, with the push at the new place

That's the **leapfrog**, because place and speed jump over each other. People who simulate molecules call it **Verlet's method**. Its order is 2, and it still needs only one look per step: the push at the end of a step is also the push at the start of the next one.

## The long run

Here's the energy that was won or lost for $`x'' = -x`$, starting with 0.5, with 20 steps per turn:

| Method | After 10 turns | After 100 turns |
|---|---|---|
| Euler | $`74900000`$ | runs away |
| Speed first | $`-0.038`$ | $`0.076`$ |
| Leapfrog | $`-0.0008`$ | $`-0.003`$ |
| RK4 | $`-0.0013`$ | $`-0.013`$ |

RK4 has four looks per step, and it loses more and more. The leapfrog's error swings up and down, but it never gets past 0.0124, not even after a million turns.

- **Take RK4** if you need an exact place after a short time, or if there's friction.
- **Take the leapfrog** if energy stays, and the time is long: planets, molecules, stars.

> [!PITFALL]
> Even the leapfrog fails if the steps are too large. For $`x'' = -x`$, $`h`$ must be smaller than 2. In general, a swing needs more than about 3 steps per turn, and 20 or more to look good.

> [!TIP]
> `leapfrog(-x, (x, 1, 0), 10, 100)` ([try it](/math#leapfrog%28-x%2C%20%28x%2C%201%2C%200%29%2C%2010%2C%20100%29)) makes the steps. In the brackets are the letter, the place and the speed at the start.

## Practice

For questions 1 to 3, take $`x'' = -x`$ with $`x = 2`$, $`v = 0`$ and $`h = 0.5`$, speed first.

1. What's the new speed?
2. What's the new place?
3. What's the place after the second step?
4. Take the leapfrog for $`x'' = -x`$ with $`x = 1`$, $`v = 0`$ and $`h = 1`$. What's the new place?
5. What's the new speed?
6. In a long run, how often do you compute the push for each step of the leapfrog?
7. With $`h`$, the leapfrog's error is 0.04. About how large is it with $`\frac{h}{2}`$?
8. Which method would you take for the moon over 1,000 years?
9. Which one for a cup of coffee over 10 minutes?

:::solution Answers
1. $`-1`$. $`0 - 0.5 \cdot 2 = -1`$
2. $`1.5`$. $`2 + 0.5 \cdot (-1) = 1.5`$
3. $`0.625`$. The speed is $`-1 - 0.5 \cdot 1.5 = -1.75`$, and $`1.5 - 0.5 \cdot 1.75 = 0.625`$.
4. $`0.5`$. After half a push, the speed is −0.5, and $`1 - 1 \cdot 0.5 = 0.5`$.
5. $`-0.75`$. $`-0.5 - 0.5 \cdot 0.5 = -0.75`$
6. Once. The last push of a step is the first one of the next step.
7. $`0.01`$, because the order is 2.
8. The leapfrog. The time is long, and the energy stays.
9. RK4. There's no energy that should stay, and it's very exact.
:::

## Self-check

> [!CHECK]
> - Which two lines are swapped?
> - What are the three parts of the leapfrog?
> - What does RK4 do to the energy over a long time?
