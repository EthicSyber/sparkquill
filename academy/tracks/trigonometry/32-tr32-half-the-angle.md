---
title: "TR32: Half the angle"
group: "Unit 3: Identities"
summary: If you know the cosine of an angle, you can find all values of its half.
---
## What you'll learn

- the formulas for $`\frac{a}{2}`$
- how to choose the sign
- new exact values, such as the sine of 22.5°

## Only a new name

In $`\sin^2 x = \frac{1 - \cos 2x}{2}`$, call the double angle $`a`$. Then $`x`$ is its half. Take the root, and you have:

```math
\sin \frac{a}{2} = \pm\sqrt{\frac{1 - \cos a}{2}} \qquad \cos \frac{a}{2} = \pm\sqrt{\frac{1 + \cos a}{2}}
```

The $`\pm`$ doesn't mean that both are right. Only one of them is. The quadrant of the **half** angle decides which.

*What is $`\sin 22.5^\circ`$?* That's half of 45°, and it's in the first quadrant, so it's positive:

```math
\begin{aligned}
\sin 22.5^\circ &= \sqrt{\frac{1 - \frac{\sqrt{2}}{2}}{2}} && \text{the cosine of 45°} \\
&= \sqrt{\frac{2 - \sqrt{2}}{4}} && \text{times 2 above and below} \\
&= \frac{\sqrt{2 - \sqrt{2}}}{2} \approx 0.383 && \text{the root of 4}
\end{aligned}
```

A root inside a root. It can't be written more simply.

## Which sign?

*$`\cos a = \frac{1}{9}`$, and $`a`$ is between 270° and 360°. What is $`\cos \frac{a}{2}`$?* Halve the borders, too: $`\frac{a}{2}`$ is between 135° and 180°. That's the second quadrant, so the cosine is negative.

```math
\cos \frac{a}{2} = -\sqrt{\frac{1 + \frac{1}{9}}{2}} = -\sqrt{\frac{5}{9}} = -\frac{\sqrt{5}}{3}
```

> [!PITFALL]
> $`a`$ itself is in the fourth quadrant, where the cosine is positive. But that's not the angle you're asking about.

## The tangent without a root

For the tangent, there's a form without a root and without a question about the sign:

```math
\tan \frac{a}{2} = \frac{\sin a}{1 + \cos a} = \frac{1 - \cos a}{\sin a}
```

You've proved both halves already: the first one in problem 10 of [TR30](/tracks/trigonometry/tr30-twice-the-angle), and that the two fractions are equal in [TR26](/tracks/trigonometry/tr26-prove-it).

```math
\tan 15^\circ = \frac{1 - \cos 30^\circ}{\sin 30^\circ} = \frac{1 - \frac{\sqrt{3}}{2}}{\frac{1}{2}} = 2 - \sqrt{3}
```

And you can see it. By the inscribed angle theorem ([GE43](/tracks/geometry/ge43-inscribed-angles)), the angle at the left end of the circle is half of the one at the center:

```graph
alt: A unit circle with a point P at the angle a. The line from the center to P makes the angle a with the x-axis. The line from the left end of the circle, (-1, 0), to P makes half of that angle. A dashed line leads from P straight down to the x-axis.
title: Half the angle, on the circle
size: equal
x: -1.5..1.5
y: -0.4..1.3
xstep: 1
ystep: 1
slider a = 50 (10..170 step 5)
point L = (-1, 0)
point O = (0, 0)
point E = (1, 0)
point P = (cos(a°), sin(a°))
circle O 1
segment L E
segment O P
segment L P
dashed segment P (cos(a°), 0)
angle E L P
angle E O P
show "At the center" = angle(E, O, P)
show "At the left end" = angle(E, L, P)
```

The long triangle is $`1 + \cos a`$ wide and $`\sin a`$ high. Its slope is the tangent of half the angle.

## Practice

1. What is $`\cos 22.5^\circ`$?
2. What is $`\tan 22.5^\circ`$?
3. $`\cos a = \frac{7}{25}`$, and $`a`$ is between 0° and 90°. What is $`\sin \frac{a}{2}`$?
4. The same angle as in problem 3. What is $`\cos \frac{a}{2}`$?
5. $`\cos a = -\frac{1}{8}`$, and $`a`$ is between 180° and 270°. What is $`\sin \frac{a}{2}`$?
6. The same angle as in problem 5. What is $`\cos \frac{a}{2}`$?
7. $`\sin a = \frac{4}{5}`$, and $`a`$ is between 90° and 180°. What is $`\tan \frac{a}{2}`$?
8. $`a`$ is between 360° and 540°. Is $`\sin \frac{a}{2}`$ positive or negative?

:::solution Answers
1. $`\frac{\sqrt{2 + \sqrt{2}}}{2}`$
2. $`\sqrt{2} - 1`$, from $`\frac{1 - \cos 45^\circ}{\sin 45^\circ}`$.
3. $`\frac{3}{5}`$, from $`\sqrt{\frac{1}{2} \cdot \frac{18}{25}} = \sqrt{\frac{9}{25}}`$.
4. $`\frac{4}{5}`$
5. $`\frac{3}{4}`$. The half is between 90° and 135°, so the sine is positive.
6. $`-\frac{\sqrt{7}}{4}`$, negative for the same reason.
7. $`2`$, because $`\cos a = -\frac{3}{5}`$ and $`\frac{4}{5} \div \frac{2}{5} = 2`$.
8. Negative. The half is between 180° and 270°.
:::

## Self-check

> [!CHECK]
> - How do the formulas follow from those for $`\sin^2 x`$ and $`\cos^2 x`$?
> - Which angle decides about the sign?
> - Which formula needs no $`\pm`$?

## Checkpoint

You can take squares apart. What about the product of two different waves? [TR33](/tracks/trigonometry/tr33-products-and-beats).
