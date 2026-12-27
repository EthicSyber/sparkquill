---
title: "TR50: Three sides, three angles"
group: "Unit 5: Triangles without a right angle"
summary: Turn the law of cosines around, and three lengths give you every angle.
---
## What you'll learn

- how to find an angle from three sides
- how to see at once whether a triangle has an obtuse angle
- which angle to look for first

## Turn it around

Three sides fix a triangle ([GE15](/tracks/geometry/ge15-three-sides)), so they fix its angles, too. Solve the law of cosines for the cosine:

```math
\begin{aligned}
c^2 &= a^2 + b^2 - 2ab\cos C \\
2ab\cos C &= a^2 + b^2 - c^2 \\
\cos C &= \frac{a^2 + b^2 - c^2}{2ab}
\end{aligned}
```

> **The two sides that make the angle are added and multiplied. The side across is subtracted.**

*A triangle has the sides $`a = 5`$, $`b = 6`$ and $`c = 7`$. How large is $`C`$?*

```math
\begin{aligned}
\cos C &= \frac{5^2 + 6^2 - 7^2}{2 \cdot 5 \cdot 6} && \text{put the sides in} \\
\cos C &= \frac{1}{5} && \text{12 over 60} \\
C &\approx 78.5^\circ
\end{aligned}
```

There's no second answer to worry about. From 0° to 180°, every cosine belongs to exactly one angle ([TR36](/tracks/trigonometry/tr36-the-other-two-keys)), and an obtuse angle shows itself by a minus.

## The sign knows the kind

The denominator is always positive. So the sign of the cosine comes from the top alone:

```graph
alt: A triangle with the sides 5 and 6 and a third side c that a slider changes. The angle across from c grows with it. It is a right angle when c squared is 61.
title: The third side opens the angle
size: equal
grid: none
x: -6.5..6.5
y: -1..6.6
slider c = 7 (2..10.5 step 0.5)
point C = (0, 0)
point B = (5, 0)
point A = (6*(61 - c^2)/60, 6*sqrt(1 - ((61 - c^2)/60)^2))
polygon A B C
text (2.5, -0.6) "5"
show "5^2 + 6^2 - c^2" = 61 - c^2
show "Angle C in degrees" = acos((61 - c^2)/60)*180/pi
```

| For the longest side $`c`$ | $`\cos C`$ | The triangle is |
|---|---|---|
| $`c^2 < a^2 + b^2`$ | positive | acute |
| $`c^2 = a^2 + b^2`$ | 0 | right |
| $`c^2 > a^2 + b^2`$ | negative | obtuse |

You can say which kind it is without a calculator. For 4, 5 and 8, it's $`16 + 25 < 64`$, so the triangle is obtuse.

## The whole triangle

Start with the **largest** angle, across from the longest side. After that, the other two must be acute, and nothing can go wrong. For 5, 6 and 7, that was $`C`$. Take the same law again for $`A`$:

```math
\begin{aligned}
\cos A &= \frac{6^2 + 7^2 - 5^2}{2 \cdot 6 \cdot 7} \\
\cos A &= \frac{5}{7} \\
A &\approx 44.4^\circ
\end{aligned}
```

And $`B`$ is the rest of 180°, about 57.1°.

> [!PITFALL]
> Three lengths don't always make a triangle. For 2, 3 and 6, the law gives $`\cos C = -\frac{23}{12}`$. No cosine is below -1: the two short sides can't reach each other.

## Practice

Round angles to one decimal.

1. In a triangle, $`a = 3`$, $`b = 5`$ and $`c = 7`$. How large is $`C`$?
2. In a triangle, $`a = 7`$, $`b = 8`$ and $`c = 13`$. How large is $`C`$?
3. In a triangle, $`a = 7`$, $`b = 5`$ and $`c = 8`$. How large is $`A`$?
4. In a triangle, $`a = 4`$, $`b = 5`$ and $`c = 6`$. How large is $`C`$?
5. In a triangle, $`a = 4`$, $`b = 5`$ and $`c = 6`$. How large is $`A`$?
6. In a triangle, $`a = 10`$, $`b = 13`$ and $`c = 17`$. How large is the smallest angle?
7. A triangle has the sides 6, 9 and 12. Is it acute, right or obtuse?
8. A triangle has the sides 8, 9 and 11. Is it acute, right or obtuse?
9. What would $`\cos C`$ be for $`a = 1`$, $`b = 2`$ and $`c = 4`$?

:::solution Answers
1. $`120^\circ`$, because $`\frac{9 + 25 - 49}{30} = -\frac{1}{2}`$.
2. $`120^\circ`$, because $`\frac{49 + 64 - 169}{112} = -\frac{1}{2}`$.
3. $`60^\circ`$, because $`\frac{25 + 64 - 49}{80} = \frac{1}{2}`$.
4. $`82.8^\circ`$, because $`\cos C = \frac{1}{8}`$.
5. $`41.4^\circ`$, because $`\cos A = \frac{3}{4}`$. It's exactly half of $`C`$.
6. $`35.9^\circ`$. It's across from the shortest side.
7. Obtuse, because $`36 + 81 < 144`$.
8. Acute, because $`64 + 81 > 121`$.
9. $`-\frac{11}{4}`$. There's no such triangle.
:::

## Self-check

> [!CHECK]
> - Which side is subtracted?
> - How does a minus tell you that the angle is obtuse?
> - Why do you start with the largest angle?

## Checkpoint

Now you have two laws. Which one do you take when? That's next: [TR51](/tracks/trigonometry/tr51-which-law).
