---
title: "TR47: The law of sines"
group: "Unit 5: Triangles without a right angle"
summary: The longer the side, the larger the angle across from it. The sines say exactly how much larger.
---
## What you'll learn

- how a side and the angle across from it belong together
- how to find a side from two angles and one side
- why you don't need a right angle for that

## The names

From here on, one habit saves a lot of words. The corners are $`A`$, $`B`$ and $`C`$, and so are the angles at them. The side **across** from each angle has the same letter, but small: $`a`$ is across from $`A`$, $`b`$ from $`B`$, and $`c`$ from $`C`$.

Sine, cosine and tangent were made for right triangles. If there's no right angle, make one: draw a height.

## One height, two sines

The height from $`C`$ cuts the triangle into two right triangles. It's a side of both:

```graph
alt: A triangle with the corners A on the left, B on the right and C at the top. The side across from A is a, the one across from B is b. The dashed height h goes from C straight down to the side c.
title: The height belongs to both sides
size: equal
grid: none
x: -1..11
y: -1..7
point A = (0, 0)
point B = (10, 0)
point C = (6, 6)
point H = (6, 0)
polygon A B C
dashed segment C H "h"
angle B A C
angle C B A
angle A H C
text (2.5, 3.4) "b"
text (8.5, 3.4) "a"
text (4.5, -0.5) "c"
```

On the left, $`\sin A = \frac{h}{b}`$. On the right, $`\sin B = \frac{h}{a}`$. Solve both for $`h`$, and you have the same height twice:

```math
b\sin A = a\sin B
```

Divide by both sines. And since nothing is special about this height, the same is true for $`c`$ and $`C`$. That's the **law of sines**:

```math
\frac{a}{\sin A} = \frac{b}{\sin B} = \frac{c}{\sin C}
```

> **In a triangle, each side divided by the sine of the angle across from it gives the same number.**

What if $`B`$ is obtuse, and the height lands outside of the triangle? Then the right triangle has the angle $`180^\circ - B`$, and that has the same sine ([TR11](/tracks/trigonometry/tr11-mirrors-and-turns)). The law stays true.

## Find a side

*Two angles of a triangle are $`A = 50^\circ`$ and $`B = 60^\circ`$, and the side between them is $`c = 10`$. How long is $`a`$?*

The law needs a side and the angle **across** from it. The one across from $`c`$ is missing, but the three make 180°, so $`C = 70^\circ`$. Now you have a full pair, $`c`$ and $`C`$:

```math
\begin{aligned}
\frac{a}{\sin 50^\circ} &= \frac{10}{\sin 70^\circ} && \text{the law of sines} \\
a &= \frac{10\sin 50^\circ}{\sin 70^\circ} && \text{times } \sin 50^\circ \\
a &\approx 8.15
\end{aligned}
```

In the same way, $`b = \frac{10\sin 60^\circ}{\sin 70^\circ} \approx 9.22`$. Look at the order: 50°, 60°, 70° and 8.15, 9.22, 10. The longest side is across from the largest angle, as in [GE18](/tracks/geometry/ge18-the-longest-side).

> [!PITFALL]
> Twice the angle doesn't mean twice the side. The sides go with the **sines** of the angles, and $`\sin 60^\circ`$ isn't twice $`\sin 30^\circ`$.

## When does it work?

You need one full pair, a side and the angle across from it, and one more part. If you know **two angles**, you always get that pair, because the third angle is free.

> [!TIP]
> The [math tools](/math#triangle%28A%20=%2050°,%20B%20=%2060°,%20c%20=%2010%29) work out the whole triangle, with the steps: `triangle(A = 50°, B = 60°, c = 10)`.

## Practice

Round sides to two decimals.

1. In a triangle, $`a = 12`$, $`A = 30^\circ`$ and $`B = 45^\circ`$. How long is $`b`$?
2. In a triangle, $`A = 40^\circ`$, $`B = 75^\circ`$ and $`c = 20`$. How long is $`a`$?
3. In a triangle, $`A = 40^\circ`$, $`B = 75^\circ`$ and $`c = 20`$. How long is $`b`$?
4. In a triangle, $`A = 110^\circ`$, $`B = 25^\circ`$ and $`a = 15`$. How long is $`b`$?
5. In a triangle, $`a = 8`$, $`A = 50^\circ`$ and $`C = 70^\circ`$. How long is $`c`$?
6. In a triangle, $`b = 9`$, $`B = 60^\circ`$ and $`C = 60^\circ`$. How long is $`a`$?
7. In a triangle, $`\sin A`$ is twice as large as $`\sin B`$, and $`b = 7`$. How long is $`a`$?
8. Ana and Ben stand 100 m apart on a straight shore and look at the same buoy. The angle between the shore and the buoy is 62° at Ana and 71° at Ben. How far is the buoy from Ana, in meters?

:::solution Answers
1. $`16.97`$, from $`\frac{12\sin 45^\circ}{\sin 30^\circ}`$.
2. $`14.18`$. The third angle is 65°, so it's $`\frac{20\sin 40^\circ}{\sin 65^\circ}`$.
3. $`21.32`$, from $`\frac{20\sin 75^\circ}{\sin 65^\circ}`$.
4. $`6.75`$, from $`\frac{15\sin 25^\circ}{\sin 110^\circ}`$.
5. $`9.81`$, from $`\frac{8\sin 70^\circ}{\sin 50^\circ}`$.
6. $`9`$. All three angles are 60°, so all sides are equal.
7. $`14`$. The sides go with the sines.
8. $`129.28`$. The angle at the buoy is 47°. Ana's distance is across from Ben's angle: $`\frac{100\sin 71^\circ}{\sin 47^\circ}`$.
:::

## Self-check

> [!CHECK]
> - Which side belongs to which angle?
> - Why does one height give you two sines?
> - What do you need before you can use the law of sines?

## Checkpoint

The law of sines finds angles, too. But there, it sometimes has two answers: [TR48](/tracks/trigonometry/tr48-two-triangles-one-or-none).
