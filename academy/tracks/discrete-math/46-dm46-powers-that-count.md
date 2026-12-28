---
title: "DM46: Powers that count"
group: "Unit 3: Counting"
summary: Put the numbers in front of the powers of x, and multiplying brackets does the counting for you.
---
## What you'll learn

- how a product of brackets counts choices
- how to pay an amount with coins
- how to write an endless row of numbers in one short fraction

## Brackets that choose

A bowl has 2 equal apples and 3 equal pears. In how many ways can you take $`k`$ pieces?

Write a bracket for each kind. The **exponent** says how many you take:

- Apples: $`1 + x + x^2`$, for none, one or two.
- Pears: $`1 + x + x^2 + x^3`$.

Now multiply:

```math
(1 + x + x^2)(1 + x + x^2 + x^3) = 1 + 2x + 3x^2 + 3x^3 + 2x^4 + x^5
```

Look at $`3x^3`$. It comes from $`1 \cdot x^3`$, from $`x \cdot x^2`$ and from $`x^2 \cdot x`$: no apple and 3 pears, 1 and 2, or 2 and 1. So there are 3 ways to take 3 pieces. All the other answers stand there, too.

> [!NOTE]
> When you multiply powers, the exponents add up. So the number in front of $`x^k`$ counts the ways to reach the sum $`k`$ with one exponent from each bracket.

An expression like this is called a **generating function**. You never put in a number for $`x`$. It's only a hook that holds the numbers in order.

You know an example already. In $`(1 + x)^n`$, each of $`n`$ people is out ($`1`$) or in ($`x`$). So the number in front of $`x^k`$ is $`\binom{n}{k}`$.

## Two dice

For one die, it's $`x + x^2 + x^3 + x^4 + x^5 + x^6`$. Square it, and the number in front of $`x^7`$ is 6, because there are 6 ways to throw a sum of 7 with two dice.

## Without an end

What if there's no limit? Coins with a value of 1, as many as you like: $`1 + x + x^2 + x^3 + \dots`$ In [AT58](/tracks/algebra-2/at58-sums-without-end), you saw what that adds up to:

```math
1 + x + x^2 + x^3 + \dots = \frac{1}{1 - x}
```

Coins with a value of 2 give the exponents 0, 2, 4 and so on:

```math
1 + x^2 + x^4 + \dots = \frac{1}{1 - x^2}
```

And with both kinds of coins, you multiply:

```math
\frac{1}{(1 - x)(1 - x^2)} = 1 + x + 2x^2 + 2x^3 + 3x^4 + 3x^5 + 4x^6 + \dots
```

So there are 4 ways to pay 6 with coins of 1 and 2: with no 2, or one, two or three of them.

In a program, you don't multiply brackets. You go coin by coin, as in [DM44](/tracks/discrete-math/dm44-one-step-back). Each amount can be paid as before, or with one more of the new coin:

```python
def change(amount, coins):
    ways = [1] + [0] * amount
    for coin in coins:
        for total in range(coin, amount + 1):
            ways[total] += ways[total - coin]
    return ways[amount]
```

With the coins 1, 2, 3 and so on up to $`n`$, that's the number of partitions from [DM43](/tracks/discrete-math/dm43-split-a-number).

## Stars and bars again

4 kinds of donuts, as many of each as you like: that's $`\frac{1}{1 - x}`$ four times.

```math
\frac{1}{(1 - x)^4} = 1 + 4x + 10x^2 + 20x^3 + 35x^4 + 56x^5 + 84x^6 + \dots
```

And there's the 84 for a box of 6, from [DM39](/tracks/discrete-math/dm39-stars-and-bars). In general, the number in front of $`x^k`$ in $`\frac{1}{(1 - x)^n}`$ is $`\binom{n + k - 1}{k}`$.

The nice thing is that you can build in any wish. "At most 2 of the first kind, and an even number of the second one" is just other brackets: $`(1 + x + x^2)(1 + x^2 + x^4 + \dots)`$.

## All Fibonacci numbers in one fraction

Let $`F = 0 + x + x^2 + 2x^3 + 3x^4 + 5x^5 + \dots`$ Multiply by $`x`$ and by $`x^2`$, and everything moves one or two places to the right. Because each number is the sum of the two before, nearly everything cancels in $`F - xF - x^2 F`$. Only $`x`$ is left:

```math
F = \frac{x}{1 - x - x^2}
```

So an endless row of numbers fits into one short fraction. The rule $`a_n = a_{n-1} + a_{n-2}`$ is still there, at the bottom.

> [!PITFALL]
> The brackets belong to the **kinds**, and the exponents to **how much it's worth**. For three coins of 5, the bracket is $`1 + x^5 + x^{10} + x^{15}`$, and not $`1 + x + x^2 + x^3`$.

> [!TIP]
> `expand((1 + x + x^2)(1 + x + x^2 + x^3))` ([try it](/math#expand%28%281%20%2B%20x%20%2B%20x%5E2%29%281%20%2B%20x%20%2B%20x%5E2%20%2B%20x%5E3%29%29)) multiplies the brackets, `taylor(1/((1 - x)(1 - x^2)), 0, 6)` ([try it](/math#taylor%281%2F%28%281%20-%20x%29%281%20-%20x%5E2%29%29%2C%200%2C%206%29)) starts an endless one, and `change(10, {1, 2, 5})` ([try it](/math#change%2810%2C%20%7B1%2C%202%2C%205%7D%29)) counts the ways to pay.

## Practice

1. In $`(1 + x)(1 + x + x^2)`$, which number stands in front of $`x^2`$?
2. A bowl has 1 apple, 2 pears and 2 plums. In how many ways can you take 3 pieces?
3. How many ways are there to throw a sum of 5 with two dice?
4. Which number stands in front of $`x^{12}`$ in $`(1 + x)^{14}`$?
5. In how many ways can you pay 7 with coins of 1 and 2?
6. In how many ways can you pay 10 with coins of 1, 2 and 5?
7. Which number stands in front of $`x^4`$ in $`\frac{1}{(1 - x)^3}`$?
8. Which numbers stand in front of $`1, x, x^2, x^3`$ in $`\frac{1}{1 - 2x}`$?
9. Write the bracket for "at least one plum".

:::solution Answers
1. $`2`$: from $`1 \cdot x^2`$ and $`x \cdot x`$.
2. $`5`$. Without the apple, there are 2 ways: 1 + 2 or 2 + 1. With it, there are 3 for the other two pieces.
3. $`4`$
4. $`91`$, because $`\binom{14}{12} = \binom{14}{2} = 91`$.
5. $`4`$, with zero to three coins of 2.
6. $`10`$
7. $`15`$, because $`\binom{6}{4} = 15`$.
8. $`1, 2, 4, 8`$. Put $`2x`$ into $`1 + x + x^2 + \dots`$
9. $`x + x^2 + x^3 + \dots`$, without the 1.
:::

## Self-check

> [!CHECK]
> - What does the exponent stand for, and what the number in front?
> - Why do you multiply the brackets?
> - What stands at the bottom of the fraction for the Fibonacci numbers?

## Checkpoint

One famous row of numbers is still missing. It counts brackets, trees and mountains, and it closes this unit: [DM47](/tracks/discrete-math/dm47-brackets-that-match).
