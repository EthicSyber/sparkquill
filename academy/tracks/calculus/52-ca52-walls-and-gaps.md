---
title: "CA52: Walls and gaps"
group: "Unit 4: More ways to integrate"
summary: Next to a wall, look at the limit. Never step across it.
---
## What you'll learn

- how to handle a function that goes to infinity between the limits
- why a gap in the middle needs a cut
- how to spot these integrals, because nobody warns you

## A wall at the edge

$`y = \frac{1}{\sqrt{x}}`$ has no value at 0. Next to it, the curve climbs without end. *Is there an area from 0 to 1 anyway?* Start a little to the right, at $`a`$, and then let $`a`$ move toward 0:

```math
\int_0^1 \frac{1}{\sqrt{x}} \, dx = \lim_{a \to 0} \left[2\sqrt{x}\right]_a^1 = \lim_{a \to 0} \left(2 - 2\sqrt{a}\right) = 2
```

The shape is infinitely high, but its area is exactly 2. It gets thin fast enough.

```graph
alt: The curve 1 over the root of x. Near 0 it climbs out of the picture. The colored area below it from 0 to 1 is infinitely high, and still it's only 2.
title: Infinitely high, and only 2 in all
x: -0.4..3.4
y: -0.4..5
xstep: 1
ystep: 1
y = 1/sqrt(x) for 0.04..3.4
area 1/sqrt(x) for 0.04..1
dashed segment (1, 0) (1, 1)
point (1, 1)
```

Try the same with $`\frac{1}{x}`$: $`\int_a^1 \frac{1}{x} \, dx = -\ln a`$, and that grows without end. This one diverges. At a wall, the rule for the exponents is the other way around:

> **$`\int_0^1 \frac{1}{x^p} \, dx`$ converges if $`p < 1`$, and then it's $`\frac{1}{1 - p}`$. If $`p \ge 1`$, it diverges.**

The logarithm goes down to $`-\infty`$ at 0. Its area converges as well:

```math
\int_0^1 \ln x \, dx = \left[x \ln x - x\right]_0^1 = -1 - 0 = -1
```

For the value at 0 you need the limit of $`x \ln x`$. It's 0, as you saw in [CA27](/tracks/calculus/ca27-when-limits-fight).

## A gap in the middle

In [CA37](/tracks/calculus/ca37-two-values-are-enough), $`\int_{-1}^1 \frac{1}{x^2} \, dx`$ seemed to be $`-2`$, even though the curve is above the axis everywhere. Now you can say what's going on. The gap is at 0, so **cut there**, and look at each side alone:

```math
\int_0^1 \frac{1}{x^2} \, dx = \lim_{a \to 0} \left(\frac{1}{a} - 1\right) = \infty
```

One infinite side is enough. The integral diverges. Somebody who only puts in the two limits jumps over the gap and gets nonsense.

A cut can also go well. In the next one, both halves are 2, so the whole is 4:

```math
\int_{-1}^1 \frac{1}{\sqrt{|x|}} \, dx = 2 + 2 = 4
```

## They don't tell you

An integral up to infinity has a sign on it. A wall doesn't. $`\int_0^3 \frac{1}{x - 2} \, dx`$ looks harmless, and it diverges. So before you put in any limits, ask:

- Is there a **bottom of a fraction** that's 0 somewhere between the limits, or at one of them?
- Is there a **logarithm** of 0?
- Is there a **tangent**, and a quarter turn between the limits?

> [!PITFALL]
> $`\int_{-1}^1 \frac{1}{x} \, dx`$ isn't 0, even though the function is odd. The two sides are $`-\infty`$ and $`\infty`$, and they don't cancel. Mirrors only work if each half has an area ([CA35](/tracks/calculus/ca35-cut-flip-and-mirror)).

> [!TIP]
> [`integrate(1/sqrt(x), 0, 1)`](/math#integrate%281%2Fsqrt%28x%29%2C%200%2C%201%29) takes the limit for you, and [`integrate(1/x^2, -1, 1)`](/math#integrate%281%2Fx%5E2%2C%20-1%2C%201%29) tells you that there's no such area.

## Practice

Write "diverges" if there's no number.

1. $`\int_0^9 \dfrac{1}{\sqrt{x}} \, dx`$
2. $`\int_0^1 \dfrac{1}{x^{3/2}} \, dx`$
3. $`\int_0^1 x \ln x \, dx`$
4. $`\int_0^2 \dfrac{1}{\sqrt{2 - x}} \, dx`$
5. $`\int_0^3 \dfrac{1}{\sqrt{9 - x^2}} \, dx`$
6. $`\int_0^{\pi/2} \tan x \, dx`$
7. $`\int_0^2 \dfrac{1}{(x - 1)^2} \, dx`$
8. $`\int_0^1 \dfrac{1}{x^{0.9}} \, dx`$

:::solution Answers
1. $`6`$
2. It diverges, because the exponent is larger than 1.
3. $`-\dfrac{1}{4}`$
4. $`2\sqrt{2}`$
5. $`\dfrac{\pi}{2}`$
6. It diverges. There's a wall at the upper limit.
7. It diverges. The gap is in the middle, at 1.
8. $`10`$
:::

## Self-check

> [!CHECK]
> - What do you check before you put in the limits?
> - What do you do with a gap between the limits?
> - Which exponents converge at a wall, and which ones far out?

## Checkpoint

You can integrate nearly everything now. Time to build something with it: [CA53](/tracks/calculus/ca53-slice-by-slice).
