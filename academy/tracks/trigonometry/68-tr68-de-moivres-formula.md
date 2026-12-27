---
title: "TR68: De Moivre's formula"
group: "Unit 6: Vectors and polar form"
summary: A tenth power in one line, and the triple angle as a gift.
---
## What you'll learn

- how to take any power of a complex number
- why it works for every whole exponent
- how to get formulas for $`3\theta`$ from it

## Again and again

Multiply a number by itself, and its size is squared and its angle is doubled. Once more, and it's the third power and three times the angle. After $`n`$ factors:

```math
(r(\cos\theta + i\sin\theta))^n = r^n(\cos n\theta + i\sin n\theta)
```

That's **De Moivre's formula**. To prove it for every $`n`$, use induction ([AT61](/tracks/algebra-2/at61-true-for-every-n)): it's true for $`n = 1`$, and each further factor multiplies the size by $`r`$ and adds $`\theta`$ to the angle.

*What is $`(1 + i)^{10}`$?* You could multiply it out, with eleven terms. Or you look at the plane: $`1 + i`$ has the size $`\sqrt{2}`$ and the angle 45°.

```math
\begin{aligned}
(1 + i)^{10} &= (\sqrt{2})^{10} \cdot (\cos 450^\circ + i\sin 450^\circ) \\
&= 32 \cdot (\cos 90^\circ + i\sin 90^\circ) \\
&= 32i
\end{aligned}
```

450° is one full turn and 90°.

## See the powers

All powers of one number lie on a spiral. If the size is more than 1, they run away. If it's less than 1, they fall into 0. And if it's exactly 1, they go around the unit circle forever:

```graph
alt: The complex plane with the first seven powers of a number z, joined by segments. Sliders change the size and the angle of z. With a size above 1 the points spiral outwards, below 1 inwards, and at 1 they stay on the unit circle.
title: The powers of z
x: -4..4
y: -3.5..3.5
xstep: 1
ystep: 1
size: equal
slider r = 1.2 (0.6..1.3 step 0.05)
slider w = 40 (0..180 step 5)
circle (0, 0) 1
dashed curve (r^t*cos(t*w°), r^t*sin(t*w°)) for t in 0..7
point (1, 0) "1"
point (r*cos(w°), r*sin(w°)) "z"
point (r^2*cos(2w°), r^2*sin(2w°)) "z²"
point (r^3*cos(3w°), r^3*sin(3w°)) "z³"
point (r^4*cos(4w°), r^4*sin(4w°))
point (r^5*cos(5w°), r^5*sin(5w°))
point (r^6*cos(6w°), r^6*sin(6w°))
point (r^7*cos(7w°), r^7*sin(7w°))
```

## Negative powers

The formula also works for negative whole numbers, because dividing subtracts the angle. *What is $`(1 + i)^{-2}`$?* The size is $`(\sqrt{2})^{-2} = \frac{1}{2}`$, and the angle is -90°. So it's $`-\frac{1}{2}i`$.

> [!PITFALL]
> The formula needs the polar form with a **plus** and the same angle twice. $`\cos 20^\circ - i\sin 20^\circ`$ isn't in polar form. But it's $`\cos(-20^\circ) + i\sin(-20^\circ)`$, and that is.

## A gift: the triple angle

Work out $`(\cos\theta + i\sin\theta)^3`$ in two ways. De Moivre says it's $`\cos 3\theta + i\sin 3\theta`$. And with the row 1, 3, 3, 1 of Pascal's triangle ([AT60](/tracks/algebra-2/at60-pascals-triangle)), multiplying out gives the real part

```math
\cos^3\theta - 3\cos\theta\sin^2\theta
```

Two equal complex numbers have equal real parts. With $`\sin^2\theta = 1 - \cos^2\theta`$, that makes

```math
\cos 3\theta = 4\cos^3\theta - 3\cos\theta
```

The imaginary parts give you $`\sin 3\theta`$ at the same time. In the same way, you get a formula for any multiple of an angle, and you don't have to remember a single one.

> [!TIP]
> [`demoivre(1 + i, 10)`](/math#demoivre%281%20+%20i,%2010%29) shows the way through the size and the angle.

## Practice

Give the answers as $`a + bi`$.

1. What is $`(1 + i)^8`$?
2. What is $`(\sqrt{3} + i)^6`$?
3. What is $`(1 + \sqrt{3}i)^5`$?
4. What is $`(\cos 10^\circ + i\sin 10^\circ)^9`$?
5. What is $`(-1 + i)^6`$?
6. What is $`\left(\frac{1}{2} + \frac{\sqrt{3}}{2}i\right)^{100}`$?
7. What is $`(1 - i)^{-2}`$?
8. What's the smallest positive whole $`n`$ with $`(\cos 5^\circ + i\sin 5^\circ)^n = 1`$?
9. What's the size of $`(3 + 4i)^3`$?

:::solution Answers
1. $`16`$. The angle is 360°.
2. $`-64`$. The size is $`2^6`$, and the angle is $`6 \cdot 30^\circ`$.
3. $`16 - 16\sqrt{3}i`$. The size is 32, and the angle is 300°.
4. $`i`$
5. $`8i`$. The angle is $`6 \cdot 135^\circ = 810^\circ`$, the same as 90°.
6. $`-\frac{1}{2} - \frac{\sqrt{3}}{2}i`$. The angle is 6000°, the same as 240°.
7. $`\frac{1}{2}i`$. The size is $`\frac{1}{2}`$, and the angle is $`-2 \cdot (-45^\circ) = 90^\circ`$.
8. $`72`$, because $`72 \cdot 5^\circ = 360^\circ`$.
9. $`125`$. You only need the size, $`5^3`$.
:::

## Self-check

> [!CHECK]
> - What happens to the size and the angle in the $`n`$-th power?
> - When do the powers of a number stay on the unit circle?
> - How do you get $`\cos 3\theta`$ from a third power?

## Checkpoint

Read the formula backwards, and it finds roots. All of them: [TR69](/tracks/trigonometry/tr69-all-the-roots).
