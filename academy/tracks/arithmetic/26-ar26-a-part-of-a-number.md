---
title: "AR26: A part of a number"
group: "Unit 2: Fractions"
summary: Find three quarters of 60, and find the whole number if you only know a part of it.
---
## What you'll learn

- how to take a part of a number
- why "of" means times
- how to get from the part back to the whole

## Three quarters of 60

*A class trip costs 60 euros. The school pays three quarters of it. How much is that?*

The bottom says: cut it into 4 equal parts. The top says: take 3 of them.

- One quarter: $`60 \div 4 = 15`$
- Three quarters: $`3 \times 15 = 45`$

```graph
alt: A bar that stands for 60, cut into 4 equal parts of 15. 3 of them are filled, and that makes 45.
grid: none
x: -0.5..15.5
y: -0.4..1.4
polygon (0, 0) (9, 0) (9, 1) (0, 1)
segment (9, 0) (12, 0)
segment (9, 1) (12, 1)
segment (12, 0) (12, 1)
segment (3, 0) (3, 1)
segment (6, 0) (6, 1)
text (13.8, 0.5) "45 of 60"
```

> [!NOTE]
> **A part of a number: divide by the bottom, and multiply by the top.**

The order doesn't matter. $`3 \times 60 = 180`$, and $`180 \div 4 = 45`$. But if you divide first, the numbers stay small.

## "Of" means times

2 packs of 6 eggs are $`2 \times 6`$ eggs. Half a pack of 6 eggs is $`\frac{1}{2} \times 6`$ eggs, which makes 3. So the word "of" is a times:

```math
\frac{3}{4} \times 60 = 45
```

That's new: you multiplied, and the result is **smaller** than 60. With whole numbers, multiplying always made things larger. But "three quarters of it" has to be less than all of it.

> [!NOTE]
> Times a number **above 1** makes it larger. Times a number **below 1** makes it smaller. Times 1 changes nothing.

## A fraction times a whole number

What if it doesn't work out? $`\frac{2}{3}`$ of 10: one third of 10 is $`\frac{10}{3}`$, and two of them are $`\frac{20}{3}`$.

Or think of it as 10 times 2 thirds: that's 20 thirds. So only the top gets multiplied:

```math
10 \times \frac{2}{3} = \frac{10 \times 2}{3} = \frac{20}{3} = 6\frac{2}{3}
```

> [!PITFALL]
> $`5 \times \frac{2}{7}`$ is $`\frac{10}{7}`$, not $`\frac{10}{35}`$. If you multiply the top **and** the bottom, you change nothing at all, as you know from [AR19](/tracks/arithmetic/ar19-same-amount-other-pieces).

## Back to the whole

*You've saved 45 euros, and that's $`\frac{3}{4}`$ of what the bike costs. What does it cost?*

This time, 45 is the part, not the whole. 45 euros are 3 of the parts.

- One part: $`45 \div 3 = 15`$
- All 4 parts: $`4 \times 15 = 60`$

Take care which of the two you have. Ask: *is the number that I know the whole thing, or only a part of it?*

> [!TIP]
> `partof(3/4, 60)` ([try it](/math#partof%283%2F4%2C%2060%29)) takes a part of a number, and `wholefrom(3/4, 45)` ([try it](/math#wholefrom%283%2F4%2C%2045%29)) finds the whole.

## Practice

1. $`\frac{1}{5}`$ of 35
2. $`\frac{2}{3}`$ of 24
3. $`\frac{5}{8}`$ of 72
4. $`\frac{7}{10}`$ of 200
5. $`4 \times \frac{3}{5}`$
6. $`\frac{3}{4}`$ of 10
7. $`\frac{2}{5}`$ of a number is 18. What's the number?

Find the number:

8. $`\frac{4}{9}`$ of the 27 children in a class have a pet. How many have none?
9. A tank is $`\frac{3}{8}`$ full, with 21 liters in it. How many liters fit in?

:::solution Answers
1. $`7`$: $`35 \div 5`$
2. $`16`$: $`24 \div 3 = 8`$ and $`2 \times 8 = 16`$
3. $`45`$: $`72 \div 8 = 9`$ and $`5 \times 9 = 45`$
4. $`140`$: $`200 \div 10 = 20`$ and $`7 \times 20 = 140`$
5. $`2\frac{2}{5}`$: $`\frac{12}{5}`$ as a mixed number
6. $`7\frac{1}{2}`$: $`\frac{30}{4} = \frac{15}{2}`$
7. $`45`$. One fifth is 9, so five of them are 45.
8. $`15`$. $`27 \div 9 = 3`$, and $`\frac{5}{9}`$ of the class have none: $`5 \times 3`$.
9. $`56`$. $`21 \div 3 = 7`$ liters are one eighth.
:::

## Self-check

> [!CHECK]
> - What do you do with the bottom, and what with the top, to take a part of a number?
> - When does multiplying make a number smaller?
> - "12 is two thirds of the whole." Do you multiply 12 by 2 first, or divide it by 2?

## Checkpoint

You can take a part of any number. In [AR27](/tracks/arithmetic/ar27-a-part-of-a-part), the number is a fraction itself, and you take a part of a part.
