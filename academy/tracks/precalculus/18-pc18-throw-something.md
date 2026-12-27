---
title: "PC18: Throw something"
group: "Unit 2: Curves that move, points in space"
summary: Sideways, nothing happens. Down, gravity pulls. Together, that's a parabola.
---
## What you'll learn

- how to describe a throw with two formulas
- how far, how high and how long something flies
- which angle takes it farthest

## Two movements at once

You throw a ball. Galileo found out 400 years ago that you can look at its two directions one by one:

- **Sideways**, nothing pushes or pulls, if you ignore the air. The ball keeps its speed.
- **Up and down**, gravity pulls. After $`t`$ seconds, the ball has fallen about $`5t^2`$ meters below where it would be without gravity.

The exact number is 4.9 and not 5, but 5 is close, and it's easier to calculate with.

*You throw with 25 meters per second, at an angle whose cosine is 0.8 and whose sine is 0.6.* That's about 37°. The arrow of the start splits into two parts ([TR58](/tracks/trigonometry/tr58-length-and-direction)): $`25 \cdot 0.8 = 20`$ to the side, and $`25 \cdot 0.6 = 15`$ up. So

```math
x = 20t \qquad y = 15t - 5t^2
```

> **Sideways: speed times time. Up: speed times time, minus the fall.**

## How long, how far, how high?

**It lands** when $`y = 0`$:

```math
\begin{aligned}
15t - 5t^2 &= 0 \\
5t(3 - t) &= 0
\end{aligned}
```

$`t = 0`$ is the start. So it lands after 3 seconds, and by then it has gone $`20 \cdot 3 = 60`$ meters.

**The highest point** is halfway in time, at $`t = 1.5`$, because the way up takes as long as the way down. There it's

```math
15 \cdot 1.5 - 5 \cdot 1.5^2 = 11.25
```

meters high.

```graph
alt: The way of a ball thrown with a speed v at an angle w. Sliders change both and the time. For 45 degrees, the ball lands farthest away.
title: Throw it farther
x: 0..95
y: 0..46
xstep: 10
ystep: 10
slider v = 25 (10..30 step 1)
slider w = 37 (10..80 step 1)
curve (v*cos(w°)*t, v*sin(w°)*t - 5t^2) for t in 0..v*sin(w°)/5
show "seconds in the air" = v*sin(w°)/5
show "meters far" = v^2*sin(2*w*pi/180)/10
show "meters high" = (v*sin(w°))^2/20
```

## It's always a parabola

Stop the clock with $`t = \frac{x}{20}`$:

```math
y = 15 \cdot \frac{x}{20} - 5\left(\frac{x}{20}\right)^2 = \frac{3}{4}x - \frac{x^2}{80}
```

This works for every speed and every angle, because $`x`$ is always a number times $`t`$. So every throw, every jump and every jet of water follows a parabola, just as [PC4](/tracks/precalculus/pc04-dishes-and-headlights) promised.

## The best angle

For the speed $`v`$ and the angle $`\alpha`$, the ball lands when $`v\sin\alpha \cdot t = 5t^2`$, so at $`t = \frac{v\sin\alpha}{5}`$. Up to then, it goes

```math
x = v\cos\alpha \cdot \frac{v\sin\alpha}{5} = \frac{v^2\sin 2\alpha}{10}
```

The last step is the double angle from [TR30](/tracks/trigonometry/tr30-twice-the-angle). A sine is never larger than 1, and $`\sin 2\alpha = 1`$ at $`\alpha = 45^\circ`$. That's the farthest throw. 30° and 60° go equally far, because $`\sin 60^\circ = \sin 120^\circ`$. One of them is just higher and takes longer.

> [!NOTE]
> In real air, a ball lands earlier, and the best angle is smaller. For a golf ball or a javelin, it's far below 45°.

## From a tower

*A stone flies off a cliff sideways with 8 meters per second, 45 meters above the sea.* It starts at the height 45, and it doesn't go up at first:

```math
x = 8t \qquad y = 45 - 5t^2
```

It hits the water when $`5t^2 = 45`$, so after 3 seconds, 24 meters away. A stone you just let fall takes 3 seconds, too. The way down doesn't know about the way to the side.

## Practice

Take 5 for half of gravity, and ignore the air. For problems 1 to 5, a ball has $`x = 12t`$ and $`y = 16t - 5t^2`$.

1. How fast is it at the start?
2. When does it land?
3. How far away does it land?
4. How high does it get?
5. What's the equation of its path?
6. A ball rolls off a table that is 0.8 m high. How long does it fall, in seconds?
7. It rolled with 2 meters per second. How far from the table does it land?
8. Which other angle takes a ball as far as 25° does?
9. How far does a ball fly with 30 meters per second at 45°?

:::solution Answers
1. $`20`$ meters per second, from $`\sqrt{12^2 + 16^2}`$.
2. $`3.2`$ seconds, from $`16 = 5t`$.
3. $`38.4`$ meters
4. $`12.8`$ meters, at $`t = 1.6`$.
5. $`y = \frac{4}{3}x - \frac{5x^2}{144}`$
6. $`0.4`$, from $`5t^2 = 0.8`$.
7. $`0.8`$ meters
8. $`65^\circ`$, because $`\sin 50^\circ = \sin 130^\circ`$.
9. $`90`$ meters
:::

## Self-check

> [!CHECK]
> - Which of the two directions feels gravity?
> - Why is the highest point halfway in time?
> - What do 30° and 60° have in common?

## Checkpoint

Next, a point on a rolling wheel: [PC19](/tracks/precalculus/pc19-wheels-and-loops).
