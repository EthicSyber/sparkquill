---
title: "NM36: How far off in between?"
group: "Unit 3: Curves through points"
summary: The error has a formula: distances times a derivative.
---
## What you'll learn

- what the error between the points is made of
- how to promise a limit for it
- how fine a table has to be

## Test it on a function you know

Take four points of the sine curve, at 0, 1, 2 and 3. The cubic through them says 0.97599 at 1.5. The true value is $`\sin 1.5 \approx 0.99749`$. So the error is about 0.0215. Could you have known that in advance?

At the four places, the error is 0. So it has the factor $`x(x - 1)(x - 2)(x - 3)`$, and only the question of how large the rest is stays open. The answer looks a lot like the one for Taylor polynomials in [CA71](/tracks/calculus/ca71-how-good-is-the-copy):

> **The error at $`x`$ is the product of the distances to all $`n`$ places, times a value of the derivative of order $`n`$, divided by $`n!`$.**

```math
f(x) - p(x) = \frac{f^{(n)}(z)}{n!} \cdot (x - x_1)(x - x_2) \cdots (x - x_n)
```

Nobody tells you the place $`z`$. You only know that it's somewhere among the points and $`x`$. But that's enough. If you know how large the derivative can be at most, you have a limit.

## Make a promise

All derivatives of the sine are between $`-1`$ and 1. At $`x = 1.5`$, the product of the distances is

```math
1.5 \cdot 0.5 \cdot (-0.5) \cdot (-1.5) = 0.5625
```

So the error is at most $`\frac{0.5625}{4!} \approx 0.0234`$. The real one was 0.0215. That's a good promise.

```graph
alt: The product of the distances to the places 0, 1, 2 and 3, drawn from -0.4 to 3.4. It is 0 at the places. In the middle, the hill reaches 0.56, near both edges the valleys reach -1, and outside, it shoots up.
title: x(x − 1)(x − 2)(x − 3)
x: -0.8..3.8
y: -1.5..3.5
xstep: 1
ystep: 1
y = x*(x - 1)*(x - 2)*(x - 3) for x in -0.45..3.45
point (0, 0)
point (1, 0)
point (2, 0)
point (3, 0)
```

Look at the product all by itself. It's small in the middle, larger near the edges, and outside, it shoots up. That will be important in the next three lessons.

## How fine does a table have to be?

For a line between two neighbors, the product is $`(x - a)(x - b)`$. It's largest in the middle, where both distances are half of the step $`h`$. That gives $`\frac{h^2}{4}`$, and divided by $`2!`$:

```math
\text{error} \le \frac{h^2}{8} \cdot M
```

$`M`$ is the largest size of the second derivative, so it says how much the curve bends. For a table of sines with the step 0.1, that's $`\frac{0.01}{8} = 0.00125`$. With this table and a line, you get almost three digits.

And a step that's half as long makes the error four times smaller.

> [!PITFALL]
> The formula needs a function with enough derivatives. For a function with a corner, such as the size of a number at 0, or for measurements with noise, it promises nothing.

> [!TIP]
> `howoff(sin(x), [0, 1, 2, 3], 1.5)` ([try it](/math#howoff%28sin%28x%29%2C%20%5B0%2C%201%2C%202%2C%203%5D%2C%201.5%29)) compares the curve through the points with the true value.

## Practice

Take the places 0, 1 and 2.

1. What's the product of the distances at $`x = 0.5`$?
2. All derivatives are between $`-1`$ and 1. What's the largest possible error at 0.5?
3. And if the third derivative is at most 8 in size?
4. What's the error at $`x = 1`$?
5. The function is itself a parabola. What's the error at 0.5?
6. For five points, the derivative of which order is in the formula?
7. A table of cosines has the step 0.2. You use lines. What's the largest possible error?
8. You make the step three times as small. How many times as small does this limit get?
9. $`M = 1`$, and you allow an error of 0.02. What's the largest step?

:::solution Answers
1. $`0.375`$. $`0.5 \cdot (-0.5) \cdot (-1.5)`$
2. $`0.0625`$. $`\frac{0.375}{3!}`$
3. $`0.5`$. 8 times as much
4. $`0`$. 1 is one of the places.
5. $`0`$. Its third derivative is 0, and there's only one parabola through three points.
6. $`5`$. As many as there are points
7. $`0.005`$. $`\frac{0.04}{8}`$
8. $`9`$. $`3^2`$
9. $`0.4`$. $`\frac{h^2}{8} = 0.02`$ gives $`h^2 = 0.16`$.
:::

## Self-check

> [!CHECK]
> - Why is the error 0 at the given places?
> - What do you have to know about a function to promise a limit?
> - What happens to the error of a line if you halve the step?

## Checkpoint

More points mean more factors below the line in $`n!`$. So more points must always be better, right? Almost everyone thinks so at first. [NM37](/tracks/numerical-methods/nm37-more-points-more-trouble) has a surprise for you.
