---
title: "AT52: The same factor"
group: "Unit 5: Sequences and series"
summary: In a geometric sequence you multiply by the same number every time. Its points lie on an exponential curve.
---
## What you'll learn

- how to spot a geometric sequence
- how to write its rule
- how to find the factor from any two terms

## Always times r

$`3, 6, 12, 24`$: each term is 2 times the one before it. A sequence with the same factor every time is **geometric**, and the factor is its **common ratio** $`r`$. To find it, divide a term by the one before it:

```math
r = \frac{a_2}{a_1} = \frac{6}{3} = 2
```

| Sequence | $`r`$ | What happens |
|---|---|---|
| 3, 6, 12, 24 | 2 | it grows faster and faster |
| 80, 40, 20, 10 | $`\frac{1}{2}`$ | it shrinks toward 0 |
| 2, -6, 18, -54 | -3 | it grows, and the signs take turns |
| 5, 5, 5, 5 | 1 | nothing |

## The rule

From the first term to the $`n`$-th there are $`n - 1`$ steps again. This time each step multiplies:

```math
a_n = a_1 \cdot r^{n-1}
```

> **The first term, times the factor to the power of one less than the place.**

For $`3, 6, 12, 24`$ that's $`a_n = 3 \cdot 2^{n-1}`$. The 10th term is $`3 \cdot 2^9 = 1536`$.

```graph
alt: Five points at the places 1 to 5 with the heights 1, 2, 4, 8 and 16. They lie on a dashed curve that gets steeper and steeper.
title: a_n = 2^(n - 1)
x: 0..6
y: 0..18
xstep: 1
ystep: 2
dashed curve (t, 2^(t - 1)) for t in 0..5.1
point (1, 1)
point (2, 2)
point (3, 4)
point (4, 8)
point (5, 16)
```

It's an exponential function ([AT37](/tracks/algebra-2/at37-x-in-the-exponent)) of which you only take the whole places.

## Arithmetic or geometric?

Try both: subtract neighbors, and divide neighbors.

| Sequence | Differences | Quotients | So it's |
|---|---|---|---|
| 4, 12, 20, 28 | 8, 8, 8 | 3, 1.67, 1.4 | arithmetic |
| 4, 12, 36, 108 | 8, 24, 72 | 3, 3, 3 | geometric |
| 4, 9, 16, 25 | 5, 7, 9 | 2.25, 1.78, 1.56 | neither |

## From two terms

*All terms are positive, the 2nd is 12 and the 5th is 96.* From place 2 to place 5 there are 3 steps:

```math
\begin{aligned}
12 \cdot r^3 &= 96 && \text{divide by 12} \\
r^3 &= 8 && \text{take the cube root} \\
r &= 2
\end{aligned}
```

One step back from 12 is 6, so $`a_n = 6 \cdot 2^{n-1}`$.

> [!PITFALL]
> With an even number of steps, there can be two factors. If the 1st term is 5 and the 3rd is 45, then $`r^2 = 9`$, and $`r`$ is 3 or -3. Both $`5, 15, 45`$ and $`5, -15, 45`$ fit.

## When does it pass a million?

*At which place is $`3 \cdot 2^{n-1}`$ larger than 1,000,000 for the first time?* The unknown is in the exponent, so take logarithms ([AT45](/tracks/algebra-2/at45-solve-for-the-exponent)):

```math
\begin{aligned}
3 \cdot 2^{n-1} &> 1000000 && \text{divide by 3, take the logarithm} \\
n - 1 &> \frac{\ln (1000000/3)}{\ln 2} \approx 18.35
\end{aligned}
```

So $`n > 19.35`$, and the first whole place is 20.

> [!NOTE]
> The middle one of three positive neighbors is the square root of the product of the other two: in $`6, 12, 24`$ it's $`\sqrt{6 \cdot 24} = 12`$. That's the **geometric mean**. You've met it in a right triangle ([GE33](/tracks/geometry/ge33-three-in-one)): the altitude is the geometric mean of the two pieces of the hypotenuse.

## Practice

1. Find the rule of 5, 15, 45, 135.
2. Find the rule of 64, 32, 16, 8.
3. Find the rule of 7, -14, 28, -56.
4. $`a_1 = 2`$ and $`r = 3`$. What is $`a_7`$?
5. $`a_1 = 1000`$ and $`r = \frac{1}{10}`$. What is $`a_6`$?
6. $`a_3 = 20`$ and $`a_6 = 160`$. What is $`r`$?
7. $`a_1 = 4`$, $`a_3 = 36`$, and all terms are positive. What is $`a_2`$?
8. Is 2, 6, 12, 20 arithmetic, geometric or neither?
9. At which place is $`5 \cdot 3^{n-1}`$ larger than 100,000 for the first time?
10. A ball bounces back to 80% of its height every time. It falls from 200 cm. How high is the 4th bounce, in centimeters?

:::solution Answers
1. $`a_n = 5 \cdot 3^{n-1}`$
2. $`a_n = 64 \cdot \left(\frac{1}{2}\right)^{n-1}`$
3. $`a_n = 7 \cdot (-2)^{n-1}`$
4. $`1458`$, because $`2 \cdot 3^6 = 1458`$.
5. $`\frac{1}{100}`$
6. $`2`$, because $`r^3 = 8`$.
7. $`12`$
8. Neither. The differences are 4, 6, 8, and the quotients are 3, 2, 5/3.
9. $`11`$, because $`5 \cdot 3^{10} = 295245`$ and $`5 \cdot 3^9 = 98415`$.
10. $`81.92`$, because $`200 \cdot 0.8^4 = 81.92`$.
:::

## Self-check

> [!CHECK]
> - How do you tell an arithmetic sequence from a geometric one?
> - What does a negative factor do?
> - Why can two factors fit when you know the 1st and the 3rd term?
