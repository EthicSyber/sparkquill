---
title: "ST5: Which middle?"
group: "Unit 1: Data"
summary: The shape of the data tells you whether the mean or the median is the better answer.
---
## What you'll learn

- how skew pulls the mean and the median apart
- which middle to choose for which question
- how to find both from a frequency table

## The tail pulls

In a symmetric list, the mean and the median are in the same place, or close to it. In a skewed list, the mean moves toward the tail.

```graph
alt: Seven dots with one that can be moved. When it's far out on the right, the mean is to the right of the median. When it's on the left, the mean is to the left.
title: Pull the tail to the other side
number line: 0..20
y: -0.8..1.9
drag A = (18, 0) step 1
dots 8, 9, 9, 10, 10, 11, A_x
dashed segment (mean(8, 9, 9, 10, 10, 11, A_x), 0) (mean(8, 9, 9, 10, 10, 11, A_x), 1.5) "mean"
show "mean" = mean(8, 9, 9, 10, 10, 11, A_x)
show "median" = median(8, 9, 9, 10, 10, 11, A_x)
```

| Shape | Usually |
|---|---|
| skewed to the right | the mean is larger than the median |
| symmetric | the mean and the median are about the same |
| skewed to the left | the mean is smaller than the median |

It works as a clue the other way, too. If you read that the mean income is much larger than the median income, you know the shape without seeing a picture: a few people earn very much.

## Which one is right?

Both are right. They answer different questions.

- **"How much is it for a typical person?"** Take the **median**. Incomes, prices of houses and waiting times are skewed, and the median isn't fooled.
- **"How much is it in total?"** Take the **mean**, because it knows the total. If 200 customers spend 12 dollars on average, they spend 2400 dollars. With the median, you can't say that.
- **Is it symmetric, without outliers?** Then take the mean. It uses every value, not only the order.

*A restaurant sells 80 meals a day, with a mean price of 15 dollars and a median of 11 dollars.* The owner plans with the mean: $`80 \cdot 15 = 1200`$ dollars a day. A guest who wants to know what a normal meal costs is better off with 11.

> [!PITFALL]
> "Most people earn less than the average" sounds like a scandal or a joke. In a skewed list, it's normal: with the seven people in [ST4](/tracks/statistics/st04-the-one-in-the-middle), six of them do.

## From a table

When values repeat, a table is shorter than a list. 20 families say how many children they have:

| Children | Families | Children in all |
|---|---|---|
| 0 | 4 | 0 |
| 1 | 6 | 6 |
| 2 | 7 | 14 |
| 3 | 2 | 6 |
| 5 | 1 | 5 |
| together | 20 | 31 |

For the **mean**, multiply first. Seven families with 2 children have 14 children. So the mean is $`\frac{31}{20} = 1.55`$. A common mistake is to add 0, 1, 2, 3 and 5 and divide by 5. That forgets the families.

For the **median**, count. With 20 values, it lies between the 10th and the 11th. The first 4 are 0, and with the next 6 you've reached the 10th value: that's a 1. The 11th is a 2. So the median is 1.5.

The **mode** is 2, not 7. It's the value that comes most often, not how often it comes.

> [!TIP]
> `wmean([0, 1, 2, 3, 5], [4, 6, 7, 2, 1])` ([try it](/math#wmean%28%5B0%2C%201%2C%202%2C%203%2C%205%5D%2C%20%5B4%2C%206%2C%207%2C%202%2C%201%5D%29)) finds the mean from a table.

## Practice

The mean or the median?

1. You want to know what a normal house in your town costs.
2. A bakery knows how many rolls a customer buys, and wants to know how many it needs for 300 customers.
3. The mean of a list is 40, and the median is 25. To which side is it skewed?

20 students counted their pets: 0 pets 8 times, 1 pet 6 times, 2 pets 4 times, 4 pets 2 times.

4. How many pets are there in all?
5. What's the mean?
6. What's the median?
7. What's the mode?

And two more.

8. 50 customers spend 18 dollars on average. How many dollars do they spend together?
9. In 1, 2, 3, 4 and $`x`$, the mean and the median are both 3. What's $`x`$?

:::solution Answers
1. The median
2. The mean
3. To the right
4. 22
5. 1.1
6. 1
7. 0
8. 900
9. 5
:::

## Self-check

> [!CHECK]
> - Where is the mean when there's a long tail on the left?
> - Which middle do you need to get back to a total?
> - How do you find the median in a frequency table?

## Checkpoint

In the table, a 2 counted seven times, and a 5 only once. The same idea works for grades, prices and whole classes: [ST6](/tracks/statistics/st06-some-count-more).
