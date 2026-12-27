---
title: "AT38: Doubling and halving"
group: "Unit 4: Exponentials and logarithms"
summary: If something doubles every 3 hours, count in steps of 3 hours. The exponent is the number of steps.
---
## What you'll learn

- how to write "doubles every 3 hours" as a formula
- what a half-life is
- how to turn a factor per 10 years into a factor per year

## The exponent counts steps

100 bacteria double every 3 hours. How many are there after $`t`$ hours?

The factor is 2 for each **step**, and a step takes 3 hours. In $`t`$ hours there are $`\frac{t}{3}`$ steps:

```math
N = 100 \cdot 2^{t/3}
```

Test it: after 3 hours, the exponent is 1, and there are 200. After 12 hours it's 4, and there are 1,600. And after 1 hour it's $`\frac{1}{3}`$, so there are $`100 \cdot 2^{1/3} \approx 126`$.

> **If something changes by the factor $`b`$ in every time $`T`$, then after the time $`t`$ it's $`a \cdot b^{t/T}`$.**

## Half-life

Radioactive atoms, and many medicines in the body, vanish by the same share in the same time. The time after which half is left is the **half-life**. The step is the half-life, and the factor is $`\frac{1}{2}`$.

*Iodine-131 has a half-life of 8 days. How much of 200 mg is left after 20 days?* That's $`\frac{20}{8} = 2.5`$ half-lives:

```math
200 \cdot 0.5^{2.5} \approx 35.4
```

About 35 mg.

```graph
alt: A falling curve that starts at 200. A slider sets the half-life h, and dots mark the heights 100, 50 and 25 after one, two and three half-lives.
title: What's left of 200 mg
x: 0..40
y: 0..220
xstep: 5
ystep: 50
slider h = 8 (4..12 step 1)
y = 200*0.5^(x/h)
point (h, 100)
point (2h, 50)
point (3h, 25)
show "After 20 days" = 200*0.5^(20/h)
```

> [!PITFALL]
> After two half-lives, not everything is gone. A quarter is left. After ten, it's still about a thousandth.

## The factor for a shorter time

A forum has 3 times as many members every 5 years. What's the factor for **one** year?

One year is a fifth of a step, so it's $`3^{1/5}`$, the fifth root of 3:

```math
3^{1/5} \approx 1.246
```

That's 24.6% more every year. Dividing 200% by 5 gives 40%, and that's far too much, because growth is multiplied, not added. Check it the other way round: $`1.246^5 \approx 3.003`$.

> [!TIP]
> Longer time: raise the factor to a power. Shorter time: take a root of it. Both are the same rule, because a root is a power with a fraction on top.

## Practice

1. 100 bacteria double every 3 hours. How many are there after 15 hours?
2. A medicine has a half-life of 8 days. How many mg of 200 mg are left after 24 days?
3. 50 bacteria double every 20 minutes. Write their number after $`t`$ minutes as a formula.
4. How many are there after 2 hours?
5. A town has 3 times as many people every 10 years. What's the factor for one year, with three decimals?
6. A value falls to 81% in 2 years, by the same share each year. By how many percent does it fall in one year?
7. Coffee has 120 mg of caffeine, and half of it is gone after 5 hours. How many mg are left after 8 hours? Round to a whole number.
8. After how many whole half-lives is less than 1% left for the first time?
9. Something doubles every 4 years. What's the factor for 12 years?
10. A bill grows by 10% each month. By how many percent does it grow in 2 months?

:::solution Answers
1. 3200, because $`100 \cdot 2^5 = 3200`$.
2. 25, because $`200 \cdot 0.5^3 = 25`$.
3. $`50 \cdot 2^{t/20}`$
4. 3200. 2 hours are 120 minutes, and $`50 \cdot 2^{120/20} = 3200`$.
5. 1.116, because $`3^{1/10} \approx 1.116`$.
6. 10. The factor for a year is $`\sqrt{0.81} = 0.9`$, so 90% are left.
7. 40, because $`120 \cdot 0.5^{8/5} \approx 40`$.
8. 7, because $`0.5^7 \approx 0.0078`$, and $`0.5^6 \approx 0.0156`$ is still too much.
9. 8, because $`2^{12/4} = 8`$.
10. 21, because $`1.1^2 = 1.21`$.
:::

## Self-check

> [!CHECK]
> - What does the exponent $`\frac{t}{T}`$ count?
> - How much is left after three half-lives?
> - Why is 200% in 5 years not 40% a year?
