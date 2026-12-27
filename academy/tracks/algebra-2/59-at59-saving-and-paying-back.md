---
title: "AT59: Saving and paying back"
group: "Unit 5: Sequences and series"
summary: When you pay in or pay back the same amount again and again, a geometric sum tells you how it ends.
---
## What you'll learn

- what regular saving comes to
- how a loan is paid back, and what the payment has to be
- how to handle "times a number, plus a number"

## The same amount every year

You pay in 100 at the **end** of each year, and the account pays 5%. How much is there after 4 years? Look at each payment alone:

| Paid at the end of year | Years with interest | Worth after 4 years |
|---|---|---|
| 1 | 3 | $`100 \cdot 1.05^3`$ |
| 2 | 2 | $`100 \cdot 1.05^2`$ |
| 3 | 1 | $`100 \cdot 1.05`$ |
| 4 | 0 | 100 |

From the bottom up it's a geometric sum with the factor $`q = 1.05`$ ([AT56](/tracks/algebra-2/at56-add-up-the-factors)):

```math
100 \cdot \frac{1.05^4 - 1}{1.05 - 1} \approx 431.01
```

For a payment $`R`$ and $`n`$ payments:

```math
S = R \cdot \frac{q^n - 1}{q - 1}
```

Here $`q`$ is 1 plus the interest rate for **one** period. For monthly payments and 0.3% a month it's $`q = 1.003`$, and $`n`$ counts months.

*How much are 200 a month after 10 years, at 0.3% a month?*

```math
200 \cdot \frac{1.003^{120} - 1}{0.003} \approx 28837
```

You paid in $`120 \cdot 200 = 24000`$. The rest is interest.

## Paying back a loan

You borrow $`K`$ and pay back $`R`$ at the end of each month. Two things happen at the same time:

- The debt grows to $`K \cdot q^n`$, as if you never paid.
- Your payments grow, too, as if they lay in an account.

When the two are equal, you're free:

```math
K \cdot q^n = R \cdot \frac{q^n - 1}{q - 1}
```

Solve it for the payment:

```math
R = K \cdot \frac{q^n (q - 1)}{q^n - 1}
```

*A loan of 10,000 at 0.5% a month is to be paid back in 48 months.*

```math
R = 10000 \cdot \frac{1.005^{48} \cdot 0.005}{1.005^{48} - 1} \approx 234.85
```

All in all that's $`48 \cdot 234.85 = 11272.80`$, so the loan costs about 1,273.

## How long does it take?

*You pay 300 a month on the same loan. When is it paid back?* Now $`n`$ is unknown. After the first month, the interest is $`10000 \cdot 0.005 = 50`$, so only 250 of the 300 make the debt smaller. Solve for the power:

```math
\begin{aligned}
10000 \cdot 1.005^n &= 300 \cdot \frac{1.005^n - 1}{0.005} && \text{multiply by 0.005} \\
50 \cdot 1.005^n &= 300 \cdot 1.005^n - 300 && \text{subtract } 300 \cdot 1.005^n \\
-250 \cdot 1.005^n &= -300 && \text{divide by } -250 \\
1.005^n &= 1.2 && \text{take the logarithm} \\
n &= \frac{\ln 1.2}{\ln 1.005} \approx 36.6
\end{aligned}
```

So it takes 37 months, and the last payment is smaller.

> [!PITFALL]
> If you pay only the interest, 50 a month, the debt stays the same forever. If you pay less, it **grows**. That's how a credit card with a small minimum payment works.

## Times a number, plus a number

From month to month, the debt follows a recursive rule ([AT50](/tracks/algebra-2/at50-from-one-to-the-next)):

```math
a_n = 1.005 \cdot a_{n-1} - 300
```

It's neither arithmetic nor geometric: first times, then plus. Such a rule has one number that stays the same. Put $`x`$ in and get $`x`$ out:

```math
\begin{aligned}
x &= 1.005x - 300 \\
0.005x &= 300 \\
x &= 60000
\end{aligned}
```

That's the debt for which 300 pay just the interest. And the **distance** to this number is geometric: it's multiplied by 1.005 each month. You've seen the same thing with coffee, where the distance to the room temperature shrinks ([AT48](/tracks/algebra-2/at48-how-long-does-it-take)).

> [!TIP]
> The [math tools](/math) follow a loan month by month: `iterate(1.005a - 300, a, 10000, 5)`.

## Practice

Round to two decimals, unless the question says something else.

1. You pay in 500 at the end of each year, at 4%. How much is there after 3 years?
2. You pay in 1,000 at the end of each year, at 2%. How much is there after 10 years?
3. You pay in 50 a month for 24 months, at 0.4% a month. How much is there at the end?
4. A loan of 5,000 at 1% a month is to be paid back in 12 months. What's the monthly payment?
5. A loan of 200,000 at 0.3% a month is to be paid back in 240 months. What's the monthly payment?
6. A card has a debt of 2,000 and takes 1.5% interest a month. Which monthly payment keeps the debt the same?
7. You need 10,000 in 5 years, and the account pays 3% a year. How much do you have to pay in at the end of each year?
8. $`a_n = 0.5 \cdot a_{n-1} + 10`$. Which number stays the same?
9. A loan of 6,000 at 1% a month is paid back with 200 a month. How many payments does it take, the last smaller one included?
10. $`a_1 = 100`$, $`a_n = 0.8 \cdot a_{n-1} + 10`$. Which number do the terms get close to?

:::solution Answers
1. $`1560.8`$, because $`500 \cdot \frac{1.04^3 - 1}{0.04} = 1560.8`$.
2. $`10949.72`$
3. $`1256.85`$
4. $`444.24`$
5. $`1170.22`$
6. $`30`$, because $`2000 \cdot 0.015 = 30`$.
7. $`1883.55`$
8. $`20`$, because $`0.5 \cdot 20 + 10 = 20`$.
9. $`36`$, because $`\frac{\ln \frac{10}{7}}{\ln 1.01} \approx 35.8`$.
10. $`50`$. It stays the same under the rule, and the distance to it shrinks to 80% at each step.
:::

## Self-check

> [!CHECK]
> - Why does the last payment get no interest?
> - What has to be equal when a loan is paid back?
> - What happens if you pay less than the interest?
