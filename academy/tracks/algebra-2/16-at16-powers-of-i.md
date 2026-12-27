---
title: "AT16: Powers of i"
group: "Unit 2: Complex numbers"
summary: The powers of i go around in a circle of four. So even i to the 100 takes one short division.
---
## What you'll learn

- the four powers of $`i`$
- how to find any power of $`i`$
- what a negative exponent does

## Four steps, and you're back

Multiply by $`i`$ again and again:

```math
\begin{aligned}
i^1 &= i \\
i^2 &= -1 \\
i^3 &= i^2 \cdot i = -i \\
i^4 &= i^2 \cdot i^2 = 1
\end{aligned}
```

$`i^4`$ is 1, and multiplying by 1 changes nothing. So $`i^5`$ is $`i`$ again, $`i^6`$ is -1, and everything repeats.

> **The powers of $`i`$ repeat every four steps: $`i`$, -1, $`-i`$, 1.**

## Large exponents

*What is $`i^{23}`$?* Take out as many fours as you can. $`23 = 4 \cdot 5 + 3`$, so:

```math
i^{23} = (i^4)^5 \cdot i^3 = 1^5 \cdot i^3 = -i
```

Only the **remainder** of dividing by 4 counts:

| Remainder | Power |
|---|---|
| 0 | 1 |
| 1 | $`i`$ |
| 2 | -1 |
| 3 | $`-i`$ |

*And $`i^{100}`$?* 100 divided by 4 leaves the remainder 0, so it's 1.

> [!TIP]
> For the remainder, the last two digits are enough, because 100 can be divided by 4. For $`i^{2026}`$, look at 26. It leaves the remainder 2, so the power is -1.

## Backward

*What is $`\frac{1}{i}`$?* Which number times $`i`$ gives 1? Look at the list: $`i^3 \cdot i = i^4 = 1`$. So it's $`i^3`$:

```math
\frac{1}{i} = i^{-1} = -i
```

Check it: $`-i \cdot i = -i^2 = 1`$. The circle works backward, too. One step back from 1 is $`-i`$.

> [!PITFALL]
> $`\frac{1}{i}`$ isn't $`i`$, although $`\frac{1}{1}`$ is 1 and $`\frac{1}{-1}`$ is -1. For $`i`$, dividing changes the sign.

## Powers of other numbers

You know that $`(1 + i)^2 = 2i`$. With that, large powers of $`1 + i`$ are easy as well:

```math
(1 + i)^8 = \left((1 + i)^2\right)^4 = (2i)^4 = 16i^4 = 16
```

## Practice

1. Calculate $`i^7`$.
2. Calculate $`i^{12}`$.
3. Calculate $`i^{41}`$.
4. Calculate $`i^{50}`$.
5. Calculate $`(-i)^3`$.
6. Calculate $`(2i)^5`$.
7. Calculate $`i^5 + i^6`$.
8. Calculate $`i + i^2 + i^3 + i^4`$.
9. Calculate $`\frac{6}{i}`$.
10. Calculate $`(1 + i)^4`$.

:::solution Answers
1. $`-i`$, because 7 leaves the remainder 3.
2. $`1`$
3. $`i`$, because 41 leaves the remainder 1.
4. $`-1`$, because 50 leaves the remainder 2.
5. $`i`$, from $`-i^3`$.
6. $`32i`$, from $`2^5 \cdot i^5`$.
7. $`-1 + i`$
8. $`0`$. The four powers cancel out.
9. $`-6i`$, from $`6 \cdot (-i)`$.
10. $`-4`$, from $`(2i)^2`$.
:::

## Self-check

> [!CHECK]
> - What are the four powers of $`i`$, in order?
> - Why does only the remainder count?
> - What is $`\frac{1}{i}`$?

## Checkpoint

Dividing by $`i`$ works. How do you divide by $`3 + 4i`$? [AT17](/tracks/algebra-2/at17-divide-with-the-conjugate).
