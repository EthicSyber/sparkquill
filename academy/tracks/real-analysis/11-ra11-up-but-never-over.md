---
title: "RA11: Up, but never over"
group: "Unit 1: Numbers and limits"
summary: A sequence that only rises and has a ceiling must have a limit, even if nobody knows which one.
---
## What you'll learn

- why rising and bounded is enough for a limit
- how to use it when you don't know the limit
- how to catch a number with nested intervals

## The ceiling theorem

All limits so far needed a guess. You had to know $`L`$ before you could prove anything. Now completeness finds the limit for you.

A sequence is **rising** if $`a_1 \le a_2 \le a_3 \le \dots`$, and **falling** if it's the other way round. Both are called **monotone**.

> [!NOTE]
> A sequence that's rising and bounded above converges. Its limit is the supremum of its terms.

> **Why?** The set of all terms is bounded above, so it has a supremum $`s`$. Let $`\varepsilon > 0`$. Since $`s`$ is the smallest upper bound, some term $`a_N`$ is above $`s - \varepsilon`$. The sequence rises, so all later terms are at least $`a_N`$. And no term is above $`s`$. So $`s - \varepsilon < a_n \le s`$ for all $`n \ge N`$. ∎

In the same way, falling and bounded below converges to the infimum.

```graph
alt: The terms n/(n + 1) for n from 1 to 15 as points. They rise and come closer to a dashed level line at the height 1, but stay below it.
title: A ceiling at 1
x: 0..15.5
y: 0.4..1.1
xstep: 2
ystep: 0.1
dashed line (0, 1) (1, 1)
point (1, 0.5)
point (2, 0.6667)
point (3, 0.75)
point (4, 0.8)
point (5, 0.8333)
point (6, 0.8571)
point (7, 0.875)
point (8, 0.8889)
point (9, 0.9)
point (10, 0.9091)
point (11, 0.9167)
point (12, 0.9231)
point (13, 0.9286)
point (14, 0.9333)
point (15, 0.9375)
```

## A limit without a name

Look at this sum of $`n`$ parts:

```math
a_n = \frac{1}{n + 1} + \frac{1}{n + 2} + \dots + \frac{1}{2n}
```

$`a_1 = \frac{1}{2}`$, $`a_2 = \frac{1}{3} + \frac{1}{4} = \frac{7}{12}`$, and $`a_3 = \frac{37}{60}`$. What's the limit? No idea. But does it have one?

It's bounded: there are $`n`$ parts, and each one is at most $`\frac{1}{n + 1}`$, so $`a_n < 1`$. And it rises. From $`a_n`$ to $`a_{n + 1}`$, the part $`\frac{1}{n + 1}`$ goes away, and two new ones come:

```math
a_{n + 1} - a_n = \frac{1}{2n + 1} + \frac{1}{2n + 2} - \frac{1}{n + 1} = \frac{1}{2n + 1} - \frac{1}{2n + 2} > 0
```

So there's a limit. (It's $`\ln(2)`$, and unit 4 shows why.)

## Nested intervals

An interval $`[a, b]`$ has all numbers from $`a`$ to $`b`$, with both ends. Now take a whole row of them, each one inside the one before, and let their lengths go to 0.

> [!NOTE]
> **Nested intervals.** If $`[a_1, b_1]`$ contains $`[a_2, b_2]`$, which contains $`[a_3, b_3]`$ and so on, and $`b_n - a_n \to 0`$, then exactly one number is in all of them.

> **Why?** The left ends rise, and all of them are below $`b_1`$. So $`a_n \to s`$. The right ends fall, and all of them are above $`a_1`$. So $`b_n \to t`$. Since $`b_n - a_n \to 0`$, $`s = t`$. The number $`s`$ is above all left ends and below all right ends, so it's in every interval. A second number would have a fixed distance to $`s`$, and no short interval has room for both. ∎

That's how you find $`\sqrt{2}`$ digit by digit: $`[1, 2]`$, $`[1.4, 1.5]`$, $`[1.41, 1.42]`$ and so on.

> [!PITFALL]
> The ends must belong to the intervals. All the intervals from 0 to $`\frac{1}{n}`$ **without** their ends are nested, and their lengths go to 0, but no number is in all of them.

> [!TIP]
> `rising(100n/(n^2 + 400))` ([try it](/math#rising%28100n%2F%28n%5E2%20%2B%20400%29%29)) checks whether a sequence only goes one way, and from where on. The first terms never matter for a limit.

## Practice

Rising, falling or neither?

1. $`a_n = \frac{n}{n + 1}`$
2. $`a_n = \frac{n + 5}{n}`$
3. $`a_n = \frac{(-1)^n}{n}`$

Must it converge?

4. It's rising, and always below 1000.
5. It's falling, and always below 1000.
6. It's bounded.

And now:

7. $`a_n`$ rises, and $`\sup a_n = 12`$. What's the limit?
8. Which number is in all intervals $`[3 - \frac{1}{n}, 3 + \frac{2}{n}]`$?
9. You start with $`[1, 2]`$, and halve the interval each time. How many halvings make it shorter than 0.001?

:::solution Answers
1. Rising. The gap to 1 is $`\frac{1}{n + 1}`$, and it shrinks.
2. Falling. It's $`1 + \frac{5}{n}`$.
3. Neither. The sign changes every time.
4. Yes. That's the ceiling theorem.
5. No. It could be $`-n`$. It needs a floor, not a ceiling.
6. No. It could jump back and forth.
7. $`12`$. The supremum is the limit.
8. $`3`$. Both ends go to 3.
9. $`10`$. $`\frac{1}{2^{10}} = \frac{1}{1024}`$.
:::

## Self-check

> [!CHECK]
> - Why does a rising sequence with a ceiling have a limit?
> - Why is this theorem useful if you don't know the limit?
> - What do nested intervals need?
