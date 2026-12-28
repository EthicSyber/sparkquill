---
title: "DM93: Adding points on a curve"
group: "Unit 6: The math behind encryption"
summary: Draw a line through two points of a curve, and you get a third one. That's a group, and it protects your phone.
---
## What you'll learn

- how to add two points on an elliptic curve
- how that works on a prime clock
- why short keys are enough here

## A line and its third point

An **elliptic curve** has the equation

```math
y^2 = x^3 + ax + b
```

It has nothing to do with ellipses, apart from an old story about their length. Here's the one with $`a = -3`$ and $`b = 4`$. A line through two of its points $`P`$ and $`Q`$ meets the curve in a third point $`R`$.

```graph
alt: The curve y squared = x cubed - 3x + 4. A line through the points P and Q on it meets the curve in a third point R. Right below R, mirrored at the x-axis, lies P + Q.
x: -4..4.5
y: -6..6
curve (-2.1958+t^2, t*sqrt((-2.1958+t^2)^2-2.1958(-2.1958+t^2)+1.8216)) for t in -2.4..2.4
line (-2.000, 1.414) (0.000, 2.000)
dashed segment (2.086, 2.611) (2.086, -2.611)
point (-2, 1.414) "P"
point (0, 2) "Q"
point (2.086, 2.611) "R"
point (2.086, -2.611) "P + Q"
```

> [!NOTE]
> **Adding points:** draw the line through $`P`$ and $`Q`$. Mirror its third point $`R`$ at the x-axis. The result is $`P + Q`$.

What if there's no third point, because the line goes straight up? Then the result is an extra point $`O`$, "infinitely far away". It's the zero: $`P + O = P`$. And the mirror image of $`P`$ is $`-P`$.

With that, the points are a **group** ([DM91](/tracks/discrete-math/dm91-same-rules-other-things)). It's even commutative, because the line through $`P`$ and $`Q`$ is the line through $`Q`$ and $`P`$. The hard part is rule 2 with the brackets. It's true, but the proof is long.

## The formulas

The slope of the line is $`m`$. Put the line into the equation, and with Vieta's rule from [algebra 2](/tracks/algebra-2), the third solution falls out:

> [!NOTE]
> ```math
> m = \frac{y_2 - y_1}{x_2 - x_1} \qquad x_3 = m^2 - x_1 - x_2 \qquad y_3 = m(x_1 - x_3) - y_1
> ```
>
> For $`P + P`$, take the tangent: $`m = \frac{3x_1^2 + a}{2y_1}`$.

Only plus, minus, times and divided by. So it works in **every field**, also on a prime clock!

## On the clock

Take $`y^2 = x^3 + 2x + 2`$ modulo 17. The smooth curve is gone. What's left are 18 points and $`O`$:

```graph
alt: The 17 points of the curve y squared = x cubed + 2x + 2 modulo 17 as dots, scattered but mirrored at the height 8.5.
x: 0..17
y: 0..17
point (0, 6)
point (0, 11)
point (3, 1)
point (3, 16)
point (5, 1)
point (5, 16)
point (6, 3)
point (6, 14)
point (7, 6)
point (7, 11)
point (9, 1)
point (9, 16)
point (10, 6)
point (10, 11)
point (13, 7)
point (13, 10)
point (16, 4)
point (16, 13)
```

*Double the point $`P = (5, 1)`$.* The slope is $`\frac{3 \cdot 25 + 2}{2} = \frac{77}{2} \equiv \frac{9}{2}`$. The inverse of 2 is 9, so $`m = 81 \equiv 13`$. Then

- $`x = 13^2 - 5 - 5 = 159 \equiv 6`$
- $`y = 13 \cdot (5 - 6) - 1 = -14 \equiv 3`$

So $`2P = (6, 3)`$. Go on: $`3P = (10, 6)`$, $`4P = (3, 1)`$, and so on, until $`19P = O`$. All 19 elements of the group are multiples of $`P`$.

## The lock

- **There:** $`kP`$ is quick. Double again and again, and add up what you need, just as with fast powers.
- **Back:** from $`P`$ and $`kP`$ to $`k`$, nobody knows a good way.

So Diffie–Hellman works here as well. Ada sends $`aP`$, Ben sends $`bP`$, and both get $`abP`$.

And here's the best part: for ordinary clocks, there are methods much better than big steps and small steps. For well-chosen curves, there are none. So shorter keys are enough:

| As hard as trying $`2^{128}`$ keys | Bits |
|---|---|
| RSA, or powers on a prime clock | 3,072 |
| Elliptic curve | 256 |

Small numbers, little battery: your phone does this for nearly every page you open and every message you send. The most famous curve lives on the clock of the prime $`2^{255} - 19`$ and is called Curve25519.

> [!PITFALL]
> $`P + Q`$ doesn't mean that you add the coordinates. $`(5, 1) + (6, 3)`$ is $`(10, 6)`$, not $`(11, 4)`$. That one isn't even on the curve.

> [!TIP]
> `curvepoints(2, 2, 17)` ([try it](/math#curvepoints%282%2C%202%2C%2017%29)) lists the points, `curveadd(2, 2, 17, (5, 1), (6, 3))` ([try it](/math#curveadd%282%2C%202%2C%2017%2C%20%285%2C%201%29%2C%20%286%2C%203%29%29)) adds two of them, and `curvetimes(2, 2, 17, (5, 1), 9)` ([try it](/math#curvetimes%282%2C%202%2C%2017%2C%20%285%2C%201%29%2C%209%29)) takes one 9 times.

## Practice

Take $`y^2 = x^3 + 2x + 2`$ modulo 17 and $`P = (5, 1)`$.

1. Is $`(0, 6)`$ on the curve?
2. Is $`(1, 2)`$ on the curve?
3. What's the $`y`$ of $`-P`$, from 0 to 16?
4. What's $`19P + P`$, as a multiple of $`P`$? Name the number in front of $`P`$, from 0 to 18.
5. What's $`(6, 3) + (6, 14)`$? Is it $`O`$?

Think:

6. Ada's secret is 3, Ben's is 4. Which multiple of $`P`$ is their key?
7. A curve has 19 points with $`O`$. Which orders can a point have, apart from 1?
8. $`y^2 = x^3 + 1`$ modulo 5. How many points have $`x = 0`$?
9. How many doublings do you need for $`64P`$?

:::solution Answers
1. Yes, because $`36 \equiv 2`$, and $`0 + 0 + 2 = 2`$.
2. No. $`2^2 = 4`$, but $`1 + 2 + 2 = 5`$.
3. $`16`$, because $`-1 \equiv 16`$.
4. $`1`$, because $`19P = O`$.
5. Yes. $`14 \equiv -3`$, so the points are mirror images.
6. $`12`$, because $`3 \cdot 4 = 12`$. That's the point $`(0, 11)`$.
7. $`19`$ only, because 19 is prime. That's Lagrange.
8. $`2`$, because $`y^2 \equiv 1`$ has the solutions 1 and 4.
9. $`6`$, because $`64 = 2^6`$.
:::

## Self-check

> [!CHECK]
> - How do you add two points in the drawing?
> - What's the zero of this group?
> - Why are 256 bits enough here, but not for RSA?

## Checkpoint

A lock with one key has a weakness: whoever loses the key, or steals it, decides everything. Better share it among several people: [DM94](/tracks/discrete-math/dm94-a-secret-in-pieces).
