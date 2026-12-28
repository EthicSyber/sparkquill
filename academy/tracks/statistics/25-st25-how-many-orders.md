---
title: "ST25: How many orders?"
group: "Unit 2: Chance"
summary: Count without listing: multiply the choices, one place after the other.
---
## What you'll learn

- how to count by multiplying
- what $`n!`$ counts
- how to count orders in which some things look the same

## Multiply the choices

A restaurant has 4 starters, 6 main dishes and 3 desserts. How many different meals are there? For each starter there are 6 main dishes, and for each of these pairs there are 3 desserts:

```math
4 \cdot 6 \cdot 3 = 72
```

That's the rule from [ST18](/tracks/statistics/st18-every-possible-result), and nearly all of counting comes from it.

*How many codes with 4 digits are there?* Each place has 10 choices, so $`10^4 = 10000`$, from 0000 to 9999. *And if no digit may come twice?* The first place has 10 choices, the second only 9, then 8, then 7: $`10 \cdot 9 \cdot 8 \cdot 7 = 5040`$.

> **If you may choose the same thing again, the number of choices stays. If not, it goes down by one each time.**

## In a row

Five people stand in line. In how many orders? The first place has 5 choices, the next one 4, and so on:

```math
5 \cdot 4 \cdot 3 \cdot 2 \cdot 1 = 120
```

This product comes up so often that it has a name and a sign: **5 factorial**, written $`5!`$. It grows at a frightening speed:

| n | Orders of n things |
|---|---|
| 3 | 6 |
| 5 | 120 |
| 8 | 40320 |
| 10 | 3628800 |
| 13 | 6227020800 |

For a deck of 52 cards, it's a number with 68 digits. If you shuffle well, your deck is in an order that no deck has ever been in before.

And $`0! = 1`$. There's exactly one way to put nothing in order.

## Only some places

*8 runners. In how many ways can gold, silver and bronze go?* $`8 \cdot 7 \cdot 6 = 336`$. You start like $`8!`$ and stop after three places. You can write that as a fraction, because the rest cancels:

```math
\frac{8!}{5!} = 8 \cdot 7 \cdot 6 = 336
```

> **$`k`$ of $`n`$ things in order: $`\frac{n!}{(n - k)!}`$ ways**

Such an order is called a **permutation**.

## Twins

How many different words, with or without a meaning, can you make from the letters of LEVEL? If all five letters were different, there would be $`5! = 120`$. But the two L look the same, and so do the two E. Swap the two L, and nobody sees a difference. So each word was counted $`2! \cdot 2! = 4`$ times:

```math
\frac{5!}{2! \cdot 2!} = \frac{120}{4} = 30
```

> **Divide by the orders you can't tell apart.** This idea is the key to the next lesson.

> [!PITFALL]
> "And" multiplies, "or" adds. A code with 4 digits **or** 5 digits: $`10^4 + 10^5 = 110000`$. A digit **and** then a letter: $`10 \cdot 26 = 260`$.

> [!TIP]
> [`perm(8, 3)`](/math#perm%288%2C%203%29) counts places on a podium. [`rearrange(4, 4, 2, 1)`](/math#rearrange%284%2C%204%2C%202%2C%201%29) counts the words from MISSISSIPPI: four i, four s, two p and one m.

## Practice

1. You have 5 shirts, 3 pairs of pants and 2 pairs of shoes. How many outfits are that?
2. A lock has 3 wheels with the digits 1 to 5. How many codes are there?
3. The same lock, but no digit may come twice. How many codes are there now?
4. In how many orders can you read 6 books?
5. 10 teams play. In how many ways can the first and the second place go?
6. In how many ways can 7 people sit on a bench?
7. How many different words can you make from the letters of EVE?
8. How many different rows can you make from 2 red and 3 blue marbles?
9. You shuffle 5 cards with the numbers 1 to 5. How likely do they lie in the right order?

:::solution Answers
1. 30
2. 125
3. 60
4. 720
5. 90
6. 5040
7. 3
8. 10
9. $`\frac{1}{120}`$
:::

## Self-check

> [!CHECK]
> - When does the number of choices go down from place to place?
> - What does $`n!`$ count?
> - Why do you divide when some things look the same?

## Checkpoint

On a podium, the order matters. On a team, it doesn't: [ST26](/tracks/statistics/st26-when-order-doesnt-matter).
