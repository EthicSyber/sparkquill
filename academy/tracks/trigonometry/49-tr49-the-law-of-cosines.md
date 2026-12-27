---
title: "TR49: The law of cosines"
group: "Unit 5: Triangles without a right angle"
summary: Pythagoras, with a correction for every angle that isn't 90°.
---
## What you'll learn

- how to find the third side from two sides and the angle between them
- why it's Pythagoras with one more term
- how to go on to the rest of the triangle

## Open the angle

Two sides are 5 and 7 long. With a right angle between them, the third side comes from Pythagoras: $`\sqrt{5^2 + 7^2} \approx 8.6`$. What if you close the angle, or open it further?

```graph
alt: A triangle with a side of 5 along the x-axis, a side of 7 that turns with a slider, and the angle C between them. The square of the third side c is shown. At 90 degrees it is 74, below that it is smaller, and above it is larger.
title: Two sides, and the angle between them
size: equal
grid: none
x: -8..8
y: -1.5..7.8
slider g = 60 (10..170 step 5)
point C = (0, 0)
point B = (5, 0)
point A = (7*cos(g*pi/180), 7*sin(g*pi/180))
polygon A B C
text (2.5, -0.7) "5"
text (3.5*cos(g*pi/180) - 0.6*sin(g*pi/180), 3.5*sin(g*pi/180) + 0.6*cos(g*pi/180)) "7"
show "Angle C in degrees" = g
show "c^2" = 74 - 70*cos(g*pi/180)
show "5^2 + 7^2" = 74
```

Below 90°, $`c^2`$ is less than 74, and above 90° it's more. So Pythagoras needs a correction that is 0 at 90° and changes its sign there. You know something that does that: the cosine.

## Where it comes from

Put $`C`$ at the origin and the side $`b`$ on the x-axis. Then $`A`$ is at $`(b, 0)`$. And $`B`$ is $`a`$ away from the origin at the angle $`C`$, so by [TR4](/tracks/trigonometry/tr04-the-unit-circle) it's at $`(a\cos C, a\sin C)`$. The square of the distance between them is

```math
\begin{aligned}
c^2 &= (a\cos C - b)^2 + (a\sin C)^2 && \text{the distance} \\
&= a^2\cos^2 C - 2ab\cos C + b^2 + a^2\sin^2 C && \text{multiply out} \\
&= a^2(\cos^2 C + \sin^2 C) + b^2 - 2ab\cos C && \text{take out } a^2 \\
&= a^2 + b^2 - 2ab\cos C && \text{Pythagoras}
\end{aligned}
```

The last line is the **law of cosines**. With the letters moved around, it works for each side:

```math
\begin{aligned}
c^2 &= a^2 + b^2 - 2ab\cos C \\
a^2 &= b^2 + c^2 - 2bc\cos A \\
b^2 &= a^2 + c^2 - 2ac\cos B
\end{aligned}
```

> **The side on the left belongs to the angle on the right.** The other two sides are the ones that make this angle.

At 90°, the cosine is 0, and Pythagoras is left over. He was a special case all along.

## Find the third side

*In a triangle, $`a = 5`$, $`b = 8`$ and $`C = 60^\circ`$. How long is $`c`$?*

```math
\begin{aligned}
c^2 &= 5^2 + 8^2 - 2 \cdot 5 \cdot 8 \cdot \cos 60^\circ && \text{the law of cosines} \\
c^2 &= 89 - 40 && \text{the cosine is } \frac{1}{2} \\
c &= 7 && \text{take the root}
\end{aligned}
```

With an obtuse angle, the cosine is negative, and the correction makes $`c`$ longer. *For $`a = 7`$, $`b = 10`$ and $`C = 110^\circ`$:*

```math
\begin{aligned}
c^2 &= 7^2 + 10^2 - 2 \cdot 7 \cdot 10 \cdot \cos 110^\circ \\
c^2 &\approx 196.88 \\
c &\approx 14.03
\end{aligned}
```

> [!PITFALL]
> $`89 - 80\cos 60^\circ`$ isn't $`9\cos 60^\circ`$. The product comes first, and only then you subtract.

## And the rest

Now you have a full pair, $`c`$ and $`C`$. So the law of sines gives you a second angle. Take the one across from the **shorter** side: it can't be obtuse, so $`\sin^{-1}`$ can't trick you. For the triangle with 5, 8 and 7:

```math
\begin{aligned}
\sin A &= \frac{5\sin 60^\circ}{7} && \text{the law of sines} \\
A &\approx 38.2^\circ
\end{aligned}
```

The third angle is what's left of 180°: $`B \approx 81.8^\circ`$.

## Practice

Round sides to two decimals and angles to one.

1. In a triangle, $`a = 3`$, $`b = 8`$ and $`C = 60^\circ`$. How long is $`c`$?
2. In a triangle, $`a = 3`$, $`b = 5`$ and $`C = 120^\circ`$. How long is $`c`$?
3. In a triangle, $`a = 6`$, $`b = 10`$ and $`C = 35^\circ`$. How long is $`c`$?
4. In a triangle, $`b = 9`$, $`c = 12`$ and $`A = 100^\circ`$. How long is $`a`$?
5. In a triangle, $`a = 5`$, $`c = 5\sqrt{2}`$ and $`B = 45^\circ`$. How long is $`b`$?
6. In a triangle, $`a = 7`$, $`b = 9`$ and $`C = 55^\circ`$. How large is $`A`$?
7. The hands of a clock are 10 cm and 14 cm long. How far apart are their tips at 4 o'clock, in centimeters?
8. Two ships leave a harbor. Their courses are 40° apart. How far apart are they, in kilometers, when one has gone 30 km and the other one 45 km?
9. For which angle $`C`$ is $`c^2 = a^2 + b^2 + ab`$?

:::solution Answers
1. $`7`$, because $`9 + 64 - 24 = 49`$.
2. $`7`$, because $`9 + 25 + 15 = 49`$. The cosine is $`-\frac{1}{2}`$.
3. $`6.14`$
4. $`16.2`$
5. $`5`$, because $`25 + 50 - 50 = 25`$.
6. $`49^\circ`$. First, $`c \approx 7.6`$.
7. $`20.88`$. The angle is 120°, and $`\sqrt{436} \approx 20.88`$.
8. $`29.27`$
9. $`120^\circ`$, because $`-2\cos C`$ has to be 1.
:::

## Self-check

> [!CHECK]
> - Which angle belongs into the formula for $`c^2`$?
> - What happens to the formula at 90°?
> - Why do you look for the angle across from the shorter side first?

## Checkpoint

Read backwards, the same law finds the angles from three sides: [TR50](/tracks/trigonometry/tr50-three-sides-three-angles).
