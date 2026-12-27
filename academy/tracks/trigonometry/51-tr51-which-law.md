---
title: "TR51: Which law?"
group: "Unit 5: Triangles without a right angle"
summary: Look at what you have. It picks the law for you.
---
## What you'll learn

- how the given parts decide where you start
- how to solve a whole triangle in a good order
- how to keep rounding errors small

## Is there a pair?

A **pair** is a side and the angle across from it. That's the whole question:

> **If you have a pair, take the law of sines. If you don't, take the law of cosines.**

| You have | Is there a pair? | Start with |
|---|---|---|
| two angles and a side | yes, after $`180^\circ`$ minus the two | law of sines |
| two sides and an angle across from one | yes | law of sines, and count the triangles |
| two sides and the angle between them | no | law of cosines |
| three sides | no | law of cosines, for the largest angle |
| three angles | no side at all | nothing: only the shape is fixed |

After the first step, you always have a pair.

## A garden

*A garden is a triangle. Two of its sides are 20 m and 30 m long, with an angle of 75° between them. How long is the fence around it, and how large is the garden?*

Call the sides $`a = 20`$ and $`b = 30`$, and the angle $`C = 75^\circ`$. It's between the sides, so there's no pair:

```math
\begin{aligned}
c^2 &= 20^2 + 30^2 - 2 \cdot 20 \cdot 30 \cdot \cos 75^\circ && \text{the law of cosines} \\
c^2 &\approx 989.42 \\
c &\approx 31.46
\end{aligned}
```

The fence is $`20 + 30 + 31.46 = 81.46`$ meters long. For the area, you don't even need $`c`$. [GE53](/tracks/geometry/ge53-triangles-without-a-height) has a formula for two sides and the angle between them:

```math
\frac{1}{2} \cdot 20 \cdot 30 \cdot \sin 75^\circ \approx 289.78
```

So it's about 290 square meters. If you want the angles, too, there's a pair now. Take the shorter side:

```math
\begin{aligned}
\sin A &= \frac{20\sin 75^\circ}{31.46} \\
A &\approx 37.9^\circ
\end{aligned}
```

And $`B`$ is about 67.1°, because $`180 - 75 - 37.9 = 67.1`$.

## Three habits

1. **Draw it**, even badly, and write every part where it belongs. Most mistakes are a side next to the wrong angle.
2. **Go back to the given numbers** whenever you can. If you go on with a rounded one, keep two more decimals than you need.
3. **Check the order** at the end: the longest side across from the largest angle, and the shortest across from the smallest.

> [!TIP]
> Not sure? The law of cosines can do more. It never gives you a false angle, and it even solves the case with two triangles: there, it's a quadratic equation for the third side, and its positive solutions are the triangles.

## Practice

Round sides and areas to two decimals and angles to one.

1. In a triangle, $`a = 9`$, $`b = 14`$ and $`C = 48^\circ`$. How long is $`c`$?
2. In a triangle, $`A = 65^\circ`$, $`C = 80^\circ`$ and $`b = 11`$. How long is $`c`$?
3. In a triangle, $`a = 12`$, $`b = 15`$ and $`c = 20`$. How large is $`C`$?
4. In a triangle, $`b = 6`$, $`c = 11`$ and $`C = 95^\circ`$. How large is $`B`$?
5. In a triangle, $`a = 13`$, $`c = 8`$ and $`B = 120^\circ`$. How long is $`b`$?
6. In a triangle, $`a = 9`$, $`b = 14`$ and $`C = 48^\circ`$. What is its area?
7. In a triangle, $`a = 10`$, $`B = 35^\circ`$ and $`C = 85^\circ`$. What is its area?
8. In a triangle, $`b = 7`$, $`c = 9`$ and $`A = 82^\circ`$. How large is $`B`$?
9. Two sides of a triangular sail are 5 m and 6 m long, with an angle of 100° between them. How long is the third side, in meters?

:::solution Answers
1. $`10.41`$. No pair, so it's the law of cosines.
2. $`18.89`$. The third angle, $`B = 35^\circ`$, makes a pair with $`b`$.
3. $`94.9^\circ`$, from the law of cosines.
4. $`32.9^\circ`$. There's a pair, $`c`$ and $`C`$. And $`c`$ is the longer side, so there's only one triangle.
5. $`18.36`$, because $`169 + 64 + 104 = 337`$.
6. $`46.82`$, from $`\frac{1}{2} \cdot 9 \cdot 14 \cdot \sin 48^\circ`$.
7. $`32.99`$. First, $`b = \frac{10\sin 35^\circ}{\sin 60^\circ}`$.
8. $`40.8^\circ`$. First, $`a \approx 10.61`$.
9. $`8.45`$
:::

## Self-check

> [!CHECK]
> - What's a pair?
> - Which two cases start with the law of cosines?
> - How can you see at the end that something went wrong?

## Checkpoint

$`\frac{a}{\sin A}`$ is the same for all three sides. But the same as **what**? This number is a length, and you can draw it: [TR52](/tracks/trigonometry/tr52-the-same-number-three-times).
