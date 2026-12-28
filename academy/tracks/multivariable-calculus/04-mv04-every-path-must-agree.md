---
title: "MV4: Every path must agree"
group: "Unit 1: Surfaces and slopes"
summary: A limit in the plane has to be the same from every direction, and there are endlessly many of them.
---
## What you'll learn

- what a limit means for two letters
- how to show that there's none
- how to prove that there's one

## Two sides are not enough

On a line, you can come to a place from the left or from the right. If both sides agree, there's a limit ([PC40](/tracks/precalculus/pc40-from-two-sides)). In the plane, you can come from the north, from the south-west, in a spiral or along a parabola.

> **$`\lim_{(x, y) \to (a, b)} f(x, y) = L`$ means: $`f(x, y)`$ gets as close to $`L`$ as you like, as soon as $`(x, y)`$ is close enough to $`(a, b)`$. It doesn't matter how you get there.**

Most of the time, it's easy. If the function is made of the usual parts and has a value there, put in the numbers. That's still what **continuous** means: no jumps and no holes.

```math
\lim_{(x, y) \to (2, 1)} (x^2 + 3y) = 4 + 3 = 7
```

## Two paths that disagree

It gets interesting where you'd have to divide zero by zero. Look at

```math
f(x, y) = \frac{xy}{x^2 + y^2}
```

near $`(0, 0)`$. Try a few paths:

- Along the x-axis, $`y = 0`$, so $`f = 0`$ all the way.
- Along the y-axis, $`f = 0`$ as well.
- Along $`y = x`$, you get $`\frac{x^2}{2x^2} = \frac{1}{2}`$ all the way.

So on one path, the values go to 0, and on another one to $`\frac{1}{2}`$. **There's no limit.** All straight lines at once, with $`y = mx`$:

```math
\frac{x \cdot mx}{x^2 + m^2 x^2} = \frac{m}{1 + m^2}
```

The $`x`$ has canceled, and the $`m`$ is still there. Every direction has a height of its own, and around the origin, the surface twists like a spiral staircase:

```graph
alt: The surface of xy/(x² + y²) around the origin: along each direction it has another height, so the heights at the middle don't fit together.
slider a = 35 (0..360 step 5)
view: a, 25, 1.5
x: -2.9..2.9
y: -1.7..1.9
surface (u*cos(v), u*sin(v), sin(2v)/2) for u in 0..2, v in 0..2pi
axes 2.5, 2.5, 1.2
```

> [!NOTE]
> To show that there's **no** limit, two paths with different results are enough.

## All lines agree, and still no limit

You'd think that it's enough to try all straight lines. It isn't. Take

```math
g(x, y) = \frac{x^2 y}{x^4 + y^2}
```

On every straight line, it goes to 0. But along the parabola $`y = x^2`$, it's

```math
\frac{x^2 \cdot x^2}{x^4 + x^4} = \frac{1}{2}
```

So this one has no limit, either. That's why paths can only **disprove** a limit. You can never try them all.

## How to prove it

For a proof, you need something that covers all the paths at once: the **distance** $`r`$ from the point. With polar coordinates ([PC17](/tracks/precalculus/pc17-around-and-around)), $`x = r\cos\theta`$ and $`y = r\sin\theta`$, so $`x^2 + y^2 = r^2`$. Try it with

```math
\frac{x^2 y}{x^2 + y^2} = \frac{r^3 \cos^2\theta \sin\theta}{r^2} = r\cos^2\theta \sin\theta
```

Sine and cosine are never larger than 1. So the whole thing is never further from 0 than $`r`$. And $`r`$ goes to 0, whatever $`\theta`$ does. The limit is 0.

As a rule of thumb, count the powers: 3 above and 2 below, so one $`r`$ is left over, and it wins. With 2 above and 2 below, as in the first example, nothing is left over, and the direction decides.

> [!PITFALL]
> "I've tried five paths, and they all give 0" isn't a proof. It's a good reason to look for one.

> [!TIP]
> `planelimit(x*y/(x^2 + y^2), (0, 0))` ([try it](/math#planelimit%28x%2Ay%2F%28x%5E2%20%2B%20y%5E2%29%2C%20%280%2C%200%29%29)) tries many paths and shows where they go. For `planelimit(x^2*y/(x^2 + y^2), (0, 0))` ([try it](/math#planelimit%28x%5E2%2Ay%2F%28x%5E2%20%2B%20y%5E2%29%2C%20%280%2C%200%29%29)), it finds the proof as well.

## Practice

1. Where does $`x^2 + 5y`$ go for $`(x, y) \to (3, 2)`$?

Problems 2 to 4 are about $`\frac{x^2 - y^2}{x^2 + y^2}`$ close to $`(0, 0)`$.

2. Where does it go along the x-axis?
3. Where does it go along the y-axis?
4. Is there a limit?
5. Where does $`\frac{xy}{x^2 + y^2}`$ go along the line $`y = 3x`$, close to the origin?
6. What's the limit of $`\frac{x^3}{x^2 + y^2}`$ for $`(x, y) \to (0, 0)`$?
7. What's the limit of $`\frac{x^2 - y^2}{x - y}`$ for $`(x, y) \to (2, 2)`$? Factor first.
8. What's the limit of $`\frac{\sin(x^2 + y^2)}{x^2 + y^2}`$ for $`(x, y) \to (0, 0)`$? Write $`u`$ for $`x^2 + y^2`$.
9. Four paths give the value 2. Is the limit 2 for sure?

:::solution Answers
1. $`19`$. Just put in the numbers.
2. $`1`$. $`\frac{x^2}{x^2}`$
3. $`-1`$
4. No. Two paths disagree, and that's enough.
5. $`\frac{3}{10}`$. $`\frac{3x^2}{10x^2}`$
6. $`0`$. Three powers above, two below, so one $`r`$ is left over.
7. $`4`$. It's $`x + y`$.
8. $`1`$. $`\frac{\sin u}{u}`$ goes to 1.
9. No. A fifth path could give something else.
:::

## Self-check

> [!CHECK]
> - What's harder about limits in the plane than on a line?
> - How many paths do you need to show that there's no limit?
> - Why do polar coordinates help with a proof?

## Checkpoint

Now you can come close to a point, so you can also ask how steep it is there. But a mountain has more than one slope at a point. Start with the two easiest ones: [MV5](/tracks/multivariable-calculus/mv05-only-one-letter-moves).
