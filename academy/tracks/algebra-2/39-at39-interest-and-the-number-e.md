---
title: "AT39: Interest and the number e"
group: "Unit 4: Exponentials and logarithms"
summary: Pay the interest more and more often, and the result doesn't explode. It gets close to a number called e.
---
## What you'll learn

- how to calculate interest that's paid every month or every day
- where the number $`e \approx 2.718`$ comes from
- what $`e^x`$ is for

## Interest every month

A bank offers 6% a year, paid **monthly**. That means a twelfth of it, 0.5%, every month. In 2 years there are 24 months, so 1,000 grows to

```math
1000 \cdot 1.005^{24} \approx 1127.16
```

With one payment a year, it would be $`1000 \cdot 1.06^2 = 1123.60`$. The monthly interest earns interest earlier.

> **For the yearly rate $`r`$, paid $`n`$ times a year, a start of $`K`$ grows in $`t`$ years to $`K \cdot \left(1 + \dfrac{r}{n}\right)^{n t}`$.**

Write the rate as a decimal: 6% is 0.06.

## More often, and more often

What if they pay every day? Every second? Take the simplest case: 1 unit of money, 100% a year, for one year.

| Paid | $`n`$ | $`\left(1 + \frac{1}{n}\right)^n`$ |
|---|---|---|
| once | 1 | 2 |
| every quarter | 4 | 2.4414 |
| every month | 12 | 2.6130 |
| every day | 365 | 2.7146 |
| every hour | 8,760 | 2.7181 |
| every second | 31,536,000 | 2.7183 |

It keeps growing, but less and less. It gets close to a fixed number, and that number is called $`e`$:

```math
e = 2.718281828\dots
```

Like $`\pi`$, it's no fraction, and its decimals never repeat. The second 1828 in it is a coincidence, but it helps you remember.

## Growth at every moment

With the rate $`r`$ in place of 100%, the same thing gives $`e^r`$ after one year, and after $`t`$ years:

> **Growth at every moment, with the yearly rate $`r`$: $`K \cdot e^{r t}`$.**

For 6% and 2 years:

```math
1000 \cdot e^{0.12} \approx 1127.50
```

Only 34 cents more than with monthly interest. Banks don't pay every moment, but nature works like that: cells don't wait for the end of the month to divide. That's why you see $`e^{k t}`$ all over science. If $`k`$ is negative, it's decay.

```graph
alt: The curve y = e to the power of x between the curves of 2 to the power of x and 3 to the power of x. All three go through the point (0, 1). A dashed line touches e to the power of x there, and it rises by exactly 1 for each step.
x: -3..3
y: -1..8
xstep: 1
ystep: 1
y = e^x
y = 2^x
y = 3^x
dashed line (0, 1) (1, 2)
point (0, 1)
text (2.55, 4.4) "2^x"
text (2.25, 7.4) "e^x"
text (1.4, 7.4) "3^x"
```

Of all the bases, $`e`$ is the one whose curve has slope 1 where it crosses the y-axis. That makes it the natural base in calculus.

> [!NOTE]
> $`e^x`$ follows all the rules you know: $`e^a \cdot e^b = e^{a + b}`$, and $`e^0 = 1`$. It's a number to a power, nothing else.

## Practice

1. What does 1,000 become at 6% a year, paid once a year, after 3 years? Round to two decimals.
2. A bank pays 8% a year, every quarter. How many percent is each payment?
3. How many payments are there in 5 years, if one comes every month?
4. What does 1,000 become at 12% a year, paid monthly, after one year? Round to two decimals.
5. What does 1,000 become at 5% a year with growth at every moment, after 2 years? Round to two decimals.
6. A card takes 2% a month. By how many percent does a debt grow in a year? Round to one decimal.
7. What is $`(1 + 1/1000)^{1000}`$, with three decimals?
8. What is $`e^0`$?
9. Write $`e^x \cdot e^2`$ as one power.
10. Does $`y = 50 e^{-0.2x}`$ rise or fall?

:::solution Answers
1. 1191.02, because $`1000 \cdot 1.06^3 \approx 1191.02`$.
2. 2, because $`8 \div 4 = 2`$.
3. 60, because $`5 \cdot 12 = 60`$.
4. 1126.83, because $`1000 \cdot 1.01^{12} \approx 1126.83`$.
5. 1105.17, because $`1000 \cdot e^{0.1} \approx 1105.17`$.
6. 26.8, because $`1.02^{12} \approx 1.268`$.
7. 2.717, because $`1.001^{1000} \approx 2.717`$.
8. $`1`$
9. $`e^{x + 2}`$
10. It falls, because the number in the exponent is negative.
:::

## Self-check

> [!CHECK]
> - Why does monthly interest give more than yearly interest with the same rate?
> - What happens to $`\left(1 + \frac{1}{n}\right)^n`$ when $`n`$ gets larger and larger?
> - When do you use $`K \cdot e^{r t}`$?
