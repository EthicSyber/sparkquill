---
title: "ST28: What to expect"
group: "Unit 2: Chance"
summary: The average of something that hasn't happened yet.
---
## What you'll learn

- what a random variable is
- how to find an expected value
- when a game is fair

## The average roll

You roll a die 6000 times. Each face comes about 1000 times. The mean of all rolls is then about

```math
\frac{1000 \cdot (1 + 2 + 3 + 4 + 5 + 6)}{6000} = \frac{21}{6} = 3.5
```

You can find it without rolling once: take each value times its chance, and add. It's the weighted mean from [ST6](/tracks/statistics/st06-some-count-more), and the weights are the chances.

A number that depends on luck is called a **random variable**. It's usually written as a large letter such as $`X`$. Its **expected value** $`E(X)`$ is

> **$`E(X) = \sum x \cdot P(x)`$: each value times its chance, all added up**

By the law of large numbers, that's what the mean gets close to if you try often.

> [!PITFALL]
> You should never "expect" the expected value in a single try. No die shows 3.5. It's an average over many tries.

## A raffle

A raffle sells 500 tickets for 2 dollars each. One ticket wins 300 dollars, and ten win 20. What's a ticket worth?

| Prize | Chance | Prize · chance |
|---|---|---|
| 300 | $`\frac{1}{500}`$ | 0.6 |
| 20 | $`\frac{10}{500}`$ | 0.4 |
| 0 | $`\frac{489}{500}`$ | 0 |
| together | 1 | 1 |

On average, a ticket brings back 1 dollar. It costs 2, so you lose 1 dollar per ticket. If the money helps a school, that's fine. As an investment, it's terrible.

> **A game is fair if the expected gain is 0.**

## The house wins

A roulette wheel has 37 fields: 18 red, 18 black, and one green zero. You put 1 dollar on red. If it's red, you win 1. If not, you lose 1:

```math
1 \cdot \frac{18}{37} + (-1) \cdot \frac{19}{37} = -\frac{1}{37} \approx -0.027
```

You lose 2.7 cents per dollar on average. That sounds like nothing. But the casino has thousands of players every night, and thanks to the law of large numbers, for the casino this isn't a game of chance at all.

There's no system against that. However you spread your bets, the expected value of all of them together stays below 0.

## Insurance

A phone costs 600 dollars. It breaks within a year with the chance 5%. The expected damage is $`600 \cdot 0.05 = 30`$ dollars. An insurance for it costs 60 dollars. So on average, you lose 30 dollars with the insurance, and that's what the company lives on.

Does that mean nobody should have insurance? No. For a phone, you can pay the damage yourself. For a house that burns down, you can't. Then it's wise to pay a bit more than the expected value to avoid a disaster. **The expected value is important, but it isn't everything.** The next lesson is about the rest.

> [!TIP]
> `expected([300, 20, 0], [1/500, 10/500, 489/500])` ([try it](/math#expected%28%5B300%2C%2020%2C%200%5D%2C%20%5B1%2F500%2C%2010%2F500%2C%20489%2F500%5D%29)) does the raffle. The chances must add up to 1.

## Practice

1. A die has the 8 faces 1 to 8. What's the expected value?
2. A shop sells 0, 1 or 2 pianos a day with the chances 0.4, 0.4 and 0.2. How many on average?

Games with money, in dollars.

3. A wheel shows 0 with the chance $`\frac{1}{2}`$ and 10 with the chance $`\frac{1}{2}`$. What's the expected value?
4. You win 5 dollars with the chance $`\frac{1}{4}`$, and you lose $`\frac{7}{3}`$ dollars with the chance $`\frac{3}{4}`$. What's your expected gain?
5. You roll a die and get 12 dollars for a six, and nothing for the rest. Which price makes this fair?

Think it through.

6. 4% of the packages of a shop get lost, and each lost one costs 50 dollars. How much does the shop lose with 100 packages on average?
7. Can a player beat roulette in the long run by doubling the bet after each loss?
8. You toss 3 coins. How many heads do you expect?
9. $`X`$ is 1 with the chance 0.5, and 21 with the chance 0.5. What's $`E(X)`$?

:::solution Answers
1. 4.5
2. 0.8
3. 5
4. $`-\frac{1}{2}`$
5. 2
6. 200
7. No
8. 1.5
9. 11
:::

## Self-check

> [!CHECK]
> - How do you find an expected value?
> - Why is 3.5 a sensible answer for a die, although it has no 3.5?
> - Why can insurance be wise although you lose on average?

## Checkpoint

Two games can have the same expected value and feel completely different: [ST29](/tracks/statistics/st29-how-far-off).
