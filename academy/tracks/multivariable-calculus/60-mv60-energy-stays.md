---
title: "MV60: Energy stays"
group: "Unit 4: Curves and vector fields"
summary: Work changes the speed, and a potential keeps the books.
---
## What you'll learn

- how work and speed belong together
- why energy is conserved in a gradient field
- why there is no machine that runs forever

## Work makes speed

A force $`\vec{F}`$ moves a mass $`m`$, and nothing else pushes. Then $`\vec{F} = m\vec{a}`$, and the work along the path is

```math
\int_C \vec{F} \cdot d\vec{r} = \int_a^b m\vec{a} \cdot \vec{v} \, dt
```

But $`\vec{a} \cdot \vec{v}`$ is the derivative of $`\frac{1}{2}|\vec{v}|^2`$, by the product rule ([MV49](/tracks/multivariable-calculus/mv49-which-way-how-fast)). So the integral is a difference:

> **Work is the change of $`\frac{1}{2}mv^2`$, the energy of motion.**

It doesn't matter how complicated the path is. Nobody has to know it.

## Energy of the place

If the force is a gradient, $`\vec{F} = \nabla f`$, the same work is also $`f(B) - f(A)`$ ([MV57](/tracks/multivariable-calculus/mv57-only-the-ends-count)). In physics, people like to turn the sign around and write $`U = -f`$, the **potential energy**. Then

```math
\frac{1}{2}mv_A^2 + U_A = \frac{1}{2}mv_B^2 + U_B
```

The sum is the same everywhere. What you lose in height, you win in speed. That's where the name "conservative" comes from: the energy is conserved.

**Gravity.** Close to the ground, the force is $`(0, -mg)`$, with $`g \approx 10`$ meters per second squared. So $`f = -mgy`$ and $`U = mgy`$. A car on a roller coaster starts at rest at 20 m. At the bottom, $`\frac{1}{2}mv^2 = mg \cdot 20`$, so $`v^2 = 400`$ and $`v = 20`$ meters per second. The mass cancels out, and so does the shape of the track.

```graph
alt: A roller coaster track that starts at 20 meters. A slider moves a car along it. Its height and its speed are shown: the lower, the faster.
title: From 20 meters, at rest
x: -0.5..10.5
y: -2..23
slider b = 2 (0..10 step 0.1)
curve (t, (1 + cos(t))*(10 - 0.35t)) for t in 0..10
point (b, (1 + cos(b))*(10 - 0.35b))
show "height" = (1 + cos(b))*(10 - 0.35b)
show "speed" = sqrt(400 - 20*(1 + cos(b))*(10 - 0.35b))
```

## Far away from Earth

Between planets, gravity gets weaker with the square of the distance. It's the gradient of $`f = \frac{k}{r}`$, with $`r = \sqrt{x^2 + y^2 + z^2}`$. A rocket needs a certain work to leave the Earth, and it's finite, even if it goes on forever: $`\frac{k}{r} - 0`$. The speed for that, about 11.2 km per second, is the escape velocity.

## No machine runs forever

In a gradient field, every loop gives 0. Water that runs down a hill can turn a wheel. But to do it again, it has to get back up, and that costs exactly as much. No clever path helps.

**Friction** is different. It always points against your velocity, so every step costs something, and a longer way costs more. Friction is no gradient. The energy becomes heat.

> [!PITFALL]
> The potential energy has a **minus**: $`\vec{F} = -\nabla U`$. Things roll to where $`U`$ is small. In math books, the potential $`f`$ usually comes without the minus. Look which one is meant.

> [!TIP]
> `potential((-x/(x^2 + y^2 + z^2)^(3/2), -y/(x^2 + y^2 + z^2)^(3/2), -z/(x^2 + y^2 + z^2)^(3/2)))` ([try it](/math#potential%28%28-x%2F%28x%5E2%20%2B%20y%5E2%20%2B%20z%5E2%29%5E%283%2F2%29%2C%20-y%2F%28x%5E2%20%2B%20y%5E2%20%2B%20z%5E2%29%5E%283%2F2%29%2C%20-z%2F%28x%5E2%20%2B%20y%5E2%20%2B%20z%5E2%29%5E%283%2F2%29%29%29)) finds the potential of gravity.

## Practice

Use $`g = 10`$, meters, seconds and kilograms.

1. A stone falls 5 m from rest. How fast is it?
2. You lift 2 kg by 3 m. How much work does gravity do?
3. How large is the potential energy $`mgy`$ of 2 kg at the height 3?
4. A mass of 2 kg moves with 3 m/s. How large is its energy of motion?
5. A roller coaster starts at rest at 20 m. How fast is it at the height 15 m?
6. It goes on to a hill with 20 m. How fast is it at the top?
7. A spring pulls back with $`F = -4x`$. What's its potential energy $`U`$, with 0 at the origin?
8. $`f = \frac{1}{r}`$. How much work does $`\nabla f`$ do from $`(3, 4, 0)`$ to $`(0, 0, 1)`$?
9. Can the work of friction around a loop be 0, if you really move? Yes or no?

:::solution Answers
1. $`10`$. $`\frac{1}{2}v^2 = 10 \cdot 5`$
2. $`-60`$. The force points down, and the way goes up.
3. $`60`$
4. $`9`$. $`\frac{1}{2} \cdot 2 \cdot 9`$
5. $`10`$. It has lost 5 m, like the stone.
6. $`0`$. It just about gets there.
7. $`2x^2`$. The derivative is $`4x`$, and the minus comes with $`F = -U'`$.
8. $`\frac{4}{5}`$. $`1 - \frac{1}{5}`$
9. No. It works against you all the way.
:::

## Self-check

> [!CHECK]
> - What does work change?
> - Why does the shape of the track not matter for the speed at the bottom?
> - Which force is no gradient, and how do you notice it?

## Checkpoint

A field can do more than push. It can spread out, and it can spin. First the spreading: [MV61](/tracks/multivariable-calculus/mv61-sources-and-sinks).
