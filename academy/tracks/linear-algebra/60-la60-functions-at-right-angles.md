---
title: "LA60: Functions at right angles"
group: "Unit 4: Lengths and right angles"
summary: With an integral as the dot product, functions get lengths, angles and shadows.
---
## What you'll learn

- what a dot product of functions is
- how to straighten polynomials
- how to find the line that's nearest to a curve

## More and more places

This lesson uses integrals ([CA34](/tracks/calculus/ca34-the-long-s)). If you haven't met them yet, go on to [LA62](/tracks/linear-algebra/la62-a-picture-in-blocks) and come back later.

A list of 3 numbers is a vector. So is a list of 1000. Now write down the height of a curve at 1000 places, and you have a vector again. With more and more places, the list turns into the function itself. And what does the dot product turn into? You multiply place by place and add everything up. For endlessly many places, that's an integral:

```math
f \cdot g = \int_{-1}^{1} f(x) g(x) \, dx
```

(You choose the range. Here it goes from $`-1`$ to 1.) Everything that you know about dot products still holds. So functions have lengths, they can be perpendicular, and they cast shadows.

## Perpendicular functions

Take $`f(x) = 1`$ and $`g(x) = x`$:

```math
\int_{-1}^{1} 1 \cdot x \, dx = 0
```

The left half cancels the right half. So $`1`$ and $`x`$ are perpendicular! But $`1`$ and $`x^2`$ aren't:

```math
\int_{-1}^{1} 1 \cdot x^2 \, dx = \frac{2}{3}
```

So straighten $`x^2`$, as in [LA51](/tracks/linear-algebra/la51-straighten-them-up). Take its shadow on 1 away. The square of the length of 1 is $`\int_{-1}^{1} 1 \, dx = 2`$, so the shadow is $`\frac{2}{3} : 2 = \frac{1}{3}`$. What's left is

```math
x^2 - \frac{1}{3}
```

and that's perpendicular to $`1`$ and to $`x`$. If you go on like this, you get the **Legendre polynomials**. They're useful for everything on a sphere, from the gravity of the Earth to the shape of atoms.

## The line that's nearest to a curve

What's the best line for $`e^x`$ between $`-1`$ and 1? The lines are the span of $`1`$ and $`x`$, and these two are perpendicular. So add two shadows:

```math
\frac{1}{2} \int_{-1}^{1} e^x \, dx \approx 1.1752, \quad \frac{3}{2} \int_{-1}^{1} x e^x \, dx \approx 1.1036
```

The square of the length of $`x`$ is $`\frac{2}{3}`$, so you divide by that, and it becomes the $`\frac{3}{2}`$. The nearest line is about $`y = 1.1036x + 1.1752`$.

```graph
alt: The curve of e to the x between -1 and 1, the nearest line, y = 1.1036x + 1.1752, and the dashed tangent y = 1 + x.
title: The nearest line, and the tangent
x: -1.2..1.2
y: -0.5..3
xstep: 0.5
ystep: 0.5
y = e^x
y = 1.1036x + 1.1752
dashed line (0, 1) (1, 2)
```

Compare it with the tangent $`1 + x`$. The tangent is perfect at 0 and gets worse toward the ends. The nearest line isn't perfect anywhere, but it's good on the whole range. That's the difference between a Taylor polynomial ([CA70](/tracks/calculus/ca70-everything-from-one-point)) and a projection: one looks at a single point, and the other one at everything.

> [!PITFALL]
> "Perpendicular" doesn't mean that the graphs cross at a right angle. It means that the integral of the product is 0. And it depends on the range: from 0 to 1, $`1`$ and $`x`$ aren't perpendicular.

> [!TIP]
> `integrate(x*x^2, -1, 1)` ([try it](/math#integrate%28x%2Ax%5E2%2C%20-1%2C%201%29)) tests if two functions are perpendicular on this range.

## Practice

What's the dot product from $`-1`$ to 1?

1. $`x`$ and $`x^2`$
2. $`x`$ and $`x`$
3. $`x^2`$ and $`x^2`$
4. $`1`$ and $`3x^2 - 1`$

Now shadows.

5. What's the shadow of $`x^3`$ on $`x`$? It's a number times $`x`$. Which number?
6. What's left of $`x^3`$ after you've taken away the shadow on $`x`$?
7. What's the shadow of $`x^2 + x`$ on $`1`$?

From 0 to 1:

8. What's the dot product of $`1`$ and $`x`$?
9. For which $`c`$ is $`x - c`$ perpendicular to 1?

:::solution Answers
1. $`0`$
2. $`\frac{2}{3}`$
3. $`\frac{2}{5}`$
4. $`0`$
5. $`\frac{3}{5}`$, because $`\frac{2}{5} : \frac{2}{3} = \frac{3}{5}`$.
6. $`x^3 - \frac{3}{5}x`$
7. $`\frac{1}{3}`$
8. $`\frac{1}{2}`$
9. $`\frac{1}{2}`$
:::

## Self-check

> [!CHECK]
> - What takes the place of the sum in the dot product?
> - When are two functions perpendicular?
> - How does the nearest line differ from the tangent?

## Checkpoint

The most famous perpendicular functions are waves. They're in every song that you listen to: [LA61](/tracks/linear-algebra/la61-a-sound-in-pieces).
