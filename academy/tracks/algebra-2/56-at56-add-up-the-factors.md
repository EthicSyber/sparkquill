---
title: "AT56: Add up the factors"
group: "Unit 5: Sequences and series"
summary: A geometric sum has a short formula. The trick is to multiply it by its own factor, and subtract.
---
## What you'll learn

- the formula for a geometric sum
- the trick behind it
- how to use it for grains, tournaments and medicine

## Grains on a chessboard

One grain of rice on the first square, two on the second, four on the third, always twice as many. How many grains are on all 64 squares?

```math
s = 1 + 2 + 4 + \dots + 2^{63}
```

Backwards doesn't help this time, because the columns wouldn't be equal. But **doubling** does. Every term becomes the next one:

```math
\begin{aligned}
2s &= 2 + 4 + 8 + \dots + 2^{64} \\
s &= 1 + 2 + 4 + \dots + 2^{63}
\end{aligned}
```

Subtract the lines. Everything in the middle is in both and cancels out. Only two terms stay: $`s = 2^{64} - 1`$. That's about $`1.8 \cdot 10^{19}`$ grains, more rice than the world grows in centuries.

## The formula

The same with any first term and any factor $`r`$:

```math
\begin{aligned}
s_n &= a_1 + a_1 r + a_1 r^2 + \dots + a_1 r^{n-1} \\
r \cdot s_n &= a_1 r + a_1 r^2 + \dots + a_1 r^{n-1} + a_1 r^n
\end{aligned}
```

Subtract the second line from the first: $`s_n - r \cdot s_n = a_1 - a_1 r^n`$. Take out $`s_n`$ on the left and $`a_1`$ on the right, and divide by $`1 - r`$:

```math
s_n = a_1 \cdot \frac{1 - r^n}{1 - r}
```

> **The first term, times 1 minus $`r^n`$, divided by 1 minus $`r`$.**

It's true for every $`r`$ except 1. With $`r = 1`$ all terms are the same, and the sum is $`n \cdot a_1`$.

For a factor above 1, both differences are negative. Turn both around, and it's easier to work with: $`\frac{r^n - 1}{r - 1}`$ is the same number.

## Use it

*Add up the first 8 terms of 3, 6, 12, …*

```math
s_8 = 3 \cdot \frac{2^8 - 1}{2 - 1} = 3 \cdot 255 = 765
```

*Work out $`\sum_{k=1}^{6} 4 \cdot \left(\frac{1}{2}\right)^{k-1}`$.* The first term is 4, the factor $`\frac{1}{2}`$, and there are 6 terms:

```math
s_6 = 4 \cdot \frac{1 - \left(\frac{1}{2}\right)^6}{1 - \frac{1}{2}} = 8 \cdot \frac{63}{64} = \frac{63}{8}
```

> [!PITFALL]
> Look at the first term and count the terms. $`\sum_{k=0}^{5} 3 \cdot 2^k`$ starts at $`k = 0`$, so the first term is $`3 \cdot 2^0 = 3`$, and there are **6** terms, not 5. The sum is $`3 \cdot (2^6 - 1) = 189`$.

## What if the last term is given?

*Work out 5 + 15 + 45 + … + 3645.* First find out how many there are:

```math
\begin{aligned}
5 \cdot 3^{n-1} &= 3645 && \text{divide by 5} \\
3^{n-1} &= 729 && \text{729 is } 3^6 \\
n - 1 &= 6 \\
n &= 7
\end{aligned}
```

So the sum is $`5 \cdot \frac{3^7 - 1}{3 - 1} = 5465`$.

## You have met this before

Multiply the formula by $`1 - r`$ and take $`a_1 = 1`$:

```math
(1 - r)(1 + r + r^2 + \dots + r^{n-1}) = 1 - r^n
```

For $`n = 2`$ it's $`(1 - r)(1 + r) = 1 - r^2`$, the sum times the difference ([AL43](/tracks/algebra/al43-sum-times-difference)).

## Practice

1. Work out $`1 + 2 + 4 + \dots + 512`$.
2. $`a_1 = 5`$, $`r = 2`$. What's the sum of the first 7 terms?
3. Work out $`\sum_{k=1}^{6} 3^k`$.
4. Work out $`\sum_{k=0}^{4} 10 \cdot 2^k`$.
5. $`a_1 = 81`$, $`r = \frac{1}{3}`$. What's the sum of the first 5 terms?
6. $`a_1 = 1`$, $`r = -2`$. What's the sum of the first 8 terms?
7. Work out $`2 + 6 + 18 + \dots + 1458`$.
8. In a tournament with 64 players, the loser of each match is out. The rounds have $`32 + 16 + 8 + 4 + 2 + 1`$ matches. How many matches is that?
9. You save 1 cent on day 1, 2 cents on day 2, 4 cents on day 3, always twice as much. How many dollars do you have after 20 days?
10. Someone takes 100 mg of a medicine every day. After a day, 40% of it is still in the body. How many milligrams are in the body right after the 5th dose?

:::solution Answers
1. $`1023`$
2. $`635`$
3. $`1092`$, because the first term is 3, and $`3 \cdot \frac{3^6 - 1}{2} = 1092`$.
4. $`310`$
5. $`121`$
6. $`-85`$, because $`\frac{1 - 256}{3} = -85`$.
7. $`2186`$, because there are 7 terms.
8. $`63`$. You can see it without a formula: 63 players have to lose, and everyone loses once.
9. $`10485.75`$, because $`2^{20} - 1 = 1048575`$ cents.
10. $`164.96`$, because $`100 \cdot \frac{1 - 0.4^5}{1 - 0.4} = 164.96`$.
:::

## Self-check

> [!CHECK]
> - What happens to the terms in the middle when you subtract the two lines?
> - Why doesn't the formula work for $`r = 1`$?
> - Which exponent stands in the formula: the last one, or the number of terms?
