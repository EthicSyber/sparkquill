---
title: "CA81: Cooling down"
group: "Unit 6: Differential equations"
summary: The gap shrinks in proportion to itself. Coffee, falling stones and batteries all do that.
---
## What you'll learn

- Newton's law of cooling
- how to solve $`y' = k(y - a)`$ at a glance
- why falling things reach a top speed

## The gap counts

A hot cup cools fast at first, then more and more slowly, until it's as warm as the room. Newton's idea: what counts is the **gap** to the room.

*Coffee has 90°C, the room has 20°C.* With $`T`$ for the temperature:

```math
T' = -k(T - 20)
```

Call the gap $`g = T - 20`$. The 20 never changes, so $`g' = T'`$. And the equation is just $`g' = -kg`$. You know that one:

```math
T - 20 = C e^{-kt} \qquad T = 20 + C e^{-kt}
```

The start is $`T(0) = 90`$, so the gap starts with $`C = 70`$.

> **$`y' = k(y - a)`$ has the solutions $`y = a + C e^{kt}`$. The number $`C`$ is the gap at the start.**

## When can you drink it?

*After 5 minutes the coffee has 70°C. When does it have 40°C?* First, find $`k`$. The gap went from 70 to 50:

```math
50 = 70 e^{-5k} \qquad k = \frac{\ln 1.4}{5} \approx 0.0673
```

Now wait until the gap is 20:

```math
20 = 70 e^{-kt} \qquad t = \frac{\ln 3.5}{k} \approx 18.6
```

So after about 19 minutes.

```graph
alt: The temperature of a cup falls from 90 degrees toward a dashed line at 20 degrees. It passes 70 after 5 minutes and 40 after about 19 minutes. The start temperature can be moved. Even something cold ends up at 20 degrees.
title: Everything ends up as warm as the room
x: -3..45
y: -10..100
xstep: 10
ystep: 20
slider s = 90 (0..95 step 5)
slopes -0.0673(y - 20)
y = 20 + (s - 20)*e^(-0.0673x) for 0..45
dashed segment (0, 20) (45, 20) "room"
point (0, s)
```

Move the start below 20. A cold drink warms up by the same law.

## Top speed

A stone falls, and the air slows it down: the faster it is, the more. With 10 for gravity and $`v`$ for the velocity in meters per second:

```math
v' = 10 - 0.5v
```

Pull out the number in front of $`v`$, and the form is the same as before: $`v' = -0.5(v - 20)`$. So $`v = 20 + C e^{-0.5t}`$. If it starts at rest, $`v = 20 - 20e^{-0.5t}`$. It never gets faster than 20 meters per second.

You can read off this limit without solving anything. When nothing changes any more, $`v' = 0`$, so $`10 = 0.5v`$.

> [!PITFALL]
> Pull out the number first. $`y' = 6 - 2y`$ is $`-2(y - 3)`$, so it goes to 3, not to 6.

> [!TIP]
> [`T' = -0.1*(T - 20), T(0) = 90`](/math#T%27%20%3D%20-0.1%2A%28T%20-%2020%29%2C%20T%280%29%20%3D%2090) solves it with every step.

## Practice

Use $`t`$ for the time.

1. Solve $`y' = -2(y - 5)`$.
2. Solve $`y' = -(y - 10)`$ with $`y(0) = 4`$.
3. Solve $`y' = 6 - 2y`$ with $`y(0) = 0`$.
4. Solve $`y' = 3y + 12`$ with $`y(0) = 1`$.
5. Where does $`v' = 10 - 0.2v`$ go in the end?
6. Soup has 100°C, the kitchen 20°C. After 10 minutes, the soup has 60°C. How warm is it after 20 minutes?
7. A battery charges with $`q' = \dfrac{12 - q}{3}`$ and $`q(0) = 0`$. When is it half full? Write it exactly.
8. Milk at 5°C stands in a room with 25°C, and $`k = 0.1`$. Write its temperature as a function.

:::solution Answers
1. $`y = 5 + C e^{-2t}`$
2. $`y = 10 - 6e^{-t}`$
3. $`y = 3 - 3e^{-2t}`$
4. $`y = -4 + 5e^{3t}`$
5. To 50.
6. 40°C. The gap halves every 10 minutes: 80, 40, 20.
7. $`t = 3 \ln 2`$
8. $`T = 25 - 20e^{-0.1t}`$
:::

## Self-check

> [!CHECK]
> - What shrinks in proportion to itself when coffee cools?
> - How do you find the final value without solving?
> - What does $`C`$ mean here?

## Checkpoint

Nothing grows without end, not even rabbits: [CA82](/tracks/calculus/ca82-room-for-only-so-many).
