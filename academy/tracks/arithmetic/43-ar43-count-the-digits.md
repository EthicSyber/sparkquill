---
title: "AR43: Count the digits"
group: "Unit 3: Decimals"
summary: Multiply decimals like whole numbers, and find out where the point goes.
---
## What you'll learn

- how to multiply decimals
- why the digits after the point add up
- how to find the place of the point by guessing

## Tenths of tenths

*What's $`0.3 \times 0.2`$?* As fractions, it's $`\frac{3}{10} \times \frac{2}{10} = \frac{6}{100}`$. That's 0.06.

Tenths times tenths are **hundredths**. The top is just $`3 \times 2`$. The bottom has one zero from each number, so there are two.

```graph
alt: A square of 10 by 10 small boxes. A rectangle of 3 by 2 boxes in the corner is filled. That's 6 of 100.
x: 0..1
y: 0..1
xstep: 0.1
ystep: 0.1
size: equal
polygon (0, 0) (0.3, 0) (0.3, 0.2) (0, 0.2)
text (0.45, 0.1) "6 of 100"
```

> [!NOTE]
> 1. Forget the points and multiply the **whole numbers**.
> 2. **Count the digits after the points** in both numbers together.
> 3. The answer has just as many digits after its point.

*$`1.2 \times 0.34`$:* $`12 \times 34 = 408`$. There's 1 digit after the first point, and there are 2 after the second. Together 3, so it's 0.408.

*$`0.05 \times 0.7`$:* $`5 \times 7 = 35`$, with 3 digits after the point. There are only two digits, so put a zero in front: 0.035.

> [!PITFALL]
> Count **before** you drop zeros. $`2.5 \times 0.4`$: $`25 \times 4 = 100`$, with 2 digits after the point. That's 1.00, so it's 1. If you make a 1 of the 100 first, you end up at 0.01.

And the points don't have to stand below each other. That's only for plus and minus.

## Guess where the point goes

You don't even have to count, if you guess first. *$`4.8 \times 2.1`$:* that's around $`5 \times 2 = 10`$. The digits are $`48 \times 21 = 1008`$. So is it 1.008, or 10.08, or 100.8? Of course 10.08.

Do both: count, and compare with a guess. They hardly ever go wrong together.

## Larger or smaller?

- $`40 \times 1.2 = 48`$. Times a bit more than 1 gives a bit more.
- $`40 \times 0.9 = 36`$. Times a bit less than 1 gives a bit less.

You'll meet this again soon, because a price that goes down by 10% is multiplied by 0.9.

> [!TIP]
> `column(1.2*0.34)` ([try it](/math#column%281.2%2A0.34%29)) multiplies on paper and counts the digits at the end.

## Practice

1. $`0.4 \times 0.6`$
2. $`7 \times 0.8`$
3. $`0.03 \times 0.2`$
4. $`1.5 \times 1.5`$
5. $`2.5 \times 0.8`$
6. $`3.14 \times 20`$
7. $`0.1^3`$
8. $`36 \times 24 = 864`$. What's $`3.6 \times 0.24`$?

Find the number:

9. A kilo of cherries costs 7.80 euros. You take 0.35 kg. How many euros do you pay?

:::solution Answers
1. $`0.24`$
2. $`5.6`$
3. $`0.006`$: 6, with 3 digits after the point
4. $`2.25`$: $`15 \times 15 = 225`$
5. $`2`$: $`25 \times 8 = 200`$, so 2.00
6. $`62.8`$
7. $`0.001`$: a tenth of a tenth of a tenth
8. $`0.864`$: 3 digits after the points
9. $`2.73`$: $`78 \times 35 = 2730`$, with 3 digits: $`7.8 \times 0.35 = 2.730`$
:::

## Self-check

> [!CHECK]
> - Why is 0.3 × 0.2 not 0.6?
> - How many digits after the point does 1.25 × 0.4 have before you drop zeros?
> - Which guess tells you that 9.7 × 3.2 can't be 3.104?

## Checkpoint

Multiplying is done. In [AR44](/tracks/arithmetic/ar44-share-the-cents), you share a decimal among several people.
