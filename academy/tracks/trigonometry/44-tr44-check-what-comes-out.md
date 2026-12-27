---
title: "TR44: Check what comes out"
group: "Unit 4: Inverse functions and equations"
summary: Squaring makes an equation solvable, and it can bring in solutions that aren't any.
---
## What you'll learn

- how squaring helps, and what it costs
- how to solve $`a\sin x + b\cos x = c`$ without that risk
- why an equation with a tangent needs a second look

## Square both sides

*Solve $`\sin x + \cos x = 1`$ for $`0 \le x < 2\pi`$.* Square both sides. Pythagoras takes away two of the three terms:

```math
\begin{aligned}
(\sin x + \cos x)^2 &= 1 && \text{squared} \\
\sin^2 x + 2\sin x \cos x + \cos^2 x &= 1 && \text{multiply out} \\
2\sin x \cos x &= 0 && \text{Pythagoras} \\
\sin x = 0 &\text{ or } \cos x = 0 && \text{one factor is 0}
\end{aligned}
```

That gives four candidates. But squaring turns $`-1 = 1`$ into $`1 = 1`$, so some of them may be false, just as with roots in [AT35](/tracks/algebra-2/at35-equations-with-roots). Put each one into the **original** equation:

| $`x`$ | $`\sin x + \cos x`$ | Is it 1? |
|---|---|---|
| $`0`$ | $`0 + 1`$ | yes |
| $`\frac{\pi}{2}`$ | $`1 + 0`$ | yes |
| $`\pi`$ | $`0 - 1`$ | no |
| $`\frac{3\pi}{2}`$ | $`-1 + 0`$ | no |

Only 0 and $`\frac{\pi}{2}`$ are solutions.

> **After squaring, check every candidate in the first equation.**

## The way without risk

In [TR34](/tracks/trigonometry/tr34-two-waves-become-one), a sine and a cosine with the same period became **one** wave. The sum $`\sin x + \cos x`$ is $`\sqrt{2}\sin\left(x + \frac{\pi}{4}\right)`$. Then nothing has to be squared:

```math
\begin{aligned}
\sqrt{2}\sin\left(x + \frac{\pi}{4}\right) &= 1 && \text{one wave} \\
\sin\left(x + \frac{\pi}{4}\right) &= \frac{\sqrt{2}}{2} && \text{divide by } \sqrt{2} \\
x + \frac{\pi}{4} &= \frac{\pi}{4} + 2\pi n && \text{the first angle} \\
x + \frac{\pi}{4} &= \frac{3\pi}{4} + 2\pi n && \text{the second one} \\
x &= 2\pi n && \text{subtract } \frac{\pi}{4} \\
x &= \frac{\pi}{2} + 2\pi n
\end{aligned}
```

This way, you also see at once whether there's a solution at all. The wave $`3\sin x + 4\cos x`$ has the amplitude 5. So $`3\sin x + 4\cos x = 6`$ has none:

```graph
alt: The wave y = 3 sin x plus 4 cos x, which swings between -5 and 5, and a level dashed line that a slider moves up and down. Above 5, the line doesn't meet the wave.
title: y = 3 sin(x) + 4 cos(x) and y = c
x: -0.5..9.5
y: -8..8
xstep: pi/2
ystep: 2
slider c = 6 (-7..7 step 1)
y = 3sin(x) + 4cos(x)
dashed line (0, c) (1, c)
```

**$`a\sin x + b\cos x = c`$ has a solution only if $`c`$ isn't beyond the amplitude:**

```math
-\sqrt{a^2 + b^2} \le c \le \sqrt{a^2 + b^2}
```

## Places without a value

*Solve $`\frac{\sin x}{\tan x} = 1`$.* Shorten the left side, and $`\cos x = 1`$ is left. So it's $`x = 2\pi n`$? Try it: at 0, the tangent is 0, and you can't divide by it. The equation has **no solution**.

The [math tools](/math#solve%28sec%28x%29%20+%20tan%28x%29%20=%201%29) check that for you. Look at the last step of `solve(sec(x) + tan(x) = 1)`.

> [!PITFALL]
> If the equation has a tangent, a secant or a fraction in it, look at the places where one of them has no value. A solution can't be there.

## When do you have to check?

| You did this | Check? |
|---|---|
| add, subtract, divide by a number | no |
| used an identity such as Pythagoras | no |
| squared both sides | **yes** |
| cancelled something in a fraction, or used $`\tan x`$ | **yes**, for places without a value |

## Practice

1. Solve $`\sin x - \cos x = 1`$ for $`0 \le x < 2\pi`$.
2. Solve $`\sin x + \cos x = \sqrt{2}`$ for $`0 \le x < 2\pi`$.
3. Solve $`\sqrt{3}\sin x + \cos x = 1`$ for $`0 \le x < 2\pi`$.
4. Solve $`\sin x + \sqrt{3}\cos x = 1`$ for $`0 \le x < 2\pi`$.
5. Solve $`1 + \cos x = \sin x`$ for $`0 \le x < 2\pi`$.
6. How many solutions does $`5\sin x + 12\cos x = 14`$ have?
7. Solve $`\sec x + \tan x = 1`$ for $`0 \le x < 2\pi`$.
8. What's the largest $`c`$ for which $`8\sin x + 6\cos x = c`$ has a solution?

:::solution Answers
1. $`x = \frac{\pi}{2}`$ or $`x = \pi`$
2. $`x = \frac{\pi}{4}`$, at the top of the wave.
3. $`x = 0`$ or $`x = \frac{2\pi}{3}`$, from $`2\sin\left(x + \frac{\pi}{6}\right) = 1`$.
4. $`x = \frac{\pi}{2}`$ or $`x = \frac{11\pi}{6}`$, from $`2\sin\left(x + \frac{\pi}{3}\right) = 1`$.
5. $`x = \frac{\pi}{2}`$ or $`x = \pi`$
6. $`0`$, because the amplitude is 13.
7. $`x = 0`$. The candidate $`\frac{\pi}{2}`$ is out, because the tangent has no value there.
8. $`10`$, the amplitude.
:::

## Self-check

> [!CHECK]
> - Why can squaring bring in false solutions?
> - How do you solve $`a\sin x + b\cos x = c`$ without squaring?
> - In which equations do you look for places without a value?

## Checkpoint

You can find every place where a wave has a certain height. Where is it **above** that height? [TR45](/tracks/trigonometry/tr45-above-the-line).
