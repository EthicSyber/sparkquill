---
title: "TR53: Where Heron's formula comes from"
group: "Unit 5: Triangles without a right angle"
summary: The area from any three parts, and a proof that you've been waiting for since geometry.
---
## What you'll learn

- how to find the area from one side and the angles
- why Heron's formula is true
- which formula to take for an area

## What you have so far

In [GE53](/tracks/geometry/ge53-triangles-without-a-height), the height $`a\sin C`$ gave you the area from two sides and the angle between them. Here, the area is called $`T`$, because $`A`$ is an angle:

```math
T = \frac{1}{2}ab\sin C
```

## One side and the angles

*A triangle has a side $`a = 10`$, and the angles at its ends are $`B = 40^\circ`$ and $`C = 60^\circ`$. How large is it?*

The third angle is $`A = 80^\circ`$. The law of sines gives $`b = \frac{a\sin B}{\sin A}`$. Put that into the formula for $`T`$:

```math
T = \frac{a^2\sin B\sin C}{2\sin A}
```

With the numbers:

```math
\frac{10^2 \cdot \sin 40^\circ \cdot \sin 60^\circ}{2\sin 80^\circ} \approx 28.26
```

## Heron's formula

Three sides, no angle. The law of cosines knows $`\cos C`$, but the area needs $`\sin C`$. Between the two is Pythagoras, and the difference of two squares:

```math
\sin^2 C = 1 - \cos^2 C = (1 + \cos C)(1 - \cos C)
```

Work out each bracket with $`\cos C = \frac{a^2 + b^2 - c^2}{2ab}`$. The first one:

```math
\begin{aligned}
1 + \cos C &= \frac{2ab + a^2 + b^2 - c^2}{2ab} && \text{one fraction} \\
&= \frac{(a + b)^2 - c^2}{2ab} && \text{a square of a sum} \\
&= \frac{(a + b + c)(a + b - c)}{2ab} && \text{a difference of squares}
\end{aligned}
```

The second one works the same way:

```math
1 - \cos C = \frac{(c + a - b)(c - a + b)}{2ab}
```

Now take half of the perimeter, $`s`$. Then $`a + b + c`$ is $`2s`$. And $`a + b - c`$ is $`2(s - c)`$, because it's the whole perimeter without $`c`$, twice. The other two brackets are $`2(s - b)`$ and $`2(s - a)`$. Four factors of 2 make 16:

```math
\begin{aligned}
T^2 &= \frac{1}{4}a^2b^2\sin^2 C \\
&= \frac{1}{4}a^2b^2 \cdot \frac{16s(s - a)(s - b)(s - c)}{4a^2b^2} \\
&= s(s - a)(s - b)(s - c)
\end{aligned}
```

Take the root, and there it is:

```math
T = \sqrt{s(s - a)(s - b)(s - c)}
```

> **Heron's formula is the law of cosines and Pythagoras, put into $`\frac{1}{2}ab\sin C`$.**

## Which one?

| You have | The area |
|---|---|
| a base and its height | half of their product |
| two sides and the angle between them | $`\frac{1}{2}ab\sin C`$ |
| one side and two angles | $`\frac{a^2\sin B\sin C}{2\sin A}`$ |
| three sides | $`\sqrt{s(s - a)(s - b)(s - c)}`$ |

*A triangle has the sides 7, 8 and 9.* Half of the perimeter is 12, so the area is

```math
\sqrt{12 \cdot 5 \cdot 4 \cdot 3} = 12\sqrt{5} \approx 26.83
```

> [!TIP]
> An area can also lead back to an angle. If $`T = 15`$, $`a = 5`$ and $`b = 12`$, then $`\sin C = \frac{1}{2}`$. Mind the second angle: $`C`$ can be 30° or 150°, and both triangles have the same area.

## Practice

Round to two decimals if the value isn't exact.

1. In a triangle, $`a = 6`$, $`b = 10`$ and $`C = 30^\circ`$. What is its area?
2. In a triangle, $`b = 9`$, $`c = 14`$ and $`A = 115^\circ`$. What is its area?
3. In a triangle, $`a = 12`$, $`B = 50^\circ`$ and $`C = 60^\circ`$. What is its area?
4. In a triangle, $`c = 8`$, $`A = 45^\circ`$ and $`B = 45^\circ`$. What is its area?
5. In a triangle, $`a = 9`$, $`b = 10`$ and $`c = 17`$. What is its area?
6. In a triangle, $`a = 4`$, $`b = 5`$ and $`c = 7`$. What is its area? Give the exact value.
7. A triangle has the area 20, and two of its sides are 8 and 10. How large can the angle between them be?
8. What is the largest area that a triangle with two sides of 6 and 11 can have?
9. A triangular piece of land has sides of 120 m, 150 m and 210 m. How many square meters is it? Round to a whole number.

:::solution Answers
1. $`15`$, because $`\sin 30^\circ = \frac{1}{2}`$.
2. $`57.1`$, from $`\frac{1}{2} \cdot 9 \cdot 14 \cdot \sin 115^\circ`$.
3. $`50.83`$, from $`\frac{12^2 \cdot \sin 50^\circ \cdot \sin 60^\circ}{2\sin 70^\circ}`$.
4. $`16`$. It's half of a square with the diagonal 8.
5. $`36`$, from $`\sqrt{18 \cdot 9 \cdot 8 \cdot 1}`$.
6. $`4\sqrt{6}`$, from $`\sqrt{8 \cdot 4 \cdot 3 \cdot 1}`$.
7. $`30^\circ`$ or $`150^\circ`$, because the sine is $`\frac{1}{2}`$.
8. $`33`$, with a right angle. No sine is larger than 1.
9. $`8818`$, from $`\sqrt{240 \cdot 120 \cdot 90 \cdot 30}`$.
:::

## Self-check

> [!CHECK]
> - Which formula do you take for one side and two angles?
> - Which two laws are inside Heron's formula?
> - Why can one area belong to two angles?

## Checkpoint

You have everything there is to know about a triangle. Time to go outside, and first to sea: [TR54](/tracks/trigonometry/tr54-set-a-course).
