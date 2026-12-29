---
title: "NM68: Steps that fit"
group: "Unit 5: Simulating motion"
summary: Short steps where it's wild, long steps where it's calm, and the program decides.
---
## What you'll learn

- how a program notices that a step was too long
- how it finds the right length
- where that saves a lot of work

## A comet's year

A comet spends decades far away from the sun, where almost nothing happens. Then it races around the sun in a few weeks. With steps of a day, you waste thousands of steps out there. With steps of a month, you miss the turn.

You need **steps that fit**. And the program should find them by itself, as it did for areas in [NM59](/tracks/numerical-methods/nm59-work-where-its-hard).

## Guess the error of a step

Heun's method from [NM65](/tracks/numerical-methods/nm65-look-ahead-first) looks at two slopes, $`s_1`$ here and $`s_2`$ ahead. With them, you get two results for the same step:

- Euler's: go along $`s_1`$
- Heun's: go along the mean of $`s_1`$ and $`s_2`$

Heun's result is much better. So the gap between them is about Euler's error. It costs nothing extra:

```math
\text{guess} = \frac{h}{2} \cdot |s_2 - s_1|
```

## Then decide

Say how much error you allow per step. This is the **tolerance**.

- **The guess is small enough:** keep the step.
- **The guess is too large:** throw the step away, and try again with a shorter one.

In both cases, the guess also tells you a good length for the next try. This error grows like $`h^2`$. So the length changes with the **root**:

```math
h_{\text{new}} = 0.9 \cdot h \cdot \sqrt{\frac{\text{tolerance}}{\text{guess}}}
```

The 0.9 is for safety. A step that just barely fails is wasted work.

*You allow 0.01. A step of 0.2 has the guess 0.04.* That's too much, so the step is thrown away. $`\sqrt{\frac{0.01}{0.04}} = 0.5`$, and the next try has the length $`0.9 \cdot 0.2 \cdot 0.5 = 0.09`$.

## It pays

```graph
alt: A curve that shoots up from 0 to almost 1 in the first fifth, and then follows the cosine slowly down to minus 1 at the place 3. Dots on the curve are crowded at the start and far apart later.
title: Crowded at the start, far apart later
x: -0.2..3.3
y: -1.2..1.3
xstep: 1
ystep: 1
y = (400cos(x) + 20sin(x) - 400e^(-20x))/401 for x in 0..3
point (0, 0)
point (0.0064, 0.119)
point (0.0427, 0.573)
point (0.0967, 0.851)
point (0.1952, 0.966)
point (0.4505, 0.916)
point (0.891, 0.662)
point (1.288, 0.322)
point (1.756, -0.138)
point (2.32, -0.639)
point (3, -0.978)
```

This is $`y' = -20(y - \cos x)`$ with $`y(0) = 0`$. First, $`y`$ jumps up to the cosine. Then it follows it slowly. With a tolerance of 0.01:

- The first good step is only 0.006 long. Later, the steps are about 0.08 long.
- There are 52 steps, and 4 more were thrown away.
- The error is never more than 0.005.

With equal steps, Heun's method would need about 240 of them to be as good.

> [!NOTE]
> Real programs do the same with better methods. A favorite is a pair with the orders 4 and 5 that share their looks. It's behind `ode45` and `solve_ivp`, which you may meet one day.

> [!PITFALL]
> The tolerance is for **one step**. The errors of all steps add up on the way, or they fade, depending on the problem. So a tolerance of 0.01 doesn't promise an error of 0.01 at the end.

> [!TIP]
> `stepfit(y' = -20(y - cos(x)), y(0) = 0, 3, 0.01)` ([try it](/math#stepfit%28y%27%20%3D%20-20%28y%20-%20cos%28x%29%29%2C%20y%280%29%20%3D%200%2C%203%2C%200.01%29)) shows the length of the steps and the guesses.

## Practice

1. The two slopes of a step are 3 and 5, and the step is 0.1 long. What's the guess of the error?
2. A step of 0.2 has the guess 0.1, and you allow 0.025. Do you keep it?
3. Without the 0.9 for safety, how long is the next try?
4. And with it?
5. A step of 0.2 has the guess 0.0025, and you allow 0.01. How long is the next step, with the 0.9?
6. You allow an error that's 100 times smaller. How many times shorter do the steps get?
7. A run keeps 20 steps and throws 3 away. How many looks at the slope is that with Heun's method?
8. Where are a comet's steps shortest?
9. For $`y' = 3`$, what's the guess of the error?

:::solution Answers
1. $`0.1`$. $`\frac{0.1}{2} \cdot (5 - 3) = 0.1`$
2. No. It's four times too much.
3. $`0.1`$. $`0.2 \cdot \sqrt{\frac{0.025}{0.1}} = 0.1`$
4. $`0.09`$. $`0.9 \cdot 0.1 = 0.09`$
5. $`0.36`$. $`0.9 \cdot 0.2 \cdot \sqrt{4} = 0.36`$
6. 10 times, because of the root.
7. $`46`$. $`2 \cdot (20 + 3) = 46`$. The steps that were thrown away cost just as much.
8. Close to the sun, where everything changes quickly.
9. $`0`$. Both slopes are 3, so any step is long enough.
:::

## Self-check

> [!CHECK]
> - Which two results does the program compare?
> - What happens when the guess is too large?
> - Why is there a root in the new length?
