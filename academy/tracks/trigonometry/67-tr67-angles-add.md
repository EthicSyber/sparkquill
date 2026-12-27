---
title: "TR67: Angles add"
group: "Unit 6: Vectors and polar form"
summary: Multiply two complex numbers: the sizes multiply, and the angles add up. The sum formulas are the reason.
---
## What you'll learn

- how to multiply and divide in polar form
- why the angles add up
- how to turn any point by any angle

## Multiply

Take two numbers of the size 1, with the angles $`\alpha`$ and $`\beta`$, and multiply them out:

```math
\begin{aligned}
& (\cos\alpha + i\sin\alpha)(\cos\beta + i\sin\beta) \\
&= \cos\alpha\cos\beta - \sin\alpha\sin\beta + i(\sin\alpha\cos\beta + \cos\alpha\sin\beta)
\end{aligned}
```

The minus comes from $`i^2 = -1`$. Now look at both parts. These are the formulas for the cosine and the sine of a **sum**, from [TR28](/tracks/trigonometry/tr28-sums-of-angles)! So the product is

```math
\cos(\alpha + \beta) + i\sin(\alpha + \beta)
```

And if there are sizes in front, they multiply as usual.

> **To multiply complex numbers, multiply the sizes and add the angles.**

*For example:*

```math
2(\cos 20^\circ + i\sin 20^\circ) \cdot 3(\cos 40^\circ + i\sin 40^\circ) = 6(\cos 60^\circ + i\sin 60^\circ) = 3 + 3\sqrt{3}i
```

```graph
alt: The complex plane with two numbers z and w as arrows, and their product. The angle of the product is the sum of both angles, and its size is the product of both sizes. Sliders change the two angles.
title: Size 2 times size 1.5
x: -4..4
y: -3.5..3.5
xstep: 1
ystep: 1
size: equal
slider a = 20 (0..180 step 10)
slider b = 40 (0..180 step 10)
vector (0, 0) (2cos(a°), 2sin(a°)) "z"
vector (0, 0) (1.5cos(b°), 1.5sin(b°)) "w"
vector (0, 0) (3cos((a + b)°), 3sin((a + b)°)) "zw"
show "angle of the product" = a + b
```

This explains what you saw in [AT20](/tracks/algebra-2/at20-multiplying-turns). Multiplying by $`i`$ is a quarter turn, because $`i`$ has the size 1 and the angle 90°. And minus times minus is plus, because $`180^\circ + 180^\circ`$ is a full turn.

## Divide

Dividing undoes multiplying. So **divide the sizes and subtract the angles**:

```math
\frac{8(\cos 75^\circ + i\sin 75^\circ)}{2(\cos 30^\circ + i\sin 30^\circ)} = 4(\cos 45^\circ + i\sin 45^\circ) = 2\sqrt{2} + 2\sqrt{2}i
```

No conjugate needed. If the angle comes out negative or above 360°, a full turn makes it right again.

## Turn a point

In [AT20](/tracks/algebra-2/at20-multiplying-turns), one question was left open: which number turns the plane by any angle you like? Here's the answer. It has the size 1, so that nothing stretches, and the angle you want:

> **Multiply by $`\cos\theta + i\sin\theta`$ to turn a point around 0 by $`\theta`$.**

*Turn the point $`(4, 2)`$ by 30°.*

```math
(4 + 2i)(\cos 30^\circ + i\sin 30^\circ) = (4 + 2i) \cdot \left(\frac{\sqrt{3}}{2} + \frac{1}{2}i\right) \approx 2.46 + 3.73i
```

So it lands at about $`(2.46, 3.73)`$. Written with $`x`$ and $`y`$, this is the formula behind every turning picture on a screen: the point $`(x, y)`$ goes to $`(x\cos\theta - y\sin\theta, x\sin\theta + y\cos\theta)`$.

> [!PITFALL]
> Adding the angles is the rule for **multiplying**. The angle of $`z + w`$ isn't the sum of anything. To add, go back to $`a + bi`$.

## Practice

1. Work out $`2(\cos 50^\circ + i\sin 50^\circ) \cdot 4(\cos 40^\circ + i\sin 40^\circ)`$ as $`a + bi`$.
2. Work out $`\frac{12(\cos 200^\circ + i\sin 200^\circ)}{3(\cos 20^\circ + i\sin 20^\circ)}`$ as $`a + bi`$.
3. $`z`$ has the angle 100° and $`w`$ has the angle 300°. What's the angle of $`zw`$, from 0° to 360°?
4. $`z`$ has the angle 70°. What's the angle of $`\frac{1}{z}`$, from 0° to 360°?
5. The point $`(6, 0)`$ is turned by 60° around the origin. Where does it land?
6. The point $`(1, 2)`$ is turned by 90° around the origin. Where does it land?
7. Which number $`a + bi`$ turns the plane by 45° and doesn't stretch it?
8. $`z`$ has the size 5 and the angle 25°. What's the angle of its conjugate, from 0° to 360°?
9. The point $`(2, 5)`$ is turned by 120° around the origin. Where does it land, to two decimals?

:::solution Answers
1. $`8i`$. The size is 8, and the angle is 90°.
2. $`-4`$. The size is 4, and the angle is 180°.
3. $`40^\circ`$, from $`400^\circ - 360^\circ`$.
4. $`290^\circ`$. The number 1 has the angle 0°, and $`0^\circ - 70^\circ = -70^\circ`$.
5. $`(3, 3\sqrt{3})`$
6. $`(-2, 1)`$. That's the same as multiplying by $`i`$.
7. $`\frac{\sqrt{2}}{2} + \frac{\sqrt{2}}{2}i`$
8. $`335^\circ`$. The conjugate is the mirror image below the axis.
9. $`(-5.33, -0.77)`$
:::

## Self-check

> [!CHECK]
> - What happens to the sizes, and what to the angles, when you multiply?
> - Which formulas make that true?
> - Which number turns the plane by a third of a turn?

## Checkpoint

What if you multiply a number by itself, again and again? [TR68](/tracks/trigonometry/tr68-de-moivres-formula).
