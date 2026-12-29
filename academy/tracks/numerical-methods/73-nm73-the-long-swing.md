---
title: "NM73: The long swing"
group: "Unit 5: Simulating motion"
summary: For small angles, a pendulum is a spring. For large ones, only the steps know the way.
---
## What you'll learn

- the true rule for a pendulum
- why the famous formula for its swing is only nearly right
- a wonderfully fast way to get the exact time

## The rule for the angle

A weight hangs on a string of the length $`L`$, and $`x`$ is its angle to the vertical line. Only a part of its weight pulls it back, and that part has a sine in it:

```math
x'' = -\frac{g}{L} \sin x
```

For small angles, $`\sin x \approx x`$. That's the first term of the series from [CA70](/tracks/calculus/ca70-everything-from-one-point). Then the pendulum is just a spring, and one swing, there and back, takes

```math
T = 2\pi \sqrt{\frac{L}{g}}
```

For one meter and $`g = 9.81`$, that's 2.006 seconds. The angle isn't in the formula. So a small swing and a tiny swing take the same time. That's why pendulums make good clocks.

## Let go from higher up

But $`\sin x`$ is **smaller** than $`x`$. From a large angle, the pull back is weaker than a spring's, so the swing takes longer. There's no simple formula for the way any more. A simulation doesn't care:

```graph
alt: Two swings of a pendulum of one meter over time. The small one from 10 degrees is a normal wave with a swing every 2 seconds. The one from 170 degrees stays high up for a long time, drops quickly, and takes almost 5 seconds.
title: Angle in degrees over time in seconds
x: -0.2..6.4
y: -200..200
xstep: 1
ystep: 90
y = 188.560cos(1.2840x) - 21.605cos(3.8519x) + 3.636cos(6.4199x) - 0.716cos(8.9879x) + 0.153cos(11.5558x) - 0.034cos(14.1238x) for x in 0..6.2
dashed curve (t, 10cos(3.127t)) for t in 0..6.2
```

The pendulum from 170 degrees almost stands on its head. There, the pull is weak, and it hesitates. Then it drops.

| Angle | Time for one swing | Longer by |
|---|---|---|
| 10° | 2.010 s | 0.2% |
| 30° | 2.041 s | 1.7% |
| 60° | 2.153 s | 7.3% |
| 90° | 2.368 s | 18% |
| 170° | 4.894 s | 144% |

A clock that swings by 30 degrees instead of a tiny bit loses 25 minutes a day.

## Two means

The exact time is an integral that nobody can solve with normal functions. But Carl Friedrich Gauss found a jewel. Start with 1 and $`\cos \frac{x_0}{2}`$, where $`x_0`$ is the angle at the start. Then repeat:

- take their **mean**
- take the **root of their product**

*For 90 degrees:*

| Round | Mean | Root of the product |
|---|---|---|
| 0 | 1 | 0.70710678 |
| 1 | 0.85355339 | 0.84089642 |
| 2 | 0.8472249 | 0.84720127 |
| 3 | 0.84721308 | 0.84721308 |

Three rounds, and eight digits agree! Divide the time of the small swing by this number: $`\frac{2.006}{0.8472} \approx 2.368`$. The number of right digits doubles in each round, as with Newton's method in [NM19](/tracks/numerical-methods/nm19-twice-as-many-digits).

## Use it as a test

Now you have an exact time and a simulation. Compare them! After one swing, the pendulum must be back at its start. Before you trust a program with a problem that nobody knows the answer to, always try it on one with a known answer.

> [!PITFALL]
> The angle must be in **radians** in the rule. $`\sin x \approx x`$ is only true there. With degrees, the pendulum would swing like mad.

> [!TIP]
> `pendulum(pi/2, 1)` ([try it](/math#pendulum%28pi%2F2%2C%201%29)) shows the rounds, and `simulate([v, -9.81sin(x)], (x, pi/2), (v, 0), 2.3678, 40)` ([try it](/math#simulate%28%5Bv%2C%20-9.81sin%28x%29%5D%2C%20%28x%2C%20pi%2F2%29%2C%20%28v%2C%200%29%2C%202.3678%2C%2040%29)) makes one swing in 40 steps.

## Practice

1. For $`\frac{g}{L} = 4`$ and $`x' = v`$, what's $`v'`$ for the true pendulum?
2. What's $`v'`$ for small angles?
3. A string is 4 times as long. How many times as long does a small swing take?
4. Start with 1 and 0.8. What's the mean?
5. What's the root of their product? Round it to three places.
6. The two means end at 0.9, and a small swing takes 1.8 seconds. How long does the real swing take?
7. Does a pendulum clock run too fast or too slow when it swings wider?
8. Where is the pendulum fastest?
9. What happens to the time for one swing when the start gets close to 180 degrees?

:::solution Answers
1. $`-4 \sin x`$
2. $`-4x`$
3. $`2`$. The length is under the root.
4. $`0.9`$. $`\frac{1 + 0.8}{2} = 0.9`$
5. About $`0.894`$. $`\sqrt{0.8} \approx 0.894`$
6. $`2`$ seconds. $`\frac{1.8}{0.9} = 2`$
7. Too slow, because each swing takes longer.
8. At the bottom. There, all the energy is in the motion.
9. It gets longer and longer, without any limit.
:::

## Self-check

> [!CHECK]
> - Why does a large swing take longer?
> - What do you do in each round of Gauss's method?
> - How do you test a simulation?
