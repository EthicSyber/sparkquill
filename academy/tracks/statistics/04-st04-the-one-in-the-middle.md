---
title: "ST4: The one in the middle"
group: "Unit 1: Data"
summary: Line them up, and ask the one in the middle.
---
## What you'll learn

- how to find the median of a list
- what the mode is
- why one wild value moves the mean, but not the median

## Line them up

A small company has seven people. Their pay in thousands of dollars a year is

> 24, 26, 27, 30, 31, 33, 200

The mean is 53, because $`\frac{371}{7} = 53`$. But six of the seven people earn far less than that. The mean is right, and it still gives a wrong idea of what people there earn.

So line everybody up from the lowest pay to the highest, and ask the one in the middle. That's the fourth person, and the answer is 30. This is the **median**.

> **The median is the middle value of a list in order.** Half of the others are below it, and half are above it.

## Odd and even

With an odd number of values, there is one in the middle. With an even number, there are two. Then the median lies halfway between them:

*3, 5, 8, 12, 13, 20* has 8 and 12 in the middle, so the median is $`\frac{8 + 12}{2} = 10`$.

For the place of the median, take half of $`n + 1`$. With 7 values it's the 4th, because $`\frac{7 + 1}{2} = 4`$. With 6 values it's 3.5, so it's between the 3rd and the 4th.

> [!PITFALL]
> Put the list in order first. In 9, 2, 7 the value in the middle of the row is 2, but the median is 7.

## What a wild value does

Take the pay of the boss, and make it larger and larger.

```graph
alt: Seven values on a number line. The largest one can be moved. The mean follows it, and the median stays at 30.
title: Raise the pay of the boss
number line: 0..220
y: -0.8..1.5
drag A = (200, 0) step 5
dots 24, 26, 27, 30, 31, 33, A_x
show "mean" = mean(24, 26, 27, 30, 31, 33, A_x)
show "median" = median(24, 26, 27, 30, 31, 33, A_x)
```

The mean follows. The median doesn't care how far away the largest value is, only that it's larger. People say the median is **resistant**.

A value that stands far from all the others is called an **outlier**. It can be a mistake, such as 1750 centimeters for 175. It can also be true and important, like the boss here. The median lets you describe the others without deciding which of the two it is.

## The most common value

The **mode** is the value that comes most often. In 2, 3, 3, 5, 7 it's 3. A list can have several modes, and if every value comes once, it has none.

For categories, the mode is the only kind of middle there is. You can't add buses and bicycles, and you can't put them in order, but you can say that most students take the bus.

> [!TIP]
> [`median(3, 5, 8, 12, 13, 20)`](/math#median%283%2C%205%2C%208%2C%2012%2C%2013%2C%2020%29) puts the list in order and finds the middle, and [`mode(2, 3, 3, 5, 7)`](/math#mode%282%2C%203%2C%203%2C%205%2C%207%29) finds the most common value.

## Practice

Find the median.

1. 7, 1, 5
2. 4, 9, 2, 8
3. 6, 6, 1, 9, 3
4. 0.5, 0.1, 0.9, 0.4

Find the mode.

5. 4, 7, 7, 8, 9, 7, 4
6. 1, 2, 3, 4

Think it through.

7. A list in order has 25 values. The median is at which place?
8. The median of 3, 8 and $`x`$ is 8. Can $`x`$ be 100?
9. The largest of 11 different values gets 50 larger. By how much does the median change?
10. The largest of 10 values gets 50 larger. By how much does the mean change?

:::solution Answers
1. 5
2. 6
3. 6
4. 0.45
5. 7
6. None. Every value comes once.
7. 13
8. Yes. It can be any number from 8 up.
9. 0
10. 5
:::

## Self-check

> [!CHECK]
> - What do you have to do before you look for the median?
> - Why doesn't an outlier move the median?
> - Which kind of middle works for categories?

## Checkpoint

Two honest answers to one question, 53 and 30. Which one should you give? [ST5](/tracks/statistics/st05-which-middle).
