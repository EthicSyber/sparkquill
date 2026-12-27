---
title: "CA74: Five numbers in one line"
group: "Unit 5: Series"
summary: Put an imaginary number into the exponential series, and it starts to turn.
---
## What you'll learn

- what $`e`$ to the power of an imaginary number means
- why waves and exponentials are the same thing
- how the most famous formula in mathematics comes about

## A strange exponent

What could $`e^{ix}`$ mean? You can't multiply $`e`$ by itself $`i`$ times. But the series of $`e^x`$ only adds, multiplies and divides. Complex numbers can do all of that. So put $`ix`$ in, and remember that the powers of $`i`$ go around in a circle: $`1, i, -1, -i`$ ([AT14](/tracks/algebra-2/at14-two-parts)).

```math
e^{ix} = 1 + ix - \frac{x^2}{2!} - \frac{i x^3}{3!} + \frac{x^4}{4!} + \frac{i x^5}{5!} - \dots
```

Now sort. Put the terms without $`i`$ on the left and the ones with $`i`$ on the right. (The series converges absolutely, so you may change the order.)

```math
e^{ix} = \left(1 - \frac{x^2}{2!} + \frac{x^4}{4!} - \dots\right) + i \left(x - \frac{x^3}{3!} + \frac{x^5}{5!} - \dots\right)
```

You know both of them:

**Euler's formula:**

```math
e^{ix} = \cos x + i \sin x
```

So $`e^{ix}`$ is the point on the unit circle at the angle $`x`$. With a real exponent, $`e^x`$ grows. With an imaginary one, it **turns**.

## Half a turn

Go half around the circle, $`x = \pi`$. You land at $`-1`$:

```math
e^{i\pi} + 1 = 0
```

Five numbers, $`e`$, $`i`$, $`\pi`$, 1 and 0, from five different corners of mathematics, in one line. You can watch it happen. Draw each term of the series as an arrow, and put them end to end. Every arrow turns by 90 degrees, because of the $`i`$, and soon they get tiny:

```graph
alt: The terms of the series for e to the i pi, drawn end to end in the plane of complex numbers. Starting with 1, then up by pi, left, down and so on, they form an angular spiral that ends at minus 1.
title: The arrows spiral in on −1
x: -5..2.2
y: -3..4
xstep: 1
ystep: 1
size: equal
segment (0.0000, 0.0000) (1.0000, 0.0000)
segment (1.0000, 0.0000) (1.0000, 3.1416)
segment (1.0000, 3.1416) (-3.9348, 3.1416)
segment (-3.9348, 3.1416) (-3.9348, -2.0261)
segment (-3.9348, -2.0261) (0.1239, -2.0261)
segment (0.1239, -2.0261) (0.1239, 0.5240)
segment (0.1239, 0.5240) (-1.2114, 0.5240)
segment (-1.2114, 0.5240) (-1.2114, -0.0752)
segment (-1.2114, -0.0752) (-0.9760, -0.0752)
segment (-0.9760, -0.0752) (-0.9760, 0.0069)
segment (-0.9760, 0.0069) (-1.0018, 0.0069)
segment (-1.0018, 0.0069) (-1.0018, -0.0004)
segment (-1.0018, -0.0004) (-0.9999, -0.0004)
point (-1, 0)
text (0.5, -0.35) "1"
text (1.35, 1.6) "iπ"
text (-1.45, 3.5) "−π²/2"
```


## Angles become exponents

The polar form of a complex number ([TR66](/tracks/trigonometry/tr66-polar-form)) gets shorter:

```math
z = r (\cos \varphi + i \sin \varphi) = r e^{i\varphi}
```

And the rule that angles add when you multiply ([TR67](/tracks/trigonometry/tr67-angles-add)) is now just a rule for exponents:

```math
e^{ia} \cdot e^{ib} = e^{i(a + b)}
```

Write both sides with cosines and sines, and you have the addition formulas that took a whole lesson in [TR27](/tracks/trigonometry/tr27-the-cosine-of-a-difference). De Moivre's formula is even shorter: $`\left(e^{ix}\right)^n = e^{inx}`$.

You can go back, too. Add $`e^{ix}`$ and $`e^{-ix}`$, and the sines cancel:

```math
\cos x = \frac{e^{ix} + e^{-ix}}{2} \qquad \sin x = \frac{e^{ix} - e^{-ix}}{2i}
```

That looks nearly like $`\cosh x`$ and $`\sinh x`$, and now you know why. Engineers calculate with $`e^{ix}`$ instead of waves all day, because exponentials are easier to multiply, to differentiate and to integrate.

> [!CHALLENGE]
> What's $`i^i`$? Write $`i`$ as $`e^{i\pi/2}`$. Then $`i^i = e^{i \cdot i\pi/2} = e^{-\pi/2} \approx 0.2079`$. An imaginary number to an imaginary power, and the result is real!

> [!PITFALL]
> The angle has to be in radians. The derivatives of sine and cosine, and so their series, are only that simple in radians.

> [!TIP]
> [`e^(i*pi)`](/math#e%5E%28i%2Api%29) works in the math tools, and so does [`e^(i*pi/3)`](/math#e%5E%28i%2Api%2F3%29).

## Practice

Write problems 1 to 6 without an exponent.

1. $`e^{i\pi/2}`$
2. $`e^{2\pi i}`$
3. $`e^{i\pi/3}`$
4. $`2 e^{-i\pi/2}`$
5. $`e^{i\pi/4} \cdot e^{3i\pi/4}`$
6. $`\sqrt{2} \, e^{i\pi/4}`$
7. Write $`-3`$ in the form $`r e^{i\varphi}`$.
8. Write $`1 + i\sqrt{3}`$ in the form $`r e^{i\varphi}`$.
9. What's the absolute value of $`e^{5i}`$?

:::solution Answers
1. $`i`$
2. $`1`$
3. $`\dfrac{1}{2} + \dfrac{\sqrt{3}}{2} i`$
4. $`-2i`$
5. $`-1`$, because it's $`e^{i\pi}`$.
6. $`1 + i`$
7. $`3 e^{i\pi}`$
8. $`2 e^{i\pi/3}`$
9. $`1`$. It's on the unit circle.
:::

## Self-check

> [!CHECK]
> - Where do the cosine and the sine in Euler's formula come from?
> - What does $`e^{ix}`$ do when $`x`$ grows?
> - How do you get the cosine back from $`e^{ix}`$?

## Checkpoint

Time to look back at everything a series can do: [CA75](/tracks/calculus/ca75-what-series-are-for).
