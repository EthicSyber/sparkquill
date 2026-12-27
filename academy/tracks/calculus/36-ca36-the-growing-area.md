---
title: "CA36: The growing area"
group: "Unit 3: Integrals"
summary: The area under a curve grows as fast as the curve is high.
---
## What you'll learn

- how an area can be a function
- why its derivative is the curve itself
- the first half of the fundamental theorem of calculus

## Let the edge move

Hold the left edge still and move the right edge $`x`$. The area under the curve changes with it, so it's a **function** of $`x`$:

```math
A(x) = \int_a^x f(t) \, dt
```

The variable inside is called $`t`$, because $`x`$ is already the place where the area ends.

```graph
alt: The curve y = t squared over 4 plus 1. The area under it from 0 to a movable edge b is filled. As b moves to the right, the area grows, and it grows faster where the curve is higher.
title: Move the edge: how fast does the area grow?
x: 0..5
y: -1..8
xstep: 1
ystep: 1
slider b = 2 (0..4 step 0.25)
y = x^2/4 + 1
area x^2/4 + 1 for 0..b
segment (b, 0) (b, b^2/4 + 1)
show "Height at the edge" = b^2/4 + 1
show "Area" = b^3/12 + b
```

## How fast does it grow?

Move the edge a tiny bit further, by $`h`$. The area gets a new strip. The strip is $`h`$ wide and about $`f(x)`$ high, so it adds about $`f(x) \cdot h`$:

```math
\frac{A(x + h) - A(x)}{h} \approx \frac{f(x) \cdot h}{h} = f(x)
```

The smaller $`h`$ is, the less the height changes within the strip. If $`f`$ has no jumps, the limit is exactly $`f(x)`$. That's the **fundamental theorem of calculus**, first half:

```math
\frac{d}{dx} \int_a^x f(t) \, dt = f(x)
```

**The area grows as fast as the curve is high.** Read it again, slowly. The two questions from [CA0](/tracks/calculus/ca00-two-questions), "how fast?" and "how much?", undo each other.

It also tells you that *every* function without jumps has an antiderivative: its area function. Even if nobody can write it down with the functions you know.

## Put it to work

*What's the derivative of $`\int_1^x \sqrt{1 + t^3} \, dt`$?* You can't find that antiderivative, and you don't have to:

```math
\frac{d}{dx} \int_1^x \sqrt{1 + t^3} \, dt = \sqrt{1 + x^3}
```

The lower limit doesn't matter. It only adds a number that never changes.

If the upper limit is a function of $`x`$, the chain rule adds its factor:

```math
\frac{d}{dx} \int_0^{x^2} \cos(t^3) \, dt = \cos(x^6) \cdot 2x
```

And if $`x`$ is at the bottom, flip first. That gives a minus sign: $`\frac{d}{dx} \int_x^4 e^{t^2} \, dt = -e^{x^2}`$.

> [!PITFALL]
> The $`t`$ is gone at the end. In the answer you put the **limit** in its place, so there's only $`x`$ left.

> [!TIP]
> [`diffint(cos(t^3), t, 0, x^2)`](/math#diffint%28cos%28t%5E3%29%2C%20t%2C%200%2C%20x%5E2%29) finds the derivative of an integral with $`x`$ in its limits.

## Practice

Take the derivative with respect to $`x`$.

1. $`\int_0^x t^4 \, dt`$
2. $`\int_3^x \sin(t^2) \, dt`$
3. $`\int_x^1 \ln(1 + t^2) \, dt`$
4. $`\int_0^{x^3} e^{t^2} \, dt`$
5. $`\int_0^{\sin x} \sqrt{1 - t^2} \, dt`$
6. $`\int_x^{2x} \dfrac{1}{t} \, dt`$ for $`x > 0`$

And two questions about $`A(x) = \int_0^x f(t) \, dt`$:

7. Where the curve $`f`$ is below the axis, does $`A`$ climb or fall?
8. $`f`$ goes from above the axis to below it at $`x = 3`$. What does $`A`$ have there?

:::solution Answers
1. $`x^4`$
2. $`\sin(x^2)`$
3. $`-\ln(1 + x^2)`$
4. $`3x^2 e^{x^6}`$
5. $`\cos x \cdot \sqrt{1 - \sin^2 x}`$
6. $`0`$, because $`\dfrac{2}{2x} - \dfrac{1}{x} = 0`$.
7. It falls. New strips count as negative.
8. A hill, because $`A' = f`$ changes from $`+`$ to $`-`$.
:::

## Self-check

> [!CHECK]
> - What does the last thin strip have to do with the slope of the area?
> - Why doesn't the lower limit matter?
> - Where does the factor $`2x`$ come from if the upper limit is $`x^2`$?

## Checkpoint

If area is the way back from a slope, you can use every antiderivative you know to find areas: [CA37](/tracks/calculus/ca37-two-values-are-enough).
