---
title: "ST43: Adding bells"
group: "Unit 3: Distributions"
summary: Add two bell curves, and you get a bell curve again.
---
## What you'll learn

- what the sum of two normal values looks like
- how to work with the difference of two values
- how to find the chance that a load is too heavy

## The sum stays normal

You know from [ST30](/tracks/statistics/st30-adding-up-luck) how the mean and the spread of a sum work: means add, and variances add, if the values are independent. For most distributions, the **shape** changes when you add. Two dice look different from one. But the bell curve is special:

> **If $`X`$ and $`Y`$ are independent and normal, then $`X + Y`$ is normal, too.**

So you know everything about the sum, because a bell curve needs just two numbers.

## An elevator

An elevator can carry 1000 kg. The people who use it weigh 75 kg on average, with a standard deviation of 14 kg. Twelve of them get in. How likely are they too heavy?

The mean of the sum is $`12 \cdot 75 = 900`$ kg. The variance of the sum is $`12 \cdot 14^2 = 2352`$, so the standard deviation is $`\sqrt{2352} \approx 48.5`$ kg. Now it's an ordinary question:

```math
z = \frac{1000 - 900}{48.5} \approx 2.06
```

To the right of that is about 0.02. So it's too heavy about once in 50 full rides. For an elevator, that's far too often. With 10 people, it practically never happens, so the sign should say 10.

> [!PITFALL]
> Twelve **different** people aren't the same as 12 times **one** person. The sum of 12 people has the standard deviation $`\sqrt{12} \cdot 14 \approx 48.5`$. One person multiplied by 12 would have $`12 \cdot 14 = 168`$. In a group, heavy and light people partly cancel.

## The difference

*A bolt has the diameter 9.9 mm on average, and a hole 10 mm. Both have the standard deviation 0.03 mm. How often doesn't the bolt fit?*

Look at the gap: hole minus bolt. Its mean is 0.1 mm. The variances **add**, although you subtract the values:

```math
\sqrt{0.03^2 + 0.03^2} \approx 0.0424
```

The bolt doesn't fit if the gap is below 0. That's $`\frac{0 - 0.1}{0.0424} \approx -2.36`$, and the area to the left of it is about 0.009. So about 9 of 1000 pairs don't fit.

```graph
alt: A bell curve for the gap between hole and bolt, with the mean 0.1. A slider changes the standard deviation of the parts. The area below 0, where the bolt doesn't fit, is filled.
title: The gap between hole and bolt
x: -0.1..0.3
y: -1..14
xstep: 0.1
slider s = 0.03 (0.02..0.06 step 0.005)
bell 0.1, s*sqrt(2) from -1 to 0 "share that doesn't fit"
```

## Who is faster?

Differences also answer "who wins?". Anna runs 100 meters in 13 seconds on average, and Bea in 13.4. Both have the standard deviation 0.3. The difference, Bea minus Anna, has the mean 0.4 and the standard deviation $`\sqrt{0.3^2 + 0.3^2} \approx 0.424`$. Anna wins if it's above 0. That's $`z \approx -0.94`$, with the area 0.83 to its right. So Bea still wins about one race in six.

> [!TIP]
> [`normcdf(0, 0.1, 0.0424)`](/math#normcdf%280%2C%200.1%2C%200.0424%29) finds the pairs that don't fit. For the elevator, take 1 minus [`normcdf(1000, 900, 48.5)`](/math#normcdf%281000%2C%20900%2C%2048.5%29).

## Practice

$`X`$ has the mean 20 and the standard deviation 3. $`Y`$ has the mean 30 and the standard deviation 4. They're independent and normal.

1. What's the mean of $`X + Y`$?
2. What's the standard deviation of $`X + Y`$?
3. What's the mean of $`X - Y`$?
4. What's the standard deviation of $`X - Y`$?

An egg weighs 50 grams on average, with the standard deviation 6 grams. A small box holds 4 eggs.

5. What do the eggs in a box weigh on average?
6. What's the standard deviation of their weight?
7. A box weighs 224 grams without the packaging. What's its z-score?

Think it through.

8. Two players are equally strong, and their results are independent and normal. How likely does the first one beat the second?
9. The sum of 9 equal, independent parts has the standard deviation 12. What's the standard deviation of one part?

:::solution Answers
1. 50
2. 5
3. -10
4. 5
5. 200
6. 12
7. 2
8. 0.5
9. 4
:::

## Self-check

> [!CHECK]
> - What's special about adding bell curves?
> - Why isn't the sum of 12 people the same as 12 times one person?
> - What happens to the variances when you subtract?

## Checkpoint

Hits come in whole numbers, and a bell curve is smooth. Still, they're close relatives. [ST44](/tracks/statistics/st44-bells-from-coins).
