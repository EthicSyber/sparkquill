---
title: "RA27: Digits without end"
group: "Unit 2: Infinite sums"
summary: A decimal number is a series, and that settles why 0.999... is 1.
---
## What you'll learn

- what the digits behind the point really mean
- why 0.999... and 1 are the same number
- which numbers have digits that repeat

## A decimal is a series

What's $`0.d_1 d_2 d_3 \dots`$? It's this sum:

```math
\frac{d_1}{10} + \frac{d_2}{100} + \frac{d_3}{1000} + \dots = \sum_{n=1}^{\infty} \frac{d_n}{10^n}
```

Each digit is at most 9, so the terms are at most $`\frac{9}{10^n}`$. That's a geometric series, and it converges. So **every** row of digits, however wild, is a real number. That's completeness at work: among the fractions, most rows of digits would point into a hole.

## The famous one

```math
0.999\dots = \sum_{n=1}^{\infty} \frac{9}{10^n} = \frac{9}{10} \cdot \frac{1}{1 - \frac{1}{10}} = 1
```

It isn't "nearly 1", and it doesn't "get close to 1". The partial sums 0.9, 0.99, 0.999 get close. The number $`0.999\dots`$ is their **limit**, and that's 1. If you still feel that something is missing: how much? The gap would have to be below $`\frac{1}{10^n}`$ for every $`n`$. By [RA3](/tracks/real-analysis/ra03-no-number-is-too-large), only 0 is.

So some numbers have two names: $`0.5 = 0.4999\dots`$, and $`2.37 = 2.36999\dots`$. How many names can a number have?

> [!NOTE]
> Two different rows of digits give the same number only if one of them ends in 000... and the other one in 999....

> **Why?** Let the first difference be at place $`k`$, with the larger digit in the first row. There, it's ahead by at least $`\frac{1}{10^k}`$. The other row can only catch up with its later digits, and those are worth at most $`\frac{9}{10^{k + 1}} + \frac{9}{10^{k + 2}} + \dots = \frac{1}{10^k}`$. So it just reaches it if all its later digits are 9, all those of the first row are 0, and the difference at $`k`$ is exactly 1. ∎

## Every number has digits

Let $`x`$ be a number with $`0 \le x < 1`$. Cut the interval from 0 to 1 into ten equal parts, and see in which one $`x`$ is. That's $`d_1`$. Cut this part into ten, and so on. The parts are nested, and their lengths go to 0. So the digits point at exactly one number, and it's $`x`$ ([RA11](/tracks/real-analysis/ra11-up-but-never-over)).

Nothing here needs the number ten. In base two, you halve each time, and the digits are 0 and 1. In base three, they are 0, 1 and 2. You'll need that in the last lesson of this unit.

## Which digits repeat?

> [!NOTE]
> The digits of a number repeat from some place on exactly if the number is a fraction.

> **Why?** If they repeat, the number is a finite part plus a geometric series with fractions, as in $`0.12\overline{12} = \frac{12}{100} \cdot \frac{1}{1 - \frac{1}{100}} = \frac{12}{99}`$. And if the number is $`\frac{p}{q}`$, do long division ([AR15](/tracks/arithmetic/ar15-from-words-to-numbers)). Each remainder is below $`q`$, so there are at most $`q`$ different ones. Once a remainder comes back, everything repeats. ∎

(The bar marks the digits that repeat.) So $`\sqrt{2}`$ has digits that never repeat, and you know it without looking at a single one.

> [!PITFALL]
> Rounding is not the same as the number. $`\frac{1}{3}`$ isn't 0.333, and it isn't 0.3333333333 either. It's the limit.

> [!TIP]
> `tofraction(0.1, 6)` ([try it](/math#tofraction%280.1%2C%206%29)) reads $`0.1666\dots`$ and gives the fraction. The second number has the digits that repeat.

## Practice

Write it as a fraction.

1. $`0.777\dots`$
2. $`0.4999\dots`$
3. $`0.090909\dots`$
4. $`0.8333\dots`$

And now:

5. What's the other name of $`0.25`$?
6. In base two, what's $`0.111\dots`$?
7. In base three, what's $`0.111\dots`$?
8. Does $`0.101001000100001\dots`$ belong to a fraction? (There's one more 0 each time.)
9. How long can the repeating part of $`\frac{1}{7}`$ be at most?

:::solution Answers
1. $`\frac{7}{9}`$.
2. $`\frac{1}{2}`$.
3. $`\frac{9}{99} = \frac{1}{11}`$.
4. $`\frac{8}{10} + \frac{3}{90} = \frac{5}{6}`$.
5. $`0.24999\dots`$
6. $`1`$. It's $`\frac{1}{2} + \frac{1}{4} + \frac{1}{8} + \dots`$
7. $`\frac{1}{2}`$. It's $`\frac{1}{3} + \frac{1}{9} + \dots = \frac{1/3}{1 - 1/3}`$.
8. No. The digits never repeat.
9. $`6`$. The remainder 0 would end the division, so 1 to 6 are left. (It's exactly 6.)
:::
