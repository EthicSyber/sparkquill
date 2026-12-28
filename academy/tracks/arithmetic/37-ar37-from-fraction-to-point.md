---
title: "AR37: From fraction to point"
group: "Unit 3: Decimals"
summary: Turn a fraction into a decimal with a bottom of 10, 100 or 1000, or simply divide.
---
## What you'll learn

- how to turn fractions into decimals
- how long division goes on after the point
- how to compare a fraction with a decimal

## Make the bottom 10 or 100

$`\frac{3}{10}`$ is 0.3. That's easy, because the bottom is a 10. So try to get such a bottom.

*$`\frac{3}{5}`$?* From 5 to 10, it's times 2: $`\frac{3}{5} = \frac{6}{10} = 0.6`$

*$`\frac{7}{25}`$?* From 25 to 100, it's times 4: $`\frac{7}{25} = \frac{28}{100} = 0.28`$

*$`\frac{7}{20}`$?* From 20 to 100, it's times 5: $`\frac{7}{20} = \frac{35}{100} = 0.35`$

> [!NOTE]
> If the bottom goes into 10, 100 or 1000, write the fraction with that bottom. Then the top tells you the digits.

Count the places: $`\frac{7}{100}`$ is 0.07 and not 0.7, because hundredths need two digits.

## Or divide

The bar means "divided by". So $`\frac{3}{8}`$ is $`3 \div 8`$. In [AR12](/tracks/arithmetic/ar12-digit-by-digit), you stopped when the digits ran out, and wrote down a rest. Now you can go on: 3 is 3.000, and there are as many zeros as you like.

- 8 doesn't fit into 3. Write 0, and then the point.
- 3 whole ones are 30 tenths. $`30 \div 8`$ is 3, rest 6.
- 6 tenths are 60 hundredths. $`60 \div 8`$ is 7, rest 4.
- 4 hundredths are 40 thousandths. $`40 \div 8`$ is 5, and nothing is left.

| You have | 8 goes in | Left |
|---|---|---|
| 3 | 0 | 3 |
| 30 | 3 | 6 |
| 60 | 7 | 4 |
| 40 | 5 | 0 |

So $`\frac{3}{8} = 0.375`$.

Every step does the same: what's left gets changed into the next smaller place, ten for one. It's the change from [AR6](/tracks/arithmetic/ar06-take-a-ten-apart) again.

> [!PITFALL]
> $`\frac{3}{8}`$ is $`3 \div 8`$, not $`8 \div 3`$. If the top is smaller than the bottom, the result has to start with "0 point". Check that first.

## Compare them

*Which is more, $`\frac{5}{8}`$ or 0.6?* Bring both to the same clothes. $`5 \div 8 = 0.625`$, so $`\frac{5}{8}`$ is more.

With decimals, you can put a whole list of fractions in order without a common bottom. $`\frac{3}{4}`$, $`\frac{7}{10}`$ and $`\frac{18}{25}`$ are 0.75, 0.70 and 0.72. So the order is $`\frac{7}{10} < \frac{18}{25} < \frac{3}{4}`$.

> [!TIP]
> `todecimal(7/25)` ([try it](/math#todecimal%287%2F25%29)) finds a good bottom, and `todecimal(5/16)` ([try it](/math#todecimal%285%2F16%29)) divides step by step.

## Practice

Write it as a decimal:

1. $`\frac{9}{10}`$
2. $`\frac{4}{5}`$
3. $`\frac{11}{20}`$
4. $`\frac{3}{100}`$
5. $`\frac{7}{8}`$
6. $`2\frac{1}{4}`$
7. $`\frac{9}{4}`$

Find the number:

8. Which one is the largest: $`\frac{2}{5}`$, 0.45 or $`\frac{3}{8}`$? Write it as a decimal.
9. A basketball player hits 13 of 20 shots. Write that part as a decimal.

:::solution Answers
1. $`0.9`$
2. $`0.8`$: $`\frac{8}{10}`$
3. $`0.55`$: $`\frac{55}{100}`$
4. $`0.03`$
5. $`0.875`$: 70, 60 and 40 divided by 8
6. $`2.25`$
7. $`2.25`$. It's the same number: $`9 \div 4`$
8. $`0.45`$. The others are 0.4 and 0.375.
9. $`0.65`$: $`\frac{65}{100}`$
:::

## Self-check

> [!CHECK]
> - Which bottoms are easy, and why?
> - What do you do with the rest when the digits run out?
> - How do you see at once that 5/6 can't be 1.2?

## Checkpoint

3 divided by 8 ended after three digits. Not every division is that kind. In [AR38](/tracks/arithmetic/ar38-digits-that-never-stop), you try 1 divided by 3.
