---
title: "AR78: Interest on interest"
group: "Unit 5: Ratios and percentages"
summary: Money grows by 3% every year. After ten years, that isn't 30%.
---
## What you'll learn

- what interest is
- how money grows from year to year
- what that means for debts

## A price for money

If you leave money in a bank, the bank works with it, and pays you for that. If you borrow money, you pay. That price is called **interest**, and it's given in percent **per year**.

*You save 1000 euros at 3%.* After one year, there are 30 euros of interest: $`1000 \times 0.03 = 30`$. Now you have 1030 euros.

## The second year is better

You leave everything in the bank. In the second year, there's 3% of **1030** euros: $`1030 \times 0.03 = 30.90`$ euros. You get 90 cents more than in the first year, because the interest earns interest, too.

| Year | Money | Interest |
|---|---|---|
| 0 | 1000.00 | |
| 1 | 1030.00 | 30.00 |
| 2 | 1060.90 | 30.90 |
| 3 | 1092.73 | 31.83 |

Every year, you multiply by 1.03. For three years, that's a power:

```math
1000 \times 1.03^3 = 1092.727
```

> [!NOTE]
> **Money after some years = money at the start × factor to the power of the years.** For 3%, the factor is 1.03.

Round to cents only at the end.

## Small numbers, long times

At first, that's only a few cents. But give it time. With 5% a year, 1000 euros become:

```graph
alt: Two ways for 1000 euros to grow at 5 percent over 40 years. With interest on the interest, the curve bends up to about 7000 euros. Without it, a straight line goes to 3000 euros.
x: 0..42
y: 0..7.5
xstep: 10
ystep: 1
curve (t, 1.05^t) for t in 0..40
segment (0, 1) (40, 3)
point (40, 7.04) "with"
point (40, 3) "without"
```

To the right, you see the years, and upward thousands of euros. Without interest on the interest, there would be 50 euros every year, and 3000 euros after 40 years. With it, there are about 7040 euros.

Do you know when money doubles? Divide 72 by the percentage: at 3%, it takes about 24 years, at 6% about 12. It's only a rule of thumb, but a good one.

## It works against you, too

> [!PITFALL]
> Debts grow in the same way, and much faster, because borrowing costs more. *You owe 1000 euros at 20% and pay nothing back.* After 4 years, it's $`1000 \times 1.2^4 = 2073.60`$ euros. More than twice as much!

And prices? If everything gets 2% more expensive each year, your money loses a little of its power every year. So 1% of interest isn't really a gain then.

> [!TIP]
> `interest(1000, 3, 5)` ([try it](/math#interest%281000%2C%203%2C%205%29)) shows a table, year by year.

## Practice

How many euros of interest are there after one year?

1. 500 euros at 2%
2. 2400 euros at 5%
3. 800 euros at 1.5%

How many euros do you have, with interest on the interest?

4. 200 euros at 10%, after 2 years
5. 1000 euros at 4%, after 2 years
6. 100 euros at 100%, after 5 years

Find the number:

7. You get 36 euros of interest for 1200 euros after one year. How many percent is that?
8. You get 45 euros of interest after one year, at 3%. How many euros did you save?
9. You borrow 500 euros at 10% and pay nothing back. How many euros do you owe after 3 years?

:::solution Answers
1. $`10`$
2. $`120`$
3. $`12`$: 1% is 8.
4. $`242`$: 220, and then 22 more
5. $`1081.6`$: $`1000 \times 1.04^2`$, so 1081.60 euros
6. $`3200`$: it doubles five times.
7. $`3\%`$: $`36 \div 1200`$
8. $`1500`$: 1% is 15 euros.
9. $`665.5`$: $`500 \times 1.1^3`$, so 665.50 euros
:::

## Self-check

> [!CHECK]
> - Why is there more interest in the second year?
> - What do you multiply by each year at 7%?
> - About how long does it take for money to double at 6%?

## Checkpoint

You can calculate with any percentage now. In [AR79](/tracks/arithmetic/ar79-percentages-in-the-news), you learn to doubt them, and then you're ready for something new.
