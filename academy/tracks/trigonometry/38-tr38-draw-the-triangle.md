---
title: "TR38: Draw the triangle"
group: "Unit 4: Inverse functions and equations"
summary: The cosine of an inverse sine needs no angle at all, only a right triangle.
---
## What you'll learn

- how to find values such as $`\cos\left(\sin^{-1}\frac{3}{5}\right)`$ exactly
- how to do it with a letter
- how sums and doubles of such angles work

## Don't look for the angle

*What is $`\cos\left(\sin^{-1}\frac{3}{5}\right)`$?* You could ask a calculator for the angle, get 0.6435, and take the cosine of that. But you don't need the angle. All you need to know is that its **sine** is $`\frac{3}{5}`$.

So draw a right triangle with that sine: 3 opposite the angle, and 5 for the hypotenuse. Pythagoras gives the third side, 4:

```graph
alt: A right triangle with the angle theta at the lower left. The side opposite theta is 3, the hypotenuse is 5, and the side next to theta is 4.
title: The angle with the sine 3/5
size: equal
grid: none
x: -1..5.5
y: -0.8..3.5
point A = (0, 0)
point C = (4, 0)
point B = (4, 3)
polygon A B C
angle A C B
angle C A B "θ"
text (2, -0.35) "4"
text (4.35, 1.5) "3"
text (1.75, 1.85) "5"
```

Now read the cosine off the triangle:

```math
\cos\left(\sin^{-1}\frac{3}{5}\right) = \frac{4}{5} \qquad \tan\left(\sin^{-1}\frac{3}{5}\right) = \frac{3}{4}
```

> **An inverse function is an angle in a triangle. Draw it, find the third side, and read off what you need.**

## The signs

The triangle gives you the size. The piece from [TR36](/tracks/trigonometry/tr36-the-other-two-keys) gives you the sign.

*What is $`\sin\left(\cos^{-1}\left(-\frac{5}{13}\right)\right)`$?* The third side is $`\sqrt{13^2 - 5^2} = 12`$. The inverse cosine is in the upper half, where the sine is positive:

```math
\sin\left(\cos^{-1}\left(-\frac{5}{13}\right)\right) = \frac{12}{13}
```

The tangent of the same angle is negative, because the angle is in the second quadrant: $`\tan\left(\cos^{-1}\left(-\frac{5}{13}\right)\right) = -\frac{12}{5}`$.

## With a letter

It works the same way if you don't know the number. *What is $`\cos(\sin^{-1} x)`$?* Write $`x`$ as $`\frac{x}{1}`$. The opposite side is $`x`$, the hypotenuse is 1, and the third side is $`\sqrt{1 - x^2}`$:

```math
\cos(\sin^{-1} x) = \sqrt{1 - x^2} \qquad \tan(\sin^{-1} x) = \frac{x}{\sqrt{1 - x^2}}
```

For $`\tan^{-1} x`$, the legs are $`x`$ and 1, and the hypotenuse is $`\sqrt{1 + x^2}`$:

```math
\sin(\tan^{-1} x) = \frac{x}{\sqrt{1 + x^2}} \qquad \cos(\tan^{-1} x) = \frac{1}{\sqrt{1 + x^2}}
```

The trigonometry is gone, and only algebra is left. In calculus, you'll be glad about that.

## Two angles, or twice the same

Your formulas for sums and double angles work here, too. *What is $`\sin\left(2\tan^{-1}\frac{1}{2}\right)`$?* The triangle has the legs 1 and 2, so its hypotenuse is $`\sqrt{5}`$. With $`\sin 2x = 2\sin x \cos x`$ from [TR30](/tracks/trigonometry/tr30-twice-the-angle):

```math
\sin\left(2\tan^{-1}\frac{1}{2}\right) = 2 \cdot \frac{1}{\sqrt{5}} \cdot \frac{2}{\sqrt{5}} = \frac{4}{5}
```

> [!PITFALL]
> $`\sin\left(2\tan^{-1}\frac{1}{2}\right)`$ isn't $`\sin\left(\tan^{-1} 1\right)`$. The 2 is outside of the inverse, so it doubles the **angle**, and not the number.

## Practice

1. What is $`\sin\left(\cos^{-1}\frac{4}{5}\right)`$?
2. What is $`\tan\left(\cos^{-1}\frac{5}{13}\right)`$?
3. What is $`\cos\left(\tan^{-1}\frac{8}{15}\right)`$?
4. What is $`\cos\left(\sin^{-1}\frac{1}{3}\right)`$?
5. What is $`\cos\left(\sin^{-1}\left(-\frac{3}{5}\right)\right)`$?
6. What is $`\tan\left(\sin^{-1}\left(-\frac{3}{5}\right)\right)`$?
7. Write $`\sin(\cos^{-1} x)`$ without trigonometry.
8. Write $`\tan(\cos^{-1} x)`$ without trigonometry.
9. What is $`\sin\left(2\sin^{-1}\frac{3}{5}\right)`$?
10. What is $`\cos\left(\sin^{-1}\frac{3}{5} + \sin^{-1}\frac{5}{13}\right)`$?

:::solution Answers
1. $`\frac{3}{5}`$
2. $`\frac{12}{5}`$
3. $`\frac{15}{17}`$, because $`\sqrt{8^2 + 15^2} = 17`$.
4. $`\frac{2\sqrt{2}}{3}`$, because $`\sqrt{9 - 1} = 2\sqrt{2}`$.
5. $`\frac{4}{5}`$. The angle is in the fourth quadrant, where the cosine is positive.
6. $`-\frac{3}{4}`$
7. $`\sqrt{1 - x^2}`$
8. $`\frac{\sqrt{1 - x^2}}{x}`$
9. $`\frac{24}{25}`$, from $`2 \cdot \frac{3}{5} \cdot \frac{4}{5}`$.
10. $`\frac{33}{65}`$, from $`\frac{4}{5} \cdot \frac{12}{13} - \frac{3}{5} \cdot \frac{5}{13}`$.
:::

## Self-check

> [!CHECK]
> - Which sides do you write on the triangle for $`\cos^{-1}\frac{4}{5}`$?
> - What decides the sign?
> - What does the hypotenuse look like for $`\tan^{-1} x`$?

## Checkpoint

You can go back from a number to **one** angle. An equation wants **all** of them: [TR39](/tracks/trigonometry/tr39-one-value-many-angles).
