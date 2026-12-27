---
title: "TR61: The dot product"
group: "Unit 6: Vectors and polar form"
summary: Multiply part by part and add. Out comes one number, and it knows the angle between two arrows.
---
## What you'll learn

- how to work out a dot product
- how to find the angle between two vectors
- how to see at once whether they're perpendicular

## One number from two arrows

The **dot product** of two vectors is quick to calculate: first times first, plus second times second.

```math
(4, 3) \cdot (5, 12) = 4 \cdot 5 + 3 \cdot 12 = 56
```

> [!PITFALL]
> The result is a **number**, and not a vector. If you've written $`(20, 36)`$, you forgot to add.

## What does it mean?

Turn the arrows, and see when the dot product is large, when it's 0, and when it's negative:

```graph
alt: Two arrows a and b from the origin whose tips can be moved. The angle between them, in degrees, and the dot product are shown.
title: The dot product and the angle
x: -6..6
y: -5..5
xstep: 1
ystep: 1
size: equal
point O = (0, 0)
drag A = (4, 1) step 1
drag B = (1, 4) step 1
vector O A "a"
vector O B "b"
show "dot product" = A_x*B_x + A_y*B_y
show "angle between them" = angle(A, O, B)
```

- Less than 90° between them: it's **positive**.
- Exactly 90°: it's **0**.
- More than 90°: it's **negative**.

You've seen something that behaves like this in [TR49](/tracks/trigonometry/tr49-the-law-of-cosines): the cosine. And really, if $`\theta`$ is the angle between the two vectors, then

```math
\vec{a} \cdot \vec{b} = |\vec{a}| \cdot |\vec{b}| \cdot \cos\theta
```

## Why?

The tips of $`\vec{a}`$ and $`\vec{b}`$ and the origin make a triangle. The side across from $`\theta`$ is $`\vec{a} - \vec{b}`$. Write down its square in two ways. The **law of cosines** says

```math
|\vec{a} - \vec{b}|^2 = |\vec{a}|^2 + |\vec{b}|^2 - 2 \cdot |\vec{a}| \cdot |\vec{b}| \cdot \cos\theta
```

And with components, the squares of $`a_x - b_x`$ and $`a_y - b_y`$ multiply out to

```math
|\vec{a} - \vec{b}|^2 = |\vec{a}|^2 + |\vec{b}|^2 - 2 \cdot (a_x b_x + a_y b_y)
```

Both are the same number, so what comes after the minus must be the same, too. That's the formula.

## Find the angle

Solve the formula for the cosine:

```math
\cos\theta = \frac{\vec{a} \cdot \vec{b}}{|\vec{a}| \cdot |\vec{b}|}
```

*What's the angle between $`(4, 3)`$ and $`(5, 12)`$?* The dot product is 56, and the lengths are 5 and 13:

```math
\begin{aligned}
\cos\theta &= \frac{56}{5 \cdot 13} \\
\theta &\approx 30.5^\circ
\end{aligned}
```

No sketch, no quadrants, no case that needs 180° more: $`\cos^{-1}`$ gives an angle from 0° to 180°, and the angle between two arrows is always one of those.

## Perpendicular

The cosine of 90° is 0. So you can test for a right angle without any angle:

> **Two vectors, neither of them zero, are perpendicular exactly when their dot product is 0.**

*Is $`(6, -4)`$ perpendicular to $`(2, 3)`$?* $`6 \cdot 2 + (-4) \cdot 3 = 0`$. Yes.

To **make** a perpendicular vector, swap the two components and change one sign: $`(a, b)`$ and $`(-b, a)`$ have the dot product $`-ab + ab = 0`$.

> [!TIP]
> A vector times itself gives the square of its length: $`(3, 4) \cdot (3, 4) = 25`$. In the [math tools](/math#angle%28[4,%203],%20[5,%2012]%29), `angle([4, 3], [5, 12])` shows all the steps.

## Practice

Give angles in degrees.

1. What is $`(2, 3) \cdot (4, -1)`$?
2. What is $`(1, 7) \cdot (-7, 1)`$?
3. What's the angle between $`(1, 0)`$ and $`(1, \sqrt{3})`$?
4. What's the angle between $`(3, 4)`$ and $`(4, 3)`$, to one decimal?
5. What's the angle between $`(2, 1)`$ and $`(-1, 3)`$, to one decimal?
6. For which $`k`$ is $`(k, 6)`$ perpendicular to $`(3, -2)`$?
7. $`\vec{a}`$ has the length 5, $`\vec{b}`$ has the length 8, and the angle between them is 120°. What's their dot product?
8. Two vectors have the lengths 6 and 7, and their dot product is 42. What's the angle between them?
9. A triangle has the corners $`A = (1, 1)`$, $`B = (5, 3)`$ and $`C = (2, 4)`$. How large is the angle at $`A`$?

:::solution Answers
1. $`5`$, from $`8 - 3`$.
2. $`0`$. They're perpendicular.
3. $`60^\circ`$, because the cosine is $`\frac{1}{2}`$.
4. $`16.3^\circ`$, from $`\cos^{-1} \frac{24}{25}`$.
5. $`81.9^\circ`$. The dot product is 1, and the lengths are $`\sqrt{5}`$ and $`\sqrt{10}`$.
6. $`4`$, because $`3k - 12`$ has to be 0.
7. $`-20`$, from $`5 \cdot 8 \cdot \left(-\frac{1}{2}\right)`$.
8. $`0^\circ`$. The cosine is 1, so they point in the same direction.
9. $`45^\circ`$. The arrows from $`A`$ are $`(4, 2)`$ and $`(1, 3)`$, so the cosine is $`\frac{10}{\sqrt{20} \cdot \sqrt{10}}`$.
:::

## Self-check

> [!CHECK]
> - Is a dot product a number or a vector?
> - What does its sign tell you?
> - Which law is behind the formula with the cosine?

## Checkpoint

The dot product can do more than angles. It also tells you how much of one arrow lies along another: [TR62](/tracks/trigonometry/tr62-shadows-and-work).
