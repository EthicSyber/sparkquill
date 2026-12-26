---
title: "GE33: Three similar triangles in one"
group: "Unit 5: Right triangles"
summary: Drop a perpendicular from the right angle, and one triangle turns into three of the same shape.
---
## What you'll learn

- how the names in a right triangle go
- why its altitude makes two triangles that are similar to the whole
- how to find the altitude and the legs from two pieces

## The parts of a right triangle

The side opposite the right angle is the **hypotenuse**, and the two others are the **legs** ([GE17](/tracks/geometry/ge17-right-triangles)). It's common to call the legs $`a`$ and $`b`$ and the hypotenuse $`c`$, with each side opposite the angle with the same letter: $`a`$ lies opposite $`A`$.

Now drop a perpendicular from the right angle at $`C`$ to the hypotenuse. It's an **altitude** of the triangle, and it's called $`h`$. It cuts the hypotenuse into two pieces, $`p`$ and $`q`$.

```graph
alt: A right triangle A B C with the right angle at C. The altitude h from C meets the hypotenuse A B at D and cuts it into q, next to A, and p, next to B.
title: One line, three right triangles
grid: none
x: -1..11
y: -1.1..5.8
point A = (0, 0)
point B = (10, 0)
point C = (3.6, 4.8)
point D = (3.6, 0)
polygon A B C
segment C D
angle A C B
angle C D B
text (1.4, 2.8) "b"
text (7.3, 2.8) "a"
text (4, 2) "h"
text (1.8, -0.5) "q"
text (6.8, -0.5) "p"
```

## All three have the same shape

Compare the small triangle on the left, $`\triangle ACD`$, with the whole one, $`\triangle ABC`$:

- both have a right angle, at $`D`$ and at $`C`$
- both have the angle at $`A`$

By AA, they're similar. In the same way, the one on the right, $`\triangle CBD`$, shares the angle at $`B`$ with the whole one. So both small ones are similar to the large one, and to each other:

```math
\triangle ABC \sim \triangle ACD \sim \triangle CBD
```

> **The altitude from the right angle cuts a right triangle into two triangles that are similar to it.**

## What you get from it

Similar triangles give proportions. Three of them are worth remembering.

**The two small ones.** In the order of the letters, $`h`$ and $`q`$ in $`\triangle ACD`$ match $`p`$ and $`h`$ in $`\triangle CBD`$. Cross multiply:

```math
\begin{aligned}
\frac{h}{q} &= \frac{p}{h} && \text{cross multiply} \\
h^2 &= p \cdot q
\end{aligned}
```

**A small one and the whole one.** In each, take the hypotenuse over the leg next to the shared angle:

```math
\begin{aligned}
\frac{c}{a} &= \frac{a}{p} && \text{cross multiply} \\
a^2 &= c \cdot p
\end{aligned}
```

And with the other small one, $`b^2 = c \cdot q`$.

> **The square of a leg is the hypotenuse times the piece next to that leg.**

## Use it

*In the drawing, $`q = 3.6`$ and $`p = 6.4`$. How long is $`h`$?*

```math
\begin{aligned}
h^2 &= 3.6 \cdot 6.4 && \text{multiply} \\
h^2 &= 23.04
\end{aligned}
```

A length is positive, so $`h = \sqrt{23.04} = 4.8`$. And the legs? The whole hypotenuse is $`3.6 + 6.4 = 10`$ long, so $`a^2 = 10 \cdot 6.4 = 64`$ and $`a = 8`$. In the same way, $`b^2 = 10 \cdot 3.6 = 36`$ and $`b = 6`$.

> [!PITFALL]
> $`a^2 = c \cdot p`$ needs the **whole** hypotenuse $`c`$, not the other piece. Only $`h^2`$ uses both pieces.

> [!TIP]
> $`\sqrt{p \cdot q}`$ is called the **geometric mean** of $`p`$ and $`q`$. A rectangle with the sides $`p`$ and $`q`$ covers as much as a square with sides of that length.

## Practice

The altitude from the right angle cuts the hypotenuse into $`p`$, next to $`a`$, and $`q`$, next to $`b`$.

1. $`p = 9`$ and $`q = 4`$. How long is $`h`$?
2. $`p = 16`$ and $`q = 9`$. How long is $`a`$?
3. $`p = 16`$ and $`q = 9`$. How long is $`b`$?
4. $`h = 12`$ and $`q = 8`$. How long is $`p`$?
5. $`c = 20`$ and $`p = 5`$. How long is $`a`$?
6. $`b = 6`$ and $`q = 4`$. How long is the hypotenuse?
7. $`p = 8`$ and $`q = 2`$. How long is $`h`$?
8. $`\angle A`$ is 34°. How large are the two angles that $`h`$ makes at $`C`$?
9. When is $`h`$ exactly half as long as the hypotenuse?

:::solution Answers
1. 6, because $`\sqrt{9 \cdot 4} = 6`$.
2. 20. The hypotenuse is 25, and $`\sqrt{25 \cdot 16} = 20`$.
3. 15, because $`\sqrt{25 \cdot 9} = 15`$.
4. 18, because $`12^2 \div 8 = 18`$.
5. 10, because $`\sqrt{20 \cdot 5} = 10`$.
6. 9, because $`6^2 \div 4 = 9`$.
7. 4, because $`\sqrt{8 \cdot 2} = 4`$.
8. 56° in $`\triangle ACD`$, because $`90 - 34 = 56`$. The other one is 34°, as large as $`\angle A`$.
9. When both legs are equal. Then the altitude goes to the middle, and all three triangles are isosceles.
:::

## Self-check

> [!CHECK]
> - Which angle does each small triangle share with the large one?
> - What does $`h^2`$ equal? And $`a^2`$?
> - Why are the two small triangles similar to each other?

## Checkpoint

Look at $`a^2 = c \cdot p`$ and $`b^2 = c \cdot q`$ again. What do you get when you add them? [GE34](/tracks/geometry/ge34-the-theorem-of-pythagoras).
