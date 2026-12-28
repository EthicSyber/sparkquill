---
title: "ST26: When order doesn't matter"
group: "Unit 2: Chance"
summary: Count the orders first, and then divide by the ones that are the same.
---
## What you'll learn

- how to count teams, hands and choices
- what $`\binom{n}{k}`$ means
- how to tell whether the order matters

## A team of three

5 friends, and 3 of them can come along. How many teams are there?

Put them in order first: $`5 \cdot 4 \cdot 3 = 60`$. But Ada, Ben and Chen are the same team as Chen, Ada and Ben. Each team was counted once for every order of its three members, so $`3! = 6`$ times:

```math
\frac{5 \cdot 4 \cdot 3}{3 \cdot 2 \cdot 1} = \frac{60}{6} = 10
```

The sign for this is $`\binom{5}{3}`$. You say "5 choose 3".

> **$`k`$ of $`n`$ things without an order: $`\binom{n}{k} = \frac{n!}{k! \cdot (n - k)!}`$ ways**

Such a choice is called a **combination**. For the calculation, you don't need the large factorials. Write $`k`$ factors on top, going down from $`n`$, and $`k`$ factors below, going down from $`k`$:

```math
\binom{10}{4} = \frac{10 \cdot 9 \cdot 8 \cdot 7}{4 \cdot 3 \cdot 2 \cdot 1} = \frac{5040}{24} = 210
```

## Who stays at home

If you choose 3 of 5 to come along, you also choose 2 of 5 to stay at home. So there are just as many ways:

> **$`\binom{n}{k} = \binom{n}{n - k}`$**

That saves work. $`\binom{20}{18}`$ is $`\binom{20}{2} = \frac{20 \cdot 19}{2} = 190`$.

## Old friends

You've seen these numbers before. They're the ones in Pascal's triangle, [AT60](/tracks/algebra-2/at60-pascals-triangle). Now you know why each is the sum of the two above it. Look at one of the people, say Ada. The teams with her need $`k - 1`$ of the others, and the teams without her need $`k`$ of the others:

```math
\binom{5}{3} = \binom{4}{2} + \binom{4}{3} = 6 + 4 = 10
```

And each row adds up to a power of 2. If you may choose any number of the 5 friends, each of them comes or doesn't, and that's $`2^5 = 32`$ ways.

## Does the order matter?

Swap two of the things you chose. Is it still the same result?

| | Order | Count |
|---|---|---|
| gold, silver, bronze | matters | $`\frac{n!}{(n - k)!}`$ |
| a team, a hand of cards, pizza toppings | doesn't | $`\binom{n}{k}`$ |
| a code, a password | matters, and things can repeat | $`n^k`$ |

*20 people shake hands, each with everyone. How many handshakes?* A handshake is a choice of 2 people without an order: $`\binom{20}{2} = 190`$.

## Several choices

*6 women and 4 men apply. You need 2 women and 2 men.* Choose the women **and** choose the men, so multiply:

```math
\binom{6}{2} \cdot \binom{4}{2} = 15 \cdot 6 = 90
```

> [!PITFALL]
> A "combination lock" has the wrong name. There, the order matters very much.

> [!TIP]
> [`comb(10, 4)`](/math#comb%2810%2C%204%29) shows both steps: put them in order, and divide by the orders that are the same.

## Practice

1. How many ways are there to choose 2 of 6 books?
2. What's $`\binom{8}{3}`$?
3. What's $`\binom{9}{9}`$?
4. What's $`\binom{100}{98}`$?
5. 8 teams play, each against every other one once. How many games are that?
6. How many hands of 5 cards are there in a deck of 52?
7. 5 women and 4 men apply. You choose 2 women and 2 men. In how many ways?
8. You choose 2 of 5 friends, all pairs equally likely. How likely is it one of the 2 pairs that Ada would like?
9. You can put any of 6 toppings on a pizza, from none to all. How many pizzas are possible?

:::solution Answers
1. 15
2. 56
3. 1
4. 4950
5. 28
6. 2598960
7. 60
8. $`\frac{1}{5}`$
9. 64
:::

## Self-check

> [!CHECK]
> - Why do you divide by $`k!`$?
> - Why is $`\binom{20}{18}`$ the same as $`\binom{20}{2}`$?
> - How do you find out whether the order matters?

## Checkpoint

Now you can count millions of results in one line. That's all you need for cards and lotteries: [ST27](/tracks/statistics/st27-counting-for-chance).
