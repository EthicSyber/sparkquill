---
title: "RA26: Multiply two sums"
group: "Unit 2: Infinite sums"
summary: Two series can be multiplied like two polynomials, as long as one of them converges absolutely.
---
## What you'll learn

- how to collect the products of two endless sums
- when the result is right, and when it isn't even a number
- why $`e^x \cdot e^y = e^{x + y}`$

## Collect by the total

How do you multiply $`(a_0 + a_1 + a_2 + \dots)(b_0 + b_1 + b_2 + \dots)`$? Every $`a_i`$ meets every $`b_j`$, so there's a whole table of products. For polynomials, you collect the products with the same power of $`x`$: those with $`i + j = n`$. Do the same here:

```math
c_n = a_0 b_n + a_1 b_{n - 1} + a_2 b_{n - 2} + \dots + a_n b_0
```

The series $`\sum c_n`$ is the **Cauchy product**. Each $`c_n`$ is a finite sum, one diagonal of the table.

*An example:* $`a_n = b_n = q^n`$ with $`-1 < q < 1`$. Then $`c_n = q^n + q^n + \dots + q^n = (n + 1)q^n`$. So if the product rule holds,

```math
\sum_{n=0}^{\infty} (n + 1) q^n = \left(\frac{1}{1 - q}\right)^2
```

For $`q = \frac{1}{2}`$, that says $`1 + \frac{2}{2} + \frac{3}{4} + \frac{4}{8} + \dots = 4`$.

> [!NOTE]
> **Products of series.** If $`\sum a_n = s`$ and $`\sum b_n = t`$ both converge absolutely, then $`\sum c_n = s \cdot t`$, and it converges absolutely.

> **Why?** The square with all products $`a_i b_j`$ for $`i, j \le N`$ adds up to $`s_N \cdot t_N`$, and that goes to $`s \cdot t`$. The sum $`c_0 + \dots + c_N`$ is the triangle with $`i + j \le N`$. The difference is the part of the square outside the triangle. There, $`i`$ or $`j`$ is above $`\frac{N}{2}`$. So its size is at most
>
> ```math
> A \cdot (\text{rest of } \sum |b_j| \text{ after } \tfrac{N}{2}) + B \cdot (\text{rest of } \sum |a_i| \text{ after } \tfrac{N}{2})
> ```
>
> with $`A = \sum |a_n|`$ and $`B = \sum |b_n|`$. Both rests go to 0. The same steps with $`|a_i|`$ and $`|b_j|`$ show that the sizes have a ceiling. ∎

In fact, it's enough if **one** of the two converges absolutely and the other one just converges (Mertens). Then $`\sum c_n`$ converges to $`s \cdot t`$, too.

## When both need their signs

Take $`a_n = b_n = \frac{(-1)^n}{\sqrt{n + 1}}`$. Both series converge, but only conditionally. The product terms have the size

```math
|c_n| = \sum_{i=0}^{n} \frac{1}{\sqrt{i + 1}\sqrt{n - i + 1}} \ge \sum_{i=0}^{n} \frac{1}{\sqrt{n + 1}\sqrt{n + 1}} = 1
```

They don't go to 0! So $`\sum c_n`$ diverges, though both factors converge. Without absolute convergence, even multiplying is dangerous.

## The most important product

For each number $`x`$, $`\sum \frac{x^n}{n!}`$ converges absolutely ([RA21](/tracks/real-analysis/ra21-each-one-a-share)). Call its sum $`E(x)`$. What's $`E(x) \cdot E(y)`$?

```math
c_n = \sum_{i=0}^{n} \frac{x^i}{i!} \cdot \frac{y^{n - i}}{(n - i)!} = \frac{1}{n!}\sum_{i=0}^{n} \binom{n}{i} x^i y^{n - i} = \frac{(x + y)^n}{n!}
```

The last step is the binomial theorem ([DM37](/tracks/discrete-math/dm37-the-sum-of-two)). So $`E(x) \cdot E(y) = E(x + y)`$. From a series alone, you get the rule that makes $`E`$ a power: $`E(2) = E(1)^2 = e^2`$.

> [!PITFALL]
> $`\sum a_n b_n`$ isn't the product of $`\sum a_n`$ and $`\sum b_n`$. For $`a_n = b_n = \frac{1}{2^n}`$ from $`n = 0`$ on, it's $`\frac{4}{3}`$, and the product is 4.

> [!TIP]
> `seriesproduct(1/2^n, 1/3^n, 5)` ([try it](/math#seriesproduct%281%2F2%5En%2C%201%2F3%5En%2C%205%29)) lists the first terms $`c_n`$. Both series start at $`n = 0`$.

## Practice

Here $`a_n = \frac{1}{2^n}`$ and $`b_n = \frac{1}{3^n}`$ from $`n = 0`$ on.

1. What's $`c_1`$?
2. What's $`c_2`$?
3. What's $`\sum c_n`$?

And now:

4. $`a = (1, 2, 3, 0, 0, \dots)`$ and $`b = (4, 5, 0, 0, \dots)`$. What are $`c_0`$ to $`c_3`$?
5. $`a_n = 1`$ for all $`n`$ and $`b_n = n`$. What's $`c_3`$?
6. What's $`\sum_{n=0}^{\infty} (n + 1) \left(\frac{1}{3}\right)^n`$?
7. $`\sum a_n = 5`$ absolutely, $`\sum b_n = -2`$ conditionally. What's $`\sum c_n`$?
8. What's $`E(3) \cdot E(-3)`$?
9. $`a = (1, 1, 1)`$ and $`b = (1, 1, 1)`$, and then only zeros. What's $`c_2`$?

:::solution Answers
1. $`1 \cdot \frac{1}{3} + \frac{1}{2} \cdot 1 = \frac{5}{6}`$.
2. $`\frac{1}{9} + \frac{1}{6} + \frac{1}{4} = \frac{19}{36}`$.
3. $`2 \cdot \frac{3}{2} = 3`$.
4. $`4, 13, 22, 15`$. It's $`(1 + 2x + 3x^2)(4 + 5x)`$.
5. $`3 + 2 + 1 + 0 = 6`$.
6. $`\left(\frac{3}{2}\right)^2 = \frac{9}{4}`$.
7. $`-10`$. One of them converges absolutely, and that's enough.
8. $`E(0) = 1`$.
9. $`1 + 1 + 1 = 3`$. It's the middle number of $`(1 + x + x^2)^2`$.
:::
