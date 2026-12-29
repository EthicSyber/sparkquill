---
title: "NM70: The spring that won't stop"
group: "Unit 5: Simulating motion"
summary: Euler's method makes energy out of nothing, and a spring shows it best.
---
## What you'll learn

- how to draw a motion as a path of place and speed
- why Euler's spring swings wider and wider
- how to check a simulation with the energy

## A spring without friction

A weight hangs on a spring. The farther it is from the middle, the harder the spring pulls back:

```math
x'' = -x
```

You know the answer from [CA88](/tracks/calculus/ca88-springs-and-swings): it swings forever, always equally wide. If you pull it to 1 and let go, it's at $`x = \cos t`$, and its speed is $`v = -\sin t`$.

Draw the place to the right and the speed up. Then the real motion is a **circle**, because $`x^2 + v^2 = 1`$ at every moment. One swing is one turn.

## What Euler does

Both rules at once, with the old values:

- new $`x = x + h \cdot v`$
- new $`v = v - h \cdot x`$

```graph
alt: A circle around the origin with the radius 1, and 21 straight steps of Euler's method. They start on the circle at (1, 0) and spiral out to a distance of about 2.5.
title: Place to the right, speed up: one turn with Euler
x: -2.6..2.8
y: -2.8..2.4
size: equal
curve (cos(t), sin(t)) for t in 0..2pi
segment (1, 0) (1, -0.3)
segment (1, -0.3) (0.91, -0.6)
segment (0.91, -0.6) (0.73, -0.873)
segment (0.73, -0.873) (0.4681, -1.092)
segment (0.4681, -1.092) (0.1405, -1.2324)
segment (0.1405, -1.2324) (-0.2292, -1.2746)
segment (-0.2292, -1.2746) (-0.6116, -1.2058)
segment (-0.6116, -1.2058) (-0.9733, -1.0223)
segment (-0.9733, -1.0223) (-1.28, -0.7303)
segment (-1.28, -0.7303) (-1.4991, -0.3463)
segment (-1.4991, -0.3463) (-1.603, 0.1034)
segment (-1.603, 0.1034) (-1.572, 0.5843)
segment (-1.572, 0.5843) (-1.3967, 1.0559)
segment (-1.3967, 1.0559) (-1.0799, 1.475)
segment (-1.0799, 1.475) (-0.6374, 1.7989)
segment (-0.6374, 1.7989) (-0.0978, 1.9902)
segment (-0.0978, 1.9902) (0.4993, 2.0195)
segment (0.4993, 2.0195) (1.1051, 1.8697)
segment (1.1051, 1.8697) (1.6661, 1.5382)
segment (1.6661, 1.5382) (2.1275, 1.0383)
segment (2.1275, 1.0383) (2.439, 0.4001)
point (1, 0)
hollow point (2.439, 0.4001)
```

Here $`h`$ is 0.3. After one turn, the weight swings about 2.5 times as wide as at the start. Nobody pushed it!

The reason is easy to see. Each step goes straight, along the tangent. And a tangent leaves the circle to the **outside**. Every time.

## Count the energy

The energy of this spring is $`\frac{x^2 + v^2}{2}`$. Put in Euler's step, and multiply it out:

```math
(x + h v)^2 + (v - h x)^2 = (1 + h^2)(x^2 + v^2)
```

The mixed terms cancel. So **each step multiplies the energy by $`1 + h^2`$**. That's always more than 1. A smaller step makes it slower, but it never stops. It grows like money in a bank:

| Step | Energy after one step | After 100 steps |
|---|---|---|
| $`0.1`$ | $`1.01`$ | $`2.7`$ |
| $`0.01`$ | $`1.0001`$ | $`1.01`$ |

## Better methods

RK4 is much better. But it's not perfect: here, it **loses** a tiny bit of energy in each step, about $`\frac{h^6}{72}`$ of it. For a few hundred turns, nobody cares. For the solar system over a billion years, it matters. Planets would slowly fall into the sun.

The next lesson has a trick that costs no more than Euler's method, and with it, the energy never runs away.

## The energy is a free check

You can't see errors in a table of places. But you can compute the energy at the start and at the end. If something should stay the same, **check that it does**. Other things that often stay the same are the number of people, the mass, or the sum of all probabilities.

> [!PITFALL]
> A simulation that runs away doesn't mean that the real thing runs away. First check the energy, and try half the step.

> [!TIP]
> `energyrace(-x, (x, 1, 0), 2pi, 20)` ([try it](/math#energyrace%28-x%2C%20%28x%2C%201%2C%200%29%2C%202pi%2C%2020%29)) does one turn with four methods, and shows how much energy each one has won or lost.

## Practice

For questions 1 to 4, start at $`x = 1`$ and $`v = 0`$, and take Euler's steps with $`h = 0.5`$.

1. What are $`x`$ and $`v`$ after the first step?
2. What are they after the second step?
3. What's $`x^2 + v^2`$ after the first step?
4. What is it after the second step?
5. By what does a step with $`h = 0.2`$ multiply the energy?
6. A step wins 1% of energy. By how much does a step with half the width win?
7. Backward steps go the other way and multiply the energy by $`\frac{1}{1 + h^2}`$. What's that for $`h = 0.5`$?
8. What does such a spring do?
9. A real spring starts with an energy of 3. What's its energy after 1,000 swings without friction?

:::solution Answers
1. $`x = 1`$ and $`v = -0.5`$
2. $`x = 0.75`$ and $`v = -1`$
3. $`1.25`$. $`1^2 + 0.5^2 = 1.25`$
4. $`1.5625`$. $`0.75^2 + 1^2 = 1.5625`$, and that's $`1.25^2`$.
5. $`1.04`$. $`1 + 0.2^2 = 1.04`$
6. 0.25%, because the step is squared.
7. $`0.8`$. $`\frac{1}{1.25} = 0.8`$
8. It fades, as if there were friction. But there isn't any.
9. $`3`$. Nothing gets lost.
:::

## Self-check

> [!CHECK]
> - Which shape does the real motion have in the picture of place and speed?
> - By what does Euler's step multiply the energy?
> - How can the energy help you to find mistakes?
