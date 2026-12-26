---
title: "AL61: The quadratic formula"
group: "Unit 7: Quadratic equations"
summary: Complete the square once with letters, and you have the answer to every quadratic equation.
---
## What you'll learn

- where the quadratic formula comes from
- how to use it safely
- how to shorten the result

## Once, for all of them

Every quadratic equation can be written as $`ax^2 + bx + c = 0`$, where $`a`$ isn't 0. Solve it with letters, by the steps of [AL60](/tracks/algebra/al60-with-a-number-in-front).

Divide by $`a`$, and move the number to the right:

```math
x^2 + \frac{b}{a} x = -\frac{c}{a}
```

Half of $`\frac{b}{a}`$ is $`\frac{b}{2a}`$. Add its square on both sides:

```math
\left(x + \frac{b}{2a}\right)^2 = \frac{b^2}{4a^2} - \frac{c}{a}
```

Bring the right side to one denominator. $`\frac{c}{a}`$ is $`\frac{4ac}{4a^2}`$:

```math
\left(x + \frac{b}{2a}\right)^2 = \frac{b^2 - 4ac}{4a^2}
```

Take the root, and subtract $`\frac{b}{2a}`$. Both parts have the denominator $`2a`$, so they fit on one line:

```math
x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}
```

That's the **quadratic formula**. It's worth learning by heart. And if you ever forget it, you know how to get it back.

## How to use it

Solve $`3x^2 + 7x + 2 = 0`$. Write down the three numbers first: $`a = 3`$, $`b = 7`$, $`c = 2`$.

Then work out what's under the root: $`7^2 - 4 \cdot 3 \cdot 2 = 25`$.

```math
\begin{aligned}
3x^2 + 7x + 2 &= 0 && \text{put the numbers in} \\
x &= \frac{-7 \pm \sqrt{25}}{6} && \text{take the root} \\
x &= \frac{-7 \pm 5}{6} && \text{work out both} \\
x &= -\frac{1}{3} \text{ or } x = -2
\end{aligned}
```

## Mind the signs

Now $`x^2 - 4x - 3 = 0`$. The signs belong to the numbers: $`a = 1`$, $`b = -4`$, $`c = -3`$.

- $`-b`$ is $`4`$, because the opposite of -4 is 4.
- $`b^2`$ is $`(-4)^2 = 16`$. A square is never negative.
- $`-4ac`$ is $`-4 \cdot 1 \cdot (-3) = 12`$. With a negative $`c`$, you add.

```math
\begin{aligned}
x^2 - 4x - 3 &= 0 && \text{put the numbers in} \\
x &= \frac{4 \pm \sqrt{28}}{2} && \sqrt{28} \text{ is } 2\sqrt{7} \\
x &= \frac{4 \pm 2\sqrt{7}}{2} && \text{divide both parts by 2} \\
x &= 2 \pm \sqrt{7}
\end{aligned}
```

> [!PITFALL]
> The $`2a`$ divides **everything** above the line, the $`-b`$ as well. And when you shorten, both parts must be divided: $`\dfrac{4 \pm 2\sqrt{7}}{2}`$ is not $`4 \pm \sqrt{7}`$.

## First bring it into shape

The formula needs 0 on one side. $`x^2 = x + 1`$ is $`x^2 - x - 1 = 0`$, so $`a = 1`$, $`b = -1`$, $`c = -1`$:

```math
x = \frac{1 \pm \sqrt{5}}{2}
```

The positive one, about 1.618, is the golden ratio.

> [!TIP]
> If all three numbers share a factor, divide by it before you start. For $`20x^2 - 40x - 60 = 0`$, use 1, -2 and -3 instead of 20, -40 and -60.

## Practice

Solve with the formula.

1. $`x^2 + 5x + 3 = 0`$
2. $`x^2 - 6x + 2 = 0`$
3. $`2x^2 + x - 6 = 0`$
4. $`3x^2 - 2x - 4 = 0`$
5. $`5x^2 + 2x - 1 = 0`$
6. $`2x^2 = 3x + 1`$
7. $`4x^2 - 4x + 1 = 0`$
8. $`x^2 + x + 1 = 0`$
9. $`10x^2 + 30x - 100 = 0`$

:::solution Answers
1. $`x = \frac{-5 \pm \sqrt{13}}{2}`$
2. $`x = 3 \pm \sqrt{7}`$, from $`\frac{6 \pm \sqrt{28}}{2}`$.
3. $`x = \frac{3}{2} \text{ or } x = -2`$, since $`\sqrt{49} = 7`$.
4. $`x = \frac{1 \pm \sqrt{13}}{3}`$, from $`\frac{2 \pm \sqrt{52}}{6}`$.
5. $`x = \frac{-1 \pm \sqrt{6}}{5}`$
6. $`x = \frac{3 \pm \sqrt{17}}{4}`$. Bring everything to the left first.
7. $`x = \frac{1}{2}`$. Under the root is 0, so plus and minus give the same.
8. No solution, because -3 is under the root.
9. $`x = 2 \text{ or } x = -5`$. Divide by 10 first.
:::

## Self-check

> [!CHECK]
> - What are $`a`$, $`b`$ and $`c`$ in $`x^2 - 9 = 0`$?
> - What's $`-b`$ when $`b = -6`$?
> - Which idea is the formula made of?

## Checkpoint

In the last practice there were two solutions, one, and none. What's under the root decides it: [AL62](/tracks/algebra/al62-the-discriminant).
