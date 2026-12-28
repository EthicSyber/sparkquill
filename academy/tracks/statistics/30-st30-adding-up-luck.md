---
title: "ST30: Adding up luck"
group: "Unit 2: Chance"
summary: Expected values always add. Variances add if nothing influences anything else.
---
## What you'll learn

- how to find the expected value of a sum
- what happens to the spread when you add
- why averages are more reliable than single values

## Expected values add

What's the expected sum of two dice? You could take all 36 results. Or you say: one die gives 3.5 on average, so two give 7. That's right, and it's always that simple:

> **$`E(X + Y) = E(X) + E(Y)`$**

It's true even if $`X`$ and $`Y`$ influence each other. This makes hard questions easy.

*Ten people throw their hats on a pile, and everybody takes one without looking. How many get their own hat on average?* The number of hats that fit depends on so many things that a tree is hopeless. But look at one person: the chance for the own hat is $`\frac{1}{10}`$. So this person adds $`\frac{1}{10}`$ on average. Ten people add up to $`10 \cdot \frac{1}{10} = 1`$. With 1000 people, it's still 1.

> **Count with zeros and ones.** For each person, write 1 if it happens and 0 if not. The expected value of that is just the chance. Then add.

## Variances add, if...

For the spread, you need one more condition:

> **If $`X`$ and $`Y`$ are independent: $`\text{Var}(X + Y) = \text{Var}(X) + \text{Var}(Y)`$**

One die has the variance $`\frac{35}{12}`$. Two dice have $`\frac{35}{12} + \frac{35}{12} = \frac{35}{6}`$, so their standard deviation is $`\sqrt{\frac{35}{6}} \approx 2.42`$.

> [!PITFALL]
> Standard deviations **don't** add: $`1.71 + 1.71 = 3.42`$ is too much. Luck and bad luck partly cancel. Add the variances, and take the root at the end. It's like the sides of a right triangle: with 3 and 4, you get $`\sqrt{3^2 + 4^2} = 5`$, and not 7.

The same holds for a difference. Two machines fill bottles, and you want to know how much two bottles differ. The variances still **add**, because two sources of luck make more spread, never less.

## Many tries

Toss a coin 100 times. One toss counts 1 for heads and 0 for tails. Its expected value is $`\frac{1}{2}`$, and its variance is $`\frac{1}{4}`$. So for all 100 together:

| | One toss | 100 tosses |
|---|---|---|
| expected value | $`\frac{1}{2}`$ | 50 |
| variance | $`\frac{1}{4}`$ | 25 |
| standard deviation | $`\frac{1}{2}`$ | 5 |

You get 100 times as many heads, but the spread is only 10 times as large, because of the root. So expect 50 heads, give or take 5.

## The square root of n

What about the **mean** of $`n`$ tries? The sum has a standard deviation of $`\sqrt{n} \cdot \sigma`$. Divide it by $`n`$:

> **The mean of $`n`$ independent tries has the standard deviation $`\frac{\sigma}{\sqrt{n}}`$**

```graph
alt: The standard deviation of the mean of n rolls of a die, for n from 1 to 100. It starts at 1.71 and falls quickly at first and then slowly.
title: How far the mean of your rolls is usually off
x: 0..105
y: 0..2
xstep: 20
ystep: 0.5
y = sqrt(35/12)/sqrt(x) for 1..105
point (1, sqrt(35/12)) "1 roll"
point (25, sqrt(35/12)/5) "25 rolls"
point (100, sqrt(35/12)/10) "100 rolls"
```

This is the reason behind the law of large numbers. It's also why measuring four times makes a result twice as exact, and why it takes 100 times as many people to make a survey 10 times as exact. The whole second half of this track stands on this one root.

## Practice

You roll three dice.

1. What sum do you expect?
2. What's the variance of the sum?

You have 20 questions with 4 answers each, and you guess every one.

3. How many do you get right on average?

You toss a coin 400 times.

4. How many heads do you expect?
5. What's the standard deviation of the number of heads?

$`X`$ and $`Y`$ are independent. $`X`$ has the standard deviation 5, and $`Y`$ has 12.

6. What's the standard deviation of $`X + Y`$?

A single measurement has a standard deviation of 6 millimeters.

7. What's the standard deviation of the mean of 9 measurements?
8. How often do you have to measure for a standard deviation of 1 millimeter?

One more hat.

9. 9 people throw their names into a hat, and everybody draws one. How many draw their own name on average?

:::solution Answers
1. 10.5
2. $`\frac{35}{4}`$
3. 5
4. 200
5. 10
6. 13
7. 2
8. 36
9. 1
:::

## Self-check

> [!CHECK]
> - When do expected values add, and when do variances?
> - Why don't standard deviations add?
> - What happens to the spread of a mean if you try four times as often?

## Checkpoint

You have all the tools now. Time for some questions on which nearly everybody is wrong: [ST31](/tracks/statistics/st31-surprises).
