---
title: "MV67: Count the taps"
group: "Unit 5: Flux and the big theorems"
summary: Green's theorem for flux: what flows out must come from somewhere.
---
## What you'll learn

- why the flux out of a region is the divergence inside
- how the two forms of Green's theorem belong together
- how to find sources without looking inside

## A balance

Water flows through a flat pond, and nowhere does it pile up. If more leaves across the shore than comes in, there have to be springs in the pond. Exactly as many as are missing.

The divergence says how much comes out of each spot ([MV61](/tracks/multivariable-calculus/mv61-sources-and-sinks)). Add it up, and you have everything that has to leave:

> **$`\oint_C \vec{F} \cdot \vec{n} \, ds = \iint_R (P_x + Q_y) \, dA`$**

The reason is the same as before. Put two small boxes side by side: what leaves one through the side in the middle enters the other one. It cancels, and only the outer edge is left.

```graph
alt: The field (x²/2 - 0.5, y/2) with a rectangle. A slider moves its right side. The flux across the edge is shown.
title: A field with taps everywhere
x: -0.6..3.6
y: -1.6..1.6
size: equal
slider b = 2 (0.5..3 step 0.1)
arrows (x^2/2 - 0.5, y/2)
polygon (0, -1) (b, -1) (b, 1) (0, 1)
show "out across the edge" = b^2 + b
```

The field has the divergence $`x + \frac{1}{2}`$. If the rectangle gets wider, it has more taps inside, and more flows out.

## The same theorem in another coat

Flux is $`\oint P \, dy - Q \, dx`$ ([MV64](/tracks/multivariable-calculus/mv64-across-the-fence)). That's a walk through the field $`(-Q, P)`$, the old one turned by a quarter. Its curl is $`P_x - (-Q_y) = P_x + Q_y`$. So the divergence is just the curl of the turned field, and one theorem gives you the other one.

| | On the edge | Inside |
|---|---|---|
| along | $`\oint P \, dx + Q \, dy`$ | the curl $`Q_x - P_y`$ |
| across | $`\oint P \, dy - Q \, dx`$ | the divergence $`P_x + Q_y`$ |

## Examples

**The spring.** $`(x, y)`$ has the divergence 2. So out of each region flows twice its area. For the disk with the radius 2, that's $`2 \cdot 4\pi = 8\pi`$, as in [MV64](/tracks/multivariable-calculus/mv64-across-the-fence).

**A rectangle.** $`(x^2, y)`$ with $`0 \le x \le 2`$ and $`0 \le y \le 1`$. The divergence is $`2x + 1`$, so it's

```math
\int_0^2 \int_0^1 (2x + 1) \, dy \, dx = 4 + 2 = 6
```

**A steady wind** has the divergence 0. So as much comes in as goes out, for each region you can think of.

> [!PITFALL]
> A flux of 0 doesn't mean that there are no springs. There can be a spring and a drain, and they cancel. The edge only knows the sum.

> [!TIP]
> `outflow((x^2, y), (y, 0, 1), (x, 0, 2))` ([try it](/math#outflow%28%28x%5E2%2C%20y%29%2C%20%28y%2C%200%2C%201%29%2C%20%28x%2C%200%2C%202%29%29)) takes the divergence and adds it up over the region.

## Practice

How much flows out?

1. $`(x, y)`$ and a region with the area 7?
2. $`(3x, -y)`$ and the unit disk?
3. $`(-y, x)`$ and the unit disk?
4. $`(x^2, 0)`$ and the square with $`0 \le x \le 1`$ and $`0 \le y \le 1`$?
5. $`(x^3, y^3)`$ and the unit disk?
6. $`(xy, y)`$ and the rectangle with $`0 \le x \le 2`$ and $`0 \le y \le 1`$?
7. $`(\cos y, \sin x)`$ and any region?
8. In a pond with 50 square meters, 0.1 liters come up from each square meter per second. How many liters leave across the shore per second?
9. Out of a region with the area 4 flows 10. How large is the divergence on average?

:::solution Answers
1. $`14`$. The divergence is 2.
2. $`2\pi`$. $`3 - 1 = 2`$
3. $`0`$. A whirl has no taps.
4. $`1`$. $`\int_0^1 2x \, dx`$
5. $`\frac{3\pi}{2}`$. $`\int_0^{2\pi} \int_0^1 3r^3 \, dr \, dt`$
6. $`3`$. $`\int_0^2 \int_0^1 (y + 1) \, dy \, dx = 1 + 2`$
7. $`0`$. Neither part changes in its own direction.
8. $`5`$. $`50 \cdot 0.1`$
9. $`\frac{5}{2}`$. $`10 \div 4`$
:::

## Self-check

> [!CHECK]
> - Why does nothing count at a side between two boxes?
> - How do you turn one form of Green's theorem into the other one?
> - What can the edge not tell you?

## Checkpoint

Both forms need a field without gaps. What happens if there's a hole inside? Something good: [MV68](/tracks/multivariable-calculus/mv68-loops-with-holes).
