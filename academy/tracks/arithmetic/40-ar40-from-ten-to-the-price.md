---
title: "AR40: From ten to the price"
group: "Unit 3: Decimals"
summary: Subtract decimals, on paper and by counting up like the person at the till.
---
## What you'll learn

- how to subtract decimals
- what to do if a digit is missing
- how to get the change without subtracting at all

## Fill up first

*You have 10 meters of cable and use 2.35 meters. How much is left?*

There's nothing above the 3 and the 5. But 10 is the same as 10.00:

| | 10 | 1 | 0.1 | 0.01 |
|---|---|---|---|---|
| | 1 | 0 | 0 | 0 |
| changed | 0 | 9 | 9 | 10 |
| - | | 2 | 3 | 5 |
| = | | 7 | 6 | 5 |

One ten becomes 10 ones, one of them becomes 10 tenths, and one of those 10 hundredths. That's the chain of zeros from [AR6](/tracks/arithmetic/ar06-take-a-ten-apart). So $`10 - 2.35 = 7.65`$.

> [!NOTE]
> **Points below each other, and fill up with zeros.** When you subtract, the zeros aren't just nice to have: you need something to take away from.

> [!PITFALL]
> $`5 - 0.3`$ isn't 5.3 and it isn't 4.3. It's 4.7. Think of 5 as 5.0, or of 50 tenths, less 3.
>
> And in $`8.4 - 2.75`$, the 5 doesn't simply "come down". You have to take it away from 0, so a tenth must be changed.

## Count up

A person at the till doesn't subtract. They count from the price to the bill. *The price is 13.65 euros, and you pay with 20:*

```graph
alt: A number line from 13 to 20. Two jumps lead from 13.65 to 14, and from there to 20.
number line: 13..20
y: -0.9..1.6
xstep: 1
curve (13.825 + 0.175cos(t), 0.9sin(t)) for t in 0..pi
text (13.825, 1.2) "0.35"
curve (17 + 3cos(t), 0.9sin(t)) for t in 0..pi
text (17, 1.2) "6"
point (13.65, 0)
point (14, 0)
point (20, 0)
```

- 35 cents to 14 euros
- 6 euros to 20 euros

That's 6.35 euros. It's fast if you know the partner of the cents to 100: 65 and 35, 49 and 51, 80 and 20.

Watch out: the cents make 100, but then the euros go to **one less**. $`13 + 6`$ is only 19, and the cents fill the last one.

## Close together

*$`7.02 - 6.98`$?* Don't write columns. It's 2 hundredths to 7, and 2 more: 0.04.

You may also move both numbers: $`10 - 2.35`$ is as far apart as $`9.99 - 2.34`$, and there, you don't have to change anything. $`9.99 - 2.34 = 7.65`$

> [!TIP]
> `column(8.4 - 2.75)` ([try it](/math#column%288.4%20-%202.75%29)) shows what's changed into smaller places. Check it with a plus: $`5.65 + 2.75 = 8.4`$.

## Practice

1. $`0.9 - 0.4`$
2. $`6 - 0.2`$
3. $`3.5 - 1.8`$
4. $`8.4 - 2.75`$
5. $`1 - 0.01`$
6. $`15.03 - 14.97`$
7. $`0.5 - 0.125`$
8. Which number is missing? $`\square + 2.6 = 5.1`$

Find the number:

9. You buy something for 27.85 euros and pay with 50 euros. How many euros do you get back?

:::solution Answers
1. $`0.5`$
2. $`5.8`$: 60 tenths, less 2
3. $`1.7`$: 0.2 to 2, and 1.5 more
4. $`5.65`$: $`8.40 - 2.75`$
5. $`0.99`$
6. $`0.06`$: 3 hundredths to 15, and 3 more
7. $`0.375`$: $`0.500 - 0.125`$
8. $`2.5`$: $`5.1 - 2.6`$
9. $`22.15`$: 15 cents to 28, and 22 to 50
:::

## Self-check

> [!CHECK]
> - What do you write above the 5 in 10 - 2.35?
> - How do you count up from 4.65 to 10?
> - How do you check a subtraction?

## Checkpoint

Adding and subtracting work as always, as long as the points stand below each other. In [AR41](/tracks/arithmetic/ar41-move-by-a-place), the point starts to move.
