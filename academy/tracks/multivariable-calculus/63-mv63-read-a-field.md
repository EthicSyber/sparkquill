---
title: "MV63: Read a field"
group: "Unit 4: Curves and vector fields"
summary: One field, five questions, and the right tool for each of them.
---
## What you'll learn

- which question belongs to which tool
- a good order for looking at a new field
- how everything in this unit fits together

## Which tool?

| You want to know | You take | You get | Lesson |
|---|---|---|---|
| where a point is going, and how fast | $`\vec{v} = \vec{r}'`$ | an arrow | [MV49](/tracks/multivariable-calculus/mv49-which-way-how-fast) |
| how long a path is | the integral of the speed | a number | [MV50](/tracks/multivariable-calculus/mv50-unroll-the-spiral) |
| the mass of a wire | $`\int f \, ds`$ | a number | [MV53](/tracks/multivariable-calculus/mv53-a-wire-with-weight) |
| how much a field helps on a path | $`\int \vec{F} \cdot d\vec{r}`$ | a number | [MV55](/tracks/multivariable-calculus/mv55-tailwind-and-headwind) |
| if the way matters | $`Q_x - P_y`$ | 0 or not | [MV58](/tracks/multivariable-calculus/mv58-the-cross-test) |
| the function behind the field | the potential | a function | [MV59](/tracks/multivariable-calculus/mv59-find-the-hidden-hill) |
| if something is added | the divergence | a number | [MV61](/tracks/multivariable-calculus/mv61-sources-and-sinks) |
| if a small wheel spins | the curl | a number or an arrow | [MV62](/tracks/multivariable-calculus/mv62-the-little-wheel) |

## First look, then calculate

Someone asks for $`\int_C \vec{F} \cdot d\vec{r}`$. Before you write down a velocity:

1. **Is the curl 0?** Then look for a potential. Two values, one subtraction, done.
2. **Is it a loop?** If there's a potential, the answer is 0.
3. **Is the way made of straight pieces along the axes?** Use $`P \, dx + Q \, dy`$.
4. **Is the field at a right angle to the way, or along it?** Then the dot product is easy.
5. Only now: put the curve in, multiply with the velocity, and integrate.

## An example with everything

$`\vec{F} = (2x + y, x)`$, along $`(\cos t, \sin t)`$ from 0 to $`\frac{\pi}{2}`$.

The cross test: $`P_y = 1`$ and $`Q_x = 1`$. So there's a potential: $`f = x^2 + xy`$. The path goes from $`(1, 0)`$ to $`(0, 1)`$, and the integral is $`f(0, 1) - f(1, 0) = 0 - 1 = -1`$.

The divergence is $`2 + 0 = 2`$: a source, everywhere. The curl is 0: no spinning.

Now change one sign: $`\vec{F} = (2x - y, x)`$. The curl is $`1 - (-1) = 2`$, so there's no potential. The $`2x`$ still is a gradient, and gives $`-1`$. For the whirl $`(-y, x)`$, the field is the velocity, so the integral is $`\frac{\pi}{2}`$. Together, it's $`\frac{\pi}{2} - 1`$.

You can always split a field like that: a part with a potential, and a rest.

> **A gradient has no curl. A curl has no divergence. Most fields are a bit of both.**

> [!PITFALL]
> $`\int f \, ds`$ and $`\int \vec{F} \cdot d\vec{r}`$ look alike, but the first one takes a **number** at each place and doesn't know a direction. The second one takes an **arrow**, and changes its sign if you walk back.

> [!TIP]
> `work((2x - y, x), (cos(t), sin(t)), (t, 0, pi/2))` ([try it](/math#work%28%282x%20-%20y%2C%20x%29%2C%20%28cos%28t%29%2C%20sin%28t%29%29%2C%20%28t%2C%200%2C%20pi%2F2%29%29)) checks the last example. Below the result, it says whether the way matters.

## Practice

Choose the shortest way yourself.

1. $`\int_C (2x, 2y) \cdot d\vec{r}`$ from $`(0, 0)`$ to $`(1, 1)`$, along any path?
2. $`\int_C (-y, x) \cdot d\vec{r}`$ from $`(1, 0)`$ to $`(-1, 0)`$ over the upper half of the unit circle?
3. And over the lower half?
4. What's the potential of $`(y^2, 2xy)`$, with 0 at the origin?
5. What's the divergence of $`(3x, -y)`$?
6. And its curl?
7. A wire is the quarter of the circle with the radius 2 with $`x, y \ge 0`$. Its density is $`x`$. How heavy is it?
8. How long is $`(t, t, t)`$ from $`t = 0`$ to $`t = 2`$?
9. $`\int_C (x, y, z) \cdot d\vec{r}`$ from the origin to $`(1, 2, 2)`$?

:::solution Answers
1. $`2`$. The potential is $`x^2 + y^2`$.
2. $`\pi`$. The field is the velocity, so it's the length.
3. $`-\pi`$. Headwind all the way
4. $`xy^2`$
5. $`2`$
6. $`0`$
7. $`4`$. $`\int_0^{\pi/2} 2\cos t \cdot 2 \, dt`$
8. $`2\sqrt{3}`$. The speed is $`\sqrt{3}`$.
9. $`\frac{9}{2}`$. The potential is half of the square of the distance.
:::

## Self-check

> [!CHECK]
> - What do you test first if someone gives you a field and a path?
> - Which integrals along a curve depend on the direction?
> - What do divergence and curl have in common, and what makes them different?

## Checkpoint

You can walk through a field now. But what flows **across** a border, out of a country, through a net? And why does the edge of a region know what's going on inside? That's the last unit: flux, and the theorems of Green, Stokes and Gauss.
