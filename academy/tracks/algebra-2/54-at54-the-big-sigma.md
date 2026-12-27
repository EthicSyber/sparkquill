---
title: "AT54: The big sigma"
group: "Unit 5: Sequences and series"
summary: A capital sigma says: put these numbers in one after another, and add up what you get.
---
## What you'll learn

- how to read and write $`\sum`$
- how to work out a short sum
- three rules that take long sums apart

## Short for "add them all up"

Add the terms of a sequence, and you have a **series**. $`1 + 4 + 9 + 16 + 25`$ is one. For a long one there's a sign, the Greek capital letter sigma, an S for "sum":

```math
\sum_{k=1}^{5} k^2 = 1^2 + 2^2 + 3^2 + 4^2 + 5^2 = 55
```

- Below it: which letter counts, and where it starts.
- Above it: the last number.
- Next to it: what to work out each time.

> **Put in every whole number from the bottom one to the top one, and add.**

If you write programs, you know it as a loop with `total += k**2`.

The letter is only a counter. $`\sum_{k=1}^{5} k^2`$ and $`\sum_{j=1}^{5} j^2`$ are the same number, and there is no $`k`$ left in the result.

## More examples

```math
\sum_{k=1}^{4} (2k + 1) = 3 + 5 + 7 + 9 = 24
```

```math
\sum_{k=0}^{3} 2^k = 1 + 2 + 4 + 8 = 15
```

```math
\sum_{k=3}^{5} \frac{60}{k} = 20 + 15 + 12 = 47
```

The start needn't be 1. From $`a`$ to $`b`$, both included, there are $`b - a + 1`$ terms: from 3 to 5 that's 3.

And if there's no $`k`$ in it, you add the same number again and again:

```math
\sum_{k=1}^{6} 5 = 6 \cdot 5 = 30
```

## Write a sum with it

*Write 5 + 8 + 11 + 14 + 17 with a sigma.* You need the rule of the terms and the number of terms. The rule is $`3k + 2`$ ([AT51](/tracks/algebra-2/at51-the-same-step)), and there are 5:

```math
5 + 8 + 11 + 14 + 17 = \sum_{k=1}^{5} (3k + 2)
```

## Three rules

You may add in any order, and take a common factor out. So:

| Rule | In words |
|---|---|
| $`\sum (a_k + b_k) = \sum a_k + \sum b_k`$ | a sum in two parts |
| $`\sum c \cdot a_k = c \cdot \sum a_k`$ | a factor without $`k`$ goes in front |
| $`\sum_{k=1}^{n} c = n \cdot c`$ | the same number $`n`$ times |

With them, one long sum becomes simple ones:

```math
\sum_{k=1}^{4} (3k^2 + 2) = 3 \cdot 30 + 4 \cdot 2 = 98
```

because $`1 + 4 + 9 + 16 = 30`$.

> [!PITFALL]
> Products and squares don't come apart. $`\sum_{k=1}^{3} k^2`$ is $`1 + 4 + 9 = 14`$, but the square of $`1 + 2 + 3`$ is 36.

> [!PITFALL]
> $`\sum_{k=1}^{4} 2k + 1`$ without brackets is only the sum of the $`2k`$, and then plus 1. Write $`\sum_{k=1}^{4} (2k + 1)`$ if you mean both.

> [!TIP]
> In the [math tools](/math) it's `sum(k^2, k, 1, 5)`: what, which letter, from, to.

## Practice

1. Work out $`\sum_{k=1}^{5} k`$.
2. Work out $`\sum_{k=1}^{4} k^3`$.
3. Work out $`\sum_{k=2}^{5} (3k - 1)`$.
4. Work out $`\sum_{k=0}^{4} 3^k`$.
5. Work out $`\sum_{k=1}^{10} 7`$.
6. Work out $`\sum_{k=1}^{4} (-1)^k \cdot k`$.
7. Work out $`\sum_{k=1}^{3} \frac{1}{k}`$.
8. How many terms does $`\sum_{k=5}^{20} k^2`$ have?
9. Write $`4 + 8 + 12 + 16 + 20 + 24`$ with a sigma that starts at $`k = 1`$.
10. $`\sum_{k=1}^{20} a_k = 50`$. What is $`\sum_{k=1}^{20} (2a_k + 3)`$?

:::solution Answers
1. $`15`$
2. $`100`$
3. $`38`$, because $`5 + 8 + 11 + 14 = 38`$.
4. $`121`$
5. $`70`$
6. $`2`$, because $`-1 + 2 - 3 + 4 = 2`$.
7. $`\frac{11}{6}`$
8. $`16`$
9. $`\sum_{k=1}^{6} 4k`$
10. $`160`$, because $`2 \cdot 50 + 20 \cdot 3 = 160`$.
:::

## Self-check

> [!CHECK]
> - What do the numbers below and above the sigma mean?
> - Why is there no $`k`$ in the result?
> - Which factor may go in front of the sigma?
