---
title: "DM43: Split a number"
group: "Unit 3: Counting"
summary: How many ways are there to write 5 as a sum? It depends on whether the order counts.
---
## What you'll learn

- how to count sums with and without an order
- how a picture with dots proves something
- which question belongs to which formula

## With an order

In how many ways can you write 4 as a sum of whole numbers from 1 up, if $`3 + 1`$ and $`1 + 3`$ are different? And 4 alone counts, too.

Write 4 as a row of ones: 1 1 1 1. There are 3 gaps. In each gap, you put a plus or you glue the ones together. So there are $`2^3 = 8`$ ways:

- 4
- 3 + 1, 1 + 3, 2 + 2
- 2 + 1 + 1, 1 + 2 + 1, 1 + 1 + 2
- 1 + 1 + 1 + 1

For $`n`$, it's $`2^{n-1}`$. With exactly $`k`$ parts, you choose $`k - 1`$ of the gaps for a plus, so it's $`\binom{n - 1}{k - 1}`$. That's stars and bars with at least 1 for each, from [DM39](/tracks/discrete-math/dm39-stars-and-bars).

## Without an order

Now $`3 + 1`$ and $`1 + 3`$ are the same. Always write the largest part first. For 5, there are 7 ways:

| Parts | Sums | How many |
|---|---|---|
| 1 | 5 | 1 |
| 2 | 4 + 1, 3 + 2 | 2 |
| 3 | 3 + 1 + 1, 2 + 2 + 1 | 2 |
| 4 | 2 + 1 + 1 + 1 | 1 |
| 5 | 1 + 1 + 1 + 1 + 1 | 1 |

Such a sum is called a **partition** of the number, and $`p(n)`$ is how many there are. So $`p(5) = 7`$. The first ones are:

| $`n`$ | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| $`p(n)`$ | 1 | 2 | 3 | 5 | 7 | 11 | 15 | 22 | 30 | 42 |

It looks harmless, but there's no short formula for it. The division rule doesn't help, because the sums weren't counted equally often: $`3 + 1`$ has 2 orders, and $`2 + 2`$ has only one.

But there's a rule that goes step by step. Let $`p(n, k)`$ be the number of partitions of $`n`$ with exactly $`k`$ parts. Look at the smallest part:

- **It's a 1.** Take it away. What's left is $`n - 1`$ with $`k - 1`$ parts.
- **All parts are at least 2.** Take 1 away from **each** part. What's left is $`n - k`$, still with $`k`$ parts.

> [!NOTE]
> ```math
> p(n, k) = p(n - 1, k - 1) + p(n - k, k)
> ```

For example, $`p(7, 3) = p(6, 2) + p(4, 3) = 3 + 1 = 4`$.

## Proof by turning

Draw each part as a row of dots. Here's 4 + 2 + 1:

```graph
alt: Three rows of dots, one below the other, that start at the same place on the left: 4 dots, 2 dots and 1 dot.
grid: none
x: -0.5..5.5
y: -0.7..2.7
point (1, 2) ""
point (2, 2) ""
point (3, 2) ""
point (4, 2) ""
point (1, 1) ""
point (2, 1) ""
point (1, 0) ""
```

Now read it by **columns**: 3 + 2 + 1 + 1. That's another partition of 7. What was the number of parts is now the largest part, and the other way round. If you turn it again, you're back.

So without calculating anything: there are as many partitions of $`n`$ with exactly $`k`$ parts as there are with the **largest** part $`k`$.

## The big table

You have $`n`$ things and $`k`$ boxes. Ask three questions: can you tell the things apart? Can you tell the boxes apart? May a box stay empty? For 5 things and 3 boxes:

| Things | Boxes | Any way | No box empty |
|---|---|---|---|
| different | different | $`3^5 = 243`$ | 150 |
| equal | different | $`\binom{7}{2} = 21`$ | $`\binom{4}{2} = 6`$ |
| different | equal | $`1 + 15 + 25 = 41`$ | $`S(5, 3) = 25`$ |
| equal | equal | $`1 + 2 + 2 = 5`$ | $`p(5, 3) = 2`$ |

That's this whole unit in one table. If a counting question is hard, find its row first.

> [!PITFALL]
> "Partition" has two meanings. A partition of a **set** splits different things into groups, and Stirling numbers count these. A partition of a **number** splits equal things.

> [!TIP]
> `partitions(5)` ([try it](/math#partitions%285%29)) writes down all the sums, and `partitions(7, 3)` ([try it](/math#partitions%287%2C%203%29)) only those with 3 parts.

## Practice

1. In how many ways can you write 6 as a sum if the order counts?
2. And with exactly 3 parts?
3. What's $`p(6)`$?
4. How many of the partitions of 6 have exactly 2 parts?
5. How many have 2 as their largest part?
6. Use the rule to work out $`p(8, 3)`$. You know $`p(7, 2) = 3`$ and $`p(5, 3) = 2`$.
7. Turn 5 + 3 + 3 + 1 around. Which partition do you get?

Which row of the big table is it? Then work it out:

8. 6 equal balls go into 3 equal bags, and no bag stays empty.
9. 6 equal balls go to 3 children, and nobody goes away with nothing.

:::solution Answers
1. $`32`$, because $`2^5 = 32`$.
2. $`10`$, because $`\binom{5}{2} = 10`$.
3. $`11`$
4. $`3`$: 5 + 1, 4 + 2 and 3 + 3.
5. $`3`$. Turn the ones with 2 parts around.
6. $`5`$, because $`3 + 2 = 5`$.
7. 4 + 3 + 3 + 1 + 1.
8. $`3`$. Both are equal: 4 + 1 + 1, 3 + 2 + 1 and 2 + 2 + 2.
9. $`10`$. The children are different, so it's $`\binom{5}{2}`$.
:::

## Self-check

> [!CHECK]
> - Why is it $`2^{n-1}`$ if the order counts?
> - What happens to the largest part if you turn the dots?
> - Which three questions lead you to the right row of the table?

## Checkpoint

$`p(n, k)`$ and $`S(n, k)`$ have something in common: you get each number from smaller ones. [DM44](/tracks/discrete-math/dm44-one-step-back) makes that a method.
