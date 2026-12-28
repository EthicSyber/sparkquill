---
title: "ST29: How far off?"
group: "Unit 2: Chance"
summary: The expected value says where the middle is. The standard deviation says how wild the ride will be.
---
## What you'll learn

- how to find the variance of a random variable
- how to compare games with the same expected value
- how risk and average are different things

## Two games

Both games cost nothing.

- **Game A:** a coin toss. Heads gives you 6 dollars, tails 4.
- **Game B:** a coin toss. Heads gives you 1000 dollars, and with tails you **pay** 990.

The expected values are

```math
\begin{aligned}
6 \cdot \frac{1}{2} + 4 \cdot \frac{1}{2} &= 5 \\
1000 \cdot \frac{1}{2} - 990 \cdot \frac{1}{2} &= 5
\end{aligned}
```

They're the same. Yet hardly anybody would treat them the same. What's different is the spread.

## The recipe again

You know the recipe from [ST10](/tracks/statistics/st10-the-usual-distance): distance, square, mean, root. Now the mean is an expected value, so each square gets multiplied by its chance:

> **$`\text{Var}(X) = \sum (x - \mu)^2 \cdot P(x)`$, and the standard deviation is its square root**

Here $`\mu`$ is short for $`E(X)`$. For game A, both results are 1 away from 5, so the standard deviation is 1. For game B, they're 995 away, so it's 995.

A longer one: a shop sells 0, 1, 2 or 3 bikes a day.

| Bikes | Chance | Away from 1.5 | Squared | Squared · chance |
|---|---|---|---|---|
| 0 | 0.2 | $`-1.5`$ | 2.25 | 0.45 |
| 1 | 0.3 | $`-0.5`$ | 0.25 | 0.075 |
| 2 | 0.3 | 0.5 | 0.25 | 0.075 |
| 3 | 0.2 | 1.5 | 2.25 | 0.45 |
| together | 1 | | | 1.05 |

The expected value is $`0 \cdot 0.2 + 1 \cdot 0.3 + 2 \cdot 0.3 + 3 \cdot 0.2 = 1.5`$, the variance is 1.05, and the standard deviation is $`\sqrt{1.05} \approx 1.02`$. So on a usual day, it's 1.5 bikes, give or take 1.

## A shorter way

There's a formula that saves you the distances:

> **$`\text{Var}(X) = E(X^2) - \mu^2`$: the mean of the squares minus the square of the mean**

Take a die. The mean of the squares is $`\frac{1 + 4 + 9 + 16 + 25 + 36}{6} = \frac{91}{6}`$, and the mean is $`\frac{7}{2}`$:

```math
\frac{91}{6} - \left(\frac{7}{2}\right)^2 = \frac{91}{6} - \frac{49}{4} = \frac{35}{12} \approx 2.92
```

So the standard deviation of a die is $`\sqrt{\frac{35}{12}} \approx 1.71`$.

Why does it work? Multiply out $`(x - \mu)^2 = x^2 - 2 \mu x + \mu^2`$, and take the mean of each part. The mean of $`x`$ is $`\mu`$, so the middle part becomes $`-2\mu^2`$, and $`-2\mu^2 + \mu^2`$ leaves $`-\mu^2`$.

## Risk

In the world of money, the standard deviation is a common measure of risk. An account with 2% interest and shares with 7% on average aren't "2 against 7". The shares go up and down by 15% or more from year to year. If you need the money next month, that matters. If you need it in 30 years, it matters much less, and the next lesson says why.

```graph
alt: Two results on a number line, 5 minus d and 5 plus d, each with the chance one half. A slider changes d. The mean stays at 5, and the standard deviation is d.
title: The same middle, and more and more risk
number line: -6..16
y: -0.8..1.4
slider d = 1 (0..10 step 0.5)
point (5 - d, 0) "tails"
point (5 + d, 0) "heads"
dashed segment (5, 0) (5, 0.9) "expected value"
show "expected value" = (5 - d)/2 + (5 + d)/2
show "standard deviation" = d
```

> [!PITFALL]
> $`E(X^2)`$ and $`E(X)^2`$ aren't the same. First square and then average, or first average and then square. The difference between them **is** the variance.

> [!TIP]
> `expsd([0, 1, 2, 3], [0.2, 0.3, 0.3, 0.2])` ([try it](/math#expsd%28%5B0%2C%201%2C%202%2C%203%5D%2C%20%5B0.2%2C%200.3%2C%200.3%2C%200.2%5D%29)) makes the whole table for the bikes.

## Practice

$`X`$ is 0 or 10, each with the chance $`\frac{1}{2}`$.

1. What's the variance?
2. What's the standard deviation?

$`X`$ is 0 with the chance 0.8, and 5 with the chance 0.2.

3. What's the variance?
4. What's the standard deviation?

You toss a coin once and count the heads, so $`X`$ is 0 or 1.

5. What's the variance?
6. The coin isn't fair and shows heads with the chance 0.8. What's the variance now?

Think it through.

7. $`X`$ is always 7. What's the variance?
8. $`E(X^2) = 31`$ and $`E(X) = 5`$. What's the variance?
9. The standard deviation of $`X`$ is 4. Every value gets multiplied by 3. What's the new standard deviation?

:::solution Answers
1. 25
2. 5
3. 4
4. 2
5. $`\frac{1}{4}`$
6. 0.16
7. 0
8. 6
9. 12
:::

## Self-check

> [!CHECK]
> - What's new in the recipe, compared with the variance of a list?
> - What is the short way to a variance?
> - Why isn't the expected value enough to choose between two games?

## Checkpoint

One roll is wild. A hundred rolls together are surprisingly tame: [ST30](/tracks/statistics/st30-adding-up-luck).
