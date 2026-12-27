---
title: "PC51: A slope for every place"
group: "Unit 4: Limits and rates of change"
summary: Do the limit once with x, and you get a new function that knows all the slopes.
---
## What you'll learn

- what a derivative is
- how to find it for powers, $`\frac{1}{x}`$ and $`\sqrt{x}`$
- where a function has no slope

## Leave the x in

You've found the slope of $`x^2`$ at 1, at 2 and at 3: it was 2, 4 and 6. There's a pattern. Instead of a number, use $`x`$ itself:

```math
\begin{aligned}
\frac{(x + h)^2 - x^2}{h} &= \frac{2xh + h^2}{h} \\
&= 2x + h
\end{aligned}
```

Let $`h`$ go to 0, and $`x`$ stays where it is. The slope at every place is $`2x`$.

> **The derivative of $`f`$ is the function** $`f'(x) = \lim_{h \to 0} \dfrac{f(x + h) - f(x)}{h}`$**. It tells you the slope of $`f`$ at every place.**

```graph
alt: The parabola y = x² with a tangent at a movable place a, and the dashed straight line y = 2x. The point on the straight line shows the slope of the tangent.
title: The curve, and the line that knows its slopes
x: -3..3
y: -6..9
xstep: 1
ystep: 1
slider a = 1 (-2.5..2.5 step 0.25)
y = x^2
point (a, a^2)
line (a, a^2) (a + 1, a^2 + 2a)
dashed line (0, 0) (1, 2)
point (a, 2a)
show "slope at a" = 2a
```

Left of 0, the derivative is negative, and the parabola falls. Right of 0, it's positive, and the parabola rises. At 0 it's 0, and there's the vertex. **You can read from the derivative what the function does.**

## Three more

**The cube.** From Pascal's triangle ([AT60](/tracks/algebra-2/at60-pascals-triangle)) you know $`(x + h)^3 = x^3 + 3x^2 h + 3x h^2 + h^3`$:

```math
\frac{(x + h)^3 - x^3}{h} = 3x^2 + 3xh + h^2
```

So the derivative of $`x^3`$ is $`3x^2`$.

**One over x.** Write it as one fraction first:

```math
\frac{\frac{1}{x + h} - \frac{1}{x}}{h} = \frac{\frac{-h}{x(x + h)}}{h} = \frac{-1}{x(x + h)}
```

So the derivative of $`\frac{1}{x}`$ is $`-\frac{1}{x^2}`$.

**The root.** Use the conjugate:

```math
\frac{\sqrt{x + h} - \sqrt{x}}{h} = \frac{1}{\sqrt{x + h} + \sqrt{x}}
```

So the derivative of $`\sqrt{x}`$ is $`\frac{1}{2\sqrt{x}}`$.

| $`f(x)`$ | $`x`$ | $`x^2`$ | $`x^3`$ | $`\frac{1}{x} = x^{-1}`$ | $`\sqrt{x} = x^{\frac{1}{2}}`$ |
|---|---|---|---|---|---|
| $`f'(x)`$ | 1 | $`2x`$ | $`3x^2`$ | $`-x^{-2}`$ | $`\frac{1}{2} x^{-\frac{1}{2}}`$ |

Do you see it? The exponent comes to the front, and then it gets 1 smaller. Calculus starts with proving that this always works.

## Sums and numbers in front

They behave as you'd hope, because limits do. The derivative of $`4x^2 + 3x - 7`$ is $`4 \cdot 2x + 3 \cdot 1 - 0 = 8x + 3`$. The $`-7`$ only moves the graph down, and that doesn't change any slope.

## No slope

A derivative is a limit, and a limit doesn't always exist. $`|x|`$ has a corner at 0: from the left the slope is $`-1`$, and from the right it's 1. So it has no slope there. The same happens at a gap, and wherever the tangent stands upright.

> [!PITFALL]
> Continuous isn't enough. $`|x|`$ is continuous at 0, and still it has no slope there. The other way around it works: where there's a slope, there's no gap.

> [!TIP]
> [`diffquotient(x^3 - 2x)`](/math#diffquotient%28x%5E3%20-%202x%29) shows the way with the limit, and `diff(x^3 - 2x)` gives you the result at once.

## Practice

Find the derivative in problems 1 to 6.

1. $`f(x) = 5x`$
2. $`f(x) = x^2 + 3x`$
3. $`f(x) = 3x^2 - 4`$
4. $`f(x) = x^3 - 2x`$
5. $`f(x) = \frac{4}{x}`$
6. $`f(x) = 6\sqrt{x}`$
7. $`f(x) = x^3`$. What's $`f'(2)`$?
8. Where does $`f(x) = x^2 - 10x`$ have the slope 0?
9. Does $`|x - 3|`$ have a slope at 3?

:::solution Answers
1. $`5`$
2. $`2x + 3`$
3. $`6x`$
4. $`3x^2 - 2`$
5. $`-\dfrac{4}{x^2}`$
6. $`\dfrac{3}{\sqrt{x}}`$
7. $`12`$
8. At $`x = 5`$
9. No, it has a corner there.
:::

## Self-check

> [!CHECK]
> - What does the derivative of a function tell you?
> - What does a positive derivative mean for the graph?
> - Where does a function have no slope?

## Checkpoint

Limits can do one more thing. They measure what has no straight edge: [PC52](/tracks/precalculus/pc52-area-under-a-curve).
