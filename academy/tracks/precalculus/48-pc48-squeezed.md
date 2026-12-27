---
title: "PC48: Squeezed"
group: "Unit 4: Limits and rates of change"
summary: Trap a function between two others, and it has to go where they go.
---
## What you'll learn

- what the squeeze theorem says
- why $`\frac{\sin x}{x}`$ goes to 1
- how to use it for other limits with sines

## Between two police officers

Two officers walk someone to the station, one on each side. When both officers are at the station, so is the person in the middle.

> **Squeeze theorem:** if $`g(x) \le f(x) \le h(x)`$ close to $`a`$, and $`g`$ and $`h`$ both go to $`L`$, then $`f`$ goes to $`L`$, too.

*What's $`\lim_{x \to 0} x^2 \sin \frac{1}{x}`$?* The sine goes up and down like mad, but it stays between $`-1`$ and 1. So

```math
-x^2 \le x^2 \sin \frac{1}{x} \le x^2
```

Both ends go to 0. So the middle does, too.

```graph
alt: A wave that gets faster and flatter close to 0. It always stays between the two dashed parabolas x² and -x², which meet at 0.
title: No way out
x: -0.6..0.6
y: -0.3..0.3
xstep: 0.2
ystep: 0.1
y = x^2*sin(1/x) for -0.6..-0.01
y = x^2*sin(1/x) for 0.01..0.6
dashed curve (t, t^2) for t in -0.6..0.6
dashed curve (t, -t^2) for t in -0.6..0.6
```

The same idea works far out: $`\frac{\sin x}{x}`$ is between $`-\frac{1}{x}`$ and $`\frac{1}{x}`$, so it goes to 0 as $`x \to \infty`$.

## The most important one

$`\frac{\sin x}{x}`$ at 0 says $`\frac{0}{0}`$. There's nothing to factor and no root. The table says: 0.9983 at 0.1, and 0.99998 at 0.01. Let's prove that it goes to 1.

Draw an angle $`x`$, in radians, into the unit circle, and compare three areas:

```graph
alt: A quarter of the unit circle with an angle x. The small triangle lies inside the sector, and the sector lies inside the large right triangle, whose upright side touches the circle at (1, 0). A slider changes the angle.
title: Three areas, one inside the other
size: equal

x: -0.2..1.5
y: -0.2..1.5
xstep: 0.5
ystep: 0.5
slider a = 0.8 (0.2..0.95 step 0.05)
curve (cos(t), sin(t)) for t in 0..pi/2
polygon (0, 0) (1, 0) (cos(a), sin(a))
segment (0, 0) (1, tan(a))
segment (1, 0) (1, tan(a))
show "small triangle" = sin(a)/2
show "sector" = a/2
show "large triangle" = tan(a)/2
```

| Shape | Area |
|---|---|
| small triangle | $`\frac{1}{2} \sin x`$ |
| sector | $`\frac{1}{2} x`$ |
| large triangle | $`\frac{1}{2} \tan x`$ |

Each lies inside the next one, so $`\sin x < x < \tan x`$. Divide by $`\sin x`$, and turn the fractions over:

```math
\cos x < \frac{\sin x}{x} < 1
```

At 0, the left side goes to 1, and the right side is 1. Squeezed:

> $`\lim_{x \to 0} \dfrac{\sin x}{x} = 1`$

For small angles, $`\sin x`$ and $`x`$ are nearly the same. That's what makes the formulas for pendulums and lenses so simple.

> [!PITFALL]
> This is only true in **radians**. In degrees, the limit is $`\frac{\pi}{180}`$. It's the reason why calculus always uses radians.

## Use it

Make the inside of the sine appear below as well:

```math
\lim_{x \to 0} \frac{\sin 5x}{x} = \lim_{x \to 0} 5 \cdot \frac{\sin 5x}{5x} = 5
```

And with the conjugate and $`1 - \cos^2 x = \sin^2 x`$:

```math
\begin{aligned}
\frac{1 - \cos x}{x} &= \frac{1 - \cos^2 x}{x(1 + \cos x)} \\
&= \frac{\sin x}{x} \cdot \frac{\sin x}{1 + \cos x}
\end{aligned}
```

The first factor goes to 1, and the second one to $`\frac{0}{2} = 0`$. So $`\frac{1 - \cos x}{x}`$ goes to 0.

## Practice

1. $`\lim_{x \to 0} \dfrac{\sin 3x}{x}`$
2. $`\lim_{x \to 0} \dfrac{\sin x}{4x}`$
3. $`\lim_{x \to 0} \dfrac{\sin 6x}{2x}`$
4. $`\lim_{x \to 0} \dfrac{\sin 2x}{\sin 7x}`$
5. $`\lim_{x \to 0} \dfrac{\tan x}{x}`$
6. $`\lim_{x \to 0} x \cos \dfrac{1}{x}`$
7. $`4 - x^2 \le f(x) \le 4 + x^2`$ for every $`x`$. What's the limit of $`f`$ at 0?
8. $`\lim_{x \to \infty} \dfrac{\cos x}{x^2}`$
9. $`\lim_{x \to 0} \dfrac{1 - \cos x}{x^2}`$

:::solution Answers
1. $`3`$
2. $`\dfrac{1}{4}`$
3. $`3`$
4. $`\dfrac{2}{7}`$
5. $`1`$, because $`\cos x`$ goes to 1.
6. $`0`$
7. $`4`$
8. $`0`$
9. $`\dfrac{1}{2}`$. It's $`\left(\frac{\sin x}{x}\right)^2 \cdot \frac{1}{1 + \cos x}`$.
:::

## Self-check

> [!CHECK]
> - What do the two outer functions have to do?
> - Which three areas prove the famous limit?
> - Why do you need radians?

## Checkpoint

You have all the tools now. Time to use them for what they were invented for: [PC49](/tracks/precalculus/pc49-how-fast-right-now).
