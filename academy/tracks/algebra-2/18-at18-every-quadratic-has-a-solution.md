---
title: "AT18: Every quadratic equation has a solution"
group: "Unit 2: Complex numbers"
summary: The quadratic formula never fails any more. A negative number under the root simply gives an i.
---
## What you'll learn

- how to solve any quadratic equation
- what the discriminant says now
- what the solutions mean for the parabola

## The formula goes on

*Solve $`x^2 - 4x + 13 = 0`$.* Use the quadratic formula from [AL61](/tracks/algebra/al61-the-quadratic-formula):

```math
x = \frac{4 \pm \sqrt{(-4)^2 - 4 \cdot 1 \cdot 13}}{2} = \frac{4 \pm \sqrt{-36}}{2}
```

This is where you used to stop. Now $`\sqrt{-36}`$ is $`6i`$:

```math
x = \frac{4 \pm 6i}{2} = 2 \pm 3i
```

So the solutions are $`2 + 3i`$ and $`2 - 3i`$. Check the first one: $`(2 + 3i)^2 = -5 + 12i`$, and $`-5 + 12i - 8 - 12i + 13 = 0`$.

> [!PITFALL]
> Divide **both** parts. $`\frac{4 \pm 6i}{2}`$ is $`2 \pm 3i`$, and not $`2 \pm 6i`$.

## Or complete the square

With an even number in front of $`x`$, that's often faster:

```math
\begin{aligned}
x^2 - 4x + 13 &= 0 && \text{subtract 9} \\
x^2 - 4x + 4 &= -9 && \text{write the left side as a square} \\
(x - 2)^2 &= -9 && \text{take the root} \\
x - 2 &= \pm 3i && \text{add 2} \\
x &= 2 \pm 3i
\end{aligned}
```

## Three cases, and always a solution

| $`b^2 - 4ac`$ | Solutions |
|---|---|
| above 0 | two real numbers |
| 0 | one real number |
| below 0 | two complex numbers, conjugates of each other |

> **Every quadratic equation has a solution in the complex numbers.**

Why are the two conjugates? The formula has a real part, $`-\frac{b}{2a}`$, that's the same for both. The root adds a multiple of $`i`$ once with a plus, and once with a minus. That works as long as $`a`$, $`b`$ and $`c`$ are real.

## What the graph shows

The solutions of $`x^2 - 4x + 13 = 0`$ would be the zeros of the parabola $`y = x^2 - 4x + 13`$. But this parabola never meets the x-axis:

```graph
alt: A parabola that opens upward, with its vertex on the line x = 2 at a height you set with a slider. When the height is above 0, the parabola doesn't meet the x-axis.
title: y = (x - 2)² + c
x: -4..8
y: -6..14
xstep: 1
ystep: 2
slider c = 9 (-4..10 step 1)
y = (x - 2)^2 + c
point (2, c)
show "under the root" = -4c
```

There's no contradiction. The x-axis has only real numbers, and the zeros aren't real.

And yet, you can read them off. The real part, 2, is where the vertex lies. The imaginary part, 3, is the root of its height, 9. In general, $`(x - h)^2 + k = 0`$ gives $`x = h \pm i\sqrt{k}`$, when $`k`$ is positive.

## Practice

1. Solve $`x^2 - 2x + 5 = 0`$.
2. Solve $`x^2 + 6x + 10 = 0`$.
3. Solve $`x^2 - 8x + 25 = 0`$.
4. Solve $`x^2 + 2x + 3 = 0`$.
5. Solve $`2x^2 + 2x + 1 = 0`$.
6. Solve $`(x - 5)^2 = -4`$.
7. Solve $`x^2 = 6x - 9`$.
8. Solve $`x^2 + x + 1 = 0`$.
9. $`x^2 + bx + 20 = 0`$ has the solution $`4 + 2i`$. What's the other one?
10. The vertex of a parabola that opens upward is $`(3, 5)`$. Does $`f(x) = 0`$ have real solutions?

:::solution Answers
1. $`x = 1 + 2i \text{ or } x = 1 - 2i`$
2. $`x = -3 + i \text{ or } x = -3 - i`$
3. $`x = 4 + 3i \text{ or } x = 4 - 3i`$
4. $`x = -1 + i\sqrt{2} \text{ or } x = -1 - i\sqrt{2}`$
5. $`x = -\frac{1}{2} + \frac{i}{2} \text{ or } x = -\frac{1}{2} - \frac{i}{2}`$, from $`\frac{-2 \pm 2i}{4}`$.
6. $`x = 5 + 2i \text{ or } x = 5 - 2i`$
7. $`x = 3`$. The discriminant is 0.
8. $`x = -\frac{1}{2} + \frac{i\sqrt{3}}{2} \text{ or } x = -\frac{1}{2} - \frac{i\sqrt{3}}{2}`$
9. $`4 - 2i`$, the conjugate.
10. No. All of it lies above the x-axis, so the two solutions are complex.
:::

## Self-check

> [!CHECK]
> - What changes in the quadratic formula when the number under the root is negative?
> - Why do the two solutions have the same real part?
> - How do you see on a graph that the zeros aren't real?

## Checkpoint

These numbers aren't on the number line. So where are they? [AT19](/tracks/algebra-2/at19-a-plane-of-numbers).
