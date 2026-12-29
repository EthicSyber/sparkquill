---
title: "MV34: Either way around"
group: "Unit 3: Double and triple integrals"
summary: Slices in the other direction give the same volume, but sometimes much less work.
---
## What you'll learn

- why the order of the two integrals doesn't matter
- how the right order saves you a lot of work
- a shortcut for products

## The same loaf

The volume under a roof doesn't care how you slice it. With a fixed $`y`$ instead of a fixed $`x`$, the roof $`1 + xy`$ gives

```math
\int_0^2 \int_0^2 (1 + xy) \, dx \, dy = \int_0^2 (2 + 2y) \, dy = 8
```

the same as before. That's **Fubini's theorem**, after the Italian mathematician Guido Fubini:

> **Over a rectangle, the order of the integrals doesn't matter:** $`\int_a^b \int_c^d f \, dy \, dx = \int_c^d \int_a^b f \, dx \, dy`$**. It holds for every continuous function.**

If you turn the order around, the limits move together with their letter.

## The same volume, not the same work

Try this one:

```math
\int_0^1 \int_0^1 x e^{xy} \, dx \, dy
```

For $`x`$, it's a product, and you'd need integration by parts, with $`y`$ below a fraction bar. Turn it around. For $`y`$, the $`x`$ in front is exactly what the chain rule wants:

```math
\int_0^1 x e^{xy} \, dy = \left[ e^{xy} \right]_{y=0}^{y=1} = e^x - 1
```

And then $`\int_0^1 (e^x - 1) \, dx = e - 2`$. Two lines.

So look before you start: **for which letter is it easier?**

## The shortcut for products

If the function is a product of one part with only $`x`$ and one part with only $`y`$, and the region is a rectangle, the two integrals don't need each other:

```math
\int_0^2 \int_0^3 x^2 y \, dy \, dx = \int_0^2 x^2 \, dx \cdot \int_0^3 y \, dy = \frac{8}{3} \cdot \frac{9}{2} = 12
```

Why? Inside, $`x^2`$ is a number, so it goes in front. What's left inside is always the same number, so it goes in front of the outer integral.

> [!PITFALL]
> The shortcut only works for a **product**. $`x^2 + y`$ isn't one. And all four limits have to be numbers.

> [!NOTE]
> Fubini's theorem needs a function without wild places. If it grows without end somewhere in the rectangle, the two orders can give two different numbers. A famous example is $`\frac{x^2 - y^2}{(x^2 + y^2)^2}`$ on the unit square: one order gives $`\frac{\pi}{4}`$, the other $`-\frac{\pi}{4}`$.

> [!TIP]
> `double(x*e^(x*y), (y, 0, 1), (x, 0, 1))` ([try it](/math#double%28x%2Ae%5E%28x%2Ay%29%2C%20%28y%2C%200%2C%201%29%2C%20%28x%2C%200%2C%201%29%29)) takes the easy order. Swap the two brackets to see the hard one.

## Practice

1. $`\int_0^2 \int_0^1 (x + y) \, dx \, dy`$
2. The same function and region, but with $`dy \, dx`$. What do you get?
3. $`\int_0^1 \int_0^2 x^3 y \, dy \, dx`$, with the shortcut
4. $`\int_0^{\pi/2} \int_0^{\pi/2} \sin x \cos y \, dy \, dx`$
5. $`\int_0^1 \int_0^{\pi} y \cos(xy) \, dy \, dx`$. Turn it around first.
6. $`\int_0^1 \int_0^1 y^2 e^{xy^2} \, dy \, dx`$. Inside, take $`dx`$. What's left for the outer integral, as a formula of $`y`$?
7. Does the shortcut work for $`e^{x+y}`$?
8. Does it work for $`\sin(xy)`$?
9. $`\int_0^{\ln 2} \int_0^{\ln 3} e^{x+y} \, dy \, dx`$

:::solution Answers
1. $`3`$. Inside $`\frac{1}{2} + y`$, outside $`1 + 2`$
2. $`3`$. Fubini: inside $`2x + 2`$, outside $`1 + 2`$
3. $`\frac{1}{2}`$. $`\frac{1}{4} \cdot 2`$
4. $`1`$. $`1 \cdot 1`$
5. $`2`$. $`\int_0^1 y\cos(xy) \, dx = \sin y`$, and then $`\int_0^{\pi} \sin y \, dy`$
6. $`e^{y^2} - 1`$. A trap: the first step was easy, but now nobody can write down the antiderivative. Here, both orders are hard, and you need decimals.
7. Yes. It's the product $`e^x \cdot e^y`$.
8. No. The letters are inside one sine, and it can't be taken apart into such a product.
9. $`2`$. $`(e^{\ln 2} - 1)(e^{\ln 3} - 1) = 1 \cdot 2`$
:::

## Self-check

> [!CHECK]
> - What happens to the limits if you change the order?
> - How do you tell which order is easier?
> - When can you multiply two single integrals?

## Checkpoint

So far, every floor was a rectangle. But gardens are round, and roofs stand on triangles. What if the border isn't straight? [MV35](/tracks/multivariable-calculus/mv35-borders-that-bend).
