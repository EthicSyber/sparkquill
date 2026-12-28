---
title: "DM67: Euclid's shortcut"
group: "Unit 5: Whole numbers and primes"
summary: The largest common divisor of two huge numbers, in a few lines and without a single prime.
---
## What you'll learn

- what the largest common divisor is
- Euclid's algorithm, and why it works
- how quick it is

## Tiles for a room

A room is 252 cm wide and 198 cm long. You want to cover the floor with square tiles, all of them whole, and as large as possible. The side of a tile has to divide both numbers.

> [!NOTE]
> The **largest common divisor** of $`a`$ and $`b`$ is written $`\gcd(a, b)`$, for "greatest common divisor". If it's 1, the two numbers are **coprime**: they share no factor except for 1.

You could list all the divisors of both. For small numbers, that's fine. For numbers with 100 digits, it's hopeless. But there's a trick, and it's one of the oldest algorithms in the world.

## Replace the larger one by the rest

A tile that fits 252 and 198 also fits the difference, 54. And a tile that fits 198 and 54 fits 252 as well. So both pairs have exactly the same common divisors!

```math
\gcd(252, 198) = \gcd(198, 54)
```

> [!NOTE]
> **Euclid's algorithm:** divide with a rest, and go on with the divisor and the rest. When the rest is 0, the last divisor is the answer.

| Divide | Rest |
|---|---|
| $`252 = 1 \cdot 198 + 54`$ | 54 |
| $`198 = 3 \cdot 54 + 36`$ | 36 |
| $`54 = 1 \cdot 36 + 18`$ | 18 |
| $`36 = 2 \cdot 18 + 0`$ | 0 |

So $`\gcd(252, 198) = 18`$. The tiles are 18 cm wide, and you need $`14 \cdot 11 = 154`$ of them.

> *Why?* Say $`a = qb + r`$. Whatever divides $`b`$ and $`r`$ divides $`a`$, by the rules from [DM64](/tracks/discrete-math/dm64-nothing-left-over). And whatever divides $`a`$ and $`b`$ divides $`r = a - qb`$. So nothing gets lost and nothing new comes in: it's an invariant, as in [DM15](/tracks/discrete-math/dm15-what-never-changes). The rests get smaller each time, so it has to end. And $`\gcd(d, 0) = d`$, because everything divides 0. ∎

## How long does it take?

After two steps, the number is less than half as large. So for a number with $`k`$ binary digits, it takes at most about $`2k`$ steps. With 100 decimal digits, that's a few hundred divisions. A computer needs less than a thousandth of a second.

The worst case is funny: two Fibonacci numbers in a row. Each quotient is 1, so the numbers shrink as slowly as possible:

```math
\gcd(21, 13) = \gcd(13, 8) = \gcd(8, 5) = \gcd(5, 3) = \gcd(3, 2) = \gcd(2, 1) = 1
```

In a program, it's three lines:

```python
def gcd(a, b):
    while b:
        a, b = b, a % b
    return a
```

## The smallest common multiple

Two buses leave together, one every 12 minutes, the other one every 18. When do they leave together again? You want the **smallest common multiple**, $`\text{lcm}(12, 18)`$. With the gcd, it's easy:

```math
\text{lcm}(a, b) = \frac{a \cdot b}{\gcd(a, b)}
```

So it's $`\frac{12 \cdot 18}{6} = 36`$ minutes. Why this formula works, you'll see with primes in [DM70](/tracks/discrete-math/dm70-one-way-only).

> [!PITFALL]
> $`\frac{a \cdot b}{\gcd}`$ is for **two** numbers. For three, do two of them first: $`\text{lcm}(4, 6, 10) = \text{lcm}(12, 10) = 60`$. The formula with all three would give $`\frac{240}{2} = 120`$.

> [!TIP]
> `gcd(252, 198)` ([try it](/math#gcd%28252%2C%20198%29)) shows every line, and `lcm(12, 18)` ([try it](/math#lcm%2812%2C%2018%29)) the other one.

## Practice

1. $`\gcd(84, 36)`$
2. $`\gcd(91, 65)`$
3. $`\gcd(100, 63)`$
4. $`\gcd(1001, 0)`$
5. $`\text{lcm}(15, 20)`$

Think:

6. Two wheels have 40 and 24 teeth. After how many turns of the **large** one are both back at the start?
7. $`\gcd(a, b) = 6`$ and $`a \cdot b = 540`$. What's $`\text{lcm}(a, b)`$?
8. What's $`\gcd(n, n + 1)`$?
9. How many divisions does Euclid's algorithm need for 34 and 21, until the rest is 0?

:::solution Answers
1. $`12`$, because $`84 = 2 \cdot 36 + 12`$ and $`36 = 3 \cdot 12`$.
2. $`13`$, over 26 and 13.
3. $`1`$, so they're coprime.
4. $`1001`$, because every number divides 0.
5. $`60`$, because $`\frac{15 \cdot 20}{5} = 60`$.
6. $`3`$. They need $`\text{lcm}(40, 24) = 120`$ teeth, and $`120 : 40 = 3`$.
7. $`90`$, because $`\frac{540}{6} = 90`$.
8. $`1`$, because it has to divide the difference, 1.
9. $`7`$. They're Fibonacci numbers, so it goes as slowly as possible.
:::

## Self-check

> [!CHECK]
> - Why do $`(a, b)`$ and $`(b, r)`$ have the same common divisors?
> - Why does the algorithm always end?
> - How do you get the lcm from the gcd?

## Checkpoint

Go through the table once more, from the bottom to the top. It tells you more than the gcd. In [DM68](/tracks/discrete-math/dm68-two-jugs-of-water), you use it to measure water.
