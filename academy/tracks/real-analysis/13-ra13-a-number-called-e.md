---
title: "RA13: A number called e"
group: "Unit 1: Numbers and limits"
summary: Interest on interest, paid more and more often, doesn't grow without end. The ceiling is the number e.
---
## What you'll learn

- why $`(1 + \frac{1}{n})^n`$ has a limit
- how to trap $`e`$ between two sequences
- how to use it for $`(1 - \frac{1}{n})^n`$

## Interest

You put 1 dollar into a very generous bank with 100% interest per year. After a year, you have 2 dollars. If they pay half of it twice a year, you have $`1.5^2 = 2.25`$. Every month: $`(1 + \frac{1}{12})^{12} \approx 2.613`$. Every second: about 2.718.

In [AT39](/tracks/algebra-2/at39-interest-and-the-number-e), that was the way to the number $`e`$. But why does it stop growing? Now you can prove it.

> [!NOTE]
> $`e_n = \left(1 + \frac{1}{n}\right)^n`$ rises, and it's bounded above. Its limit is called $`e`$.

> **Why does it rise?** Compare a term with the one before. For $`n \ge 2`$, divide:
>
> ```math
> \frac{e_n}{e_{n - 1}} = \left(1 + \frac{1}{n}\right)^n \cdot \left(\frac{n - 1}{n}\right)^{n - 1} = \left(1 - \frac{1}{n^2}\right)^n \cdot \frac{n}{n - 1}
> ```
>
> Here, $`(1 + \frac{1}{n})(1 - \frac{1}{n}) = 1 - \frac{1}{n^2}`$. By Bernoulli's inequality from [RA3](/tracks/real-analysis/ra03-no-number-is-too-large), the power is at least $`1 - n \cdot \frac{1}{n^2} = \frac{n - 1}{n}`$. So the quotient is at least 1. ∎

> **Why is it bounded?** Look at $`f_n = (1 + \frac{1}{n})^{n + 1}`$. That's $`e_n`$ times a bit more than 1, so $`e_n < f_n`$. With the same trick, you can show that $`f_n`$ **falls**. So $`e_n < f_n \le f_1 = 4`$. ∎

## In a trap

So the two sequences come from both sides:

```math
\left(1 + \frac{1}{n}\right)^n < e < \left(1 + \frac{1}{n}\right)^{n + 1}
```

| $`n`$ | below | above |
|---|---|---|
| 1 | 2 | 4 |
| 2 | 2.25 | 3.375 |
| 10 | 2.5937 | 2.8531 |
| 100 | 2.7048 | 2.7319 |
| 1000 | 2.7169 | 2.7196 |

Their distance is $`\frac{e_n}{n}`$, so it's below $`\frac{4}{n}`$, and it goes to 0. They're nested intervals. The number that's in all of them is $`e \approx 2.718281828`$.

It's a slow way to $`e`$. For three more digits, you need a thousand times as many steps. Unit 2 has a much faster one.

## Minus instead of plus

What's the limit of $`(1 - \frac{1}{n})^n`$? Turn the fraction around:

```math
1 - \frac{1}{n} = \frac{n - 1}{n} = \frac{1}{1 + \frac{1}{n - 1}}
```

So $`(1 - \frac{1}{n})^n = 1 : \left(1 + \frac{1}{n - 1}\right)^n`$. The bottom is $`f_{n - 1}`$, and it goes to $`e`$. So the limit is $`\frac{1}{e} \approx 0.368`$.

If something has a chance of 1 in 100, and you try 100 times, you fail every time with a chance of about 37%.

> [!PITFALL]
> $`1 + \frac{1}{n} \to 1`$, and 1 to any power is 1. So is the limit 1? No! You can't let the inner $`n`$ go first and keep the outer one waiting. Both go at the same time.

> [!TIP]
> `ebounds(1000)` ([try it](/math#ebounds%281000%29)) gives both walls with safe digits.

## Practice

1. What's $`e_2 = (1 + \frac{1}{2})^2`$ as a fraction?
2. What's $`e_3`$ as a fraction?
3. What's $`f_2 = (1 + \frac{1}{2})^3`$ as a fraction?

What's the limit? Write it with $`e`$.

4. $`\left(1 + \frac{1}{n}\right)^{n + 5}`$
5. $`\left(1 + \frac{1}{n}\right)^{2n}`$
6. $`\left(1 + \frac{1}{2n}\right)^{2n}`$
7. $`\left(1 - \frac{1}{n}\right)^{3n}`$

And now:

8. Is $`(1 + \frac{1}{n})^n`$ ever above 3?
9. What's the limit of $`\left(1 + \frac{1}{n}\right)^{10}`$?

:::solution Answers
1. $`\frac{9}{4}`$. $`1.5^2`$.
2. $`\frac{64}{27}`$. $`(\frac{4}{3})^3`$, about 2.37.
3. $`\frac{27}{8}`$. That's 3.375.
4. $`e`$. The five extra factors go to 1.
5. $`e^2`$. It's $`e_n^2`$.
6. $`e`$. These are the terms of $`e_n`$ with even places.
7. $`e^{-3}`$. The third power of $`\frac{1}{e}`$.
8. No. It's always below $`f_n`$, and $`f_{10}`$ is about 2.85.
9. $`1`$. Here the exponent stands still, and ten factors go to 1 each.
:::

## Self-check

> [!CHECK]
> - Which inequality shows that $`(1 + \frac{1}{n})^n`$ rises?
> - How do you trap $`e`$?
> - Why isn't the limit 1?
