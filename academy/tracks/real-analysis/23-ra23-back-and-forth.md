---
title: "RA23: Back and forth"
group: "Unit 2: Infinite sums"
summary: If the signs change and the terms fall to 0, the sum settles, and you know how far away you are.
---
## What you'll learn

- the alternating series test, with nested intervals
- the simplest error bound there is
- why "falling" can't be left out

## A swing that calms down

The harmonic series diverges. But what if every second sign is a minus?

```math
1 - \frac{1}{2} + \frac{1}{3} - \frac{1}{4} + \frac{1}{5} - \dots
```

The partial sums are 1, 0.5, 0.833, 0.583, 0.783, and so on. Up, down, up, down, and each step is shorter than the one before. So they can't leave the space between the last two of them.

```graph
alt: The partial sums of 1 - 1/2 + 1/3 and so on as points for N from 1 to 14, joined by lines. They swing up and down around a dashed line at 0.693, and the swings get smaller.
title: Each swing is shorter than the one before
x: 0..14.6
y: 0.35..1.1
xstep: 2
ystep: 0.1
dashed line (0, 0.6931) (1, 0.6931)
segment (1, 1.0000) (2, 0.5000)
segment (2, 0.5000) (3, 0.8333)
segment (3, 0.8333) (4, 0.5833)
segment (4, 0.5833) (5, 0.7833)
segment (5, 0.7833) (6, 0.6167)
segment (6, 0.6167) (7, 0.7595)
segment (7, 0.7595) (8, 0.6345)
segment (8, 0.6345) (9, 0.7456)
segment (9, 0.7456) (10, 0.6456)
segment (10, 0.6456) (11, 0.7365)
segment (11, 0.7365) (12, 0.6532)
segment (12, 0.6532) (13, 0.7301)
segment (13, 0.7301) (14, 0.6587)
point (1, 1.0000)
point (2, 0.5000)
point (3, 0.8333)
point (4, 0.5833)
point (5, 0.7833)
point (6, 0.6167)
point (7, 0.7595)
point (8, 0.6345)
point (9, 0.7456)
point (10, 0.6456)
point (11, 0.7365)
point (12, 0.6532)
point (13, 0.7301)
point (14, 0.6587)
```

> [!NOTE]
> **Alternating series (Leibniz).** Let $`b_1 \ge b_2 \ge b_3 \ge \dots`$ with $`b_n \to 0`$. Then $`b_1 - b_2 + b_3 - b_4 + \dots`$ converges. The sum is always between two neighboring partial sums.

> **Why?** The partial sums at the odd places fall, because $`s_3 = s_1 - (b_2 - b_3) \le s_1`$ and so on. Those at the even places rise. And $`s_{2k + 1} - s_{2k} = b_{2k + 1} \ge 0`$. So the intervals $`[s_{2k}, s_{2k + 1}]`$ are nested, and their lengths $`b_{2k + 1}`$ go to 0. By [RA11](/tracks/real-analysis/ra11-up-but-never-over), exactly one number is in all of them. Both kinds of partial sums go to it. ∎

So $`1 - \frac{1}{2} + \frac{1}{3} - \dots`$ converges. You know its sum from [CA64](/tracks/calculus/ca64-plus-minus-plus) and [CA70](/tracks/calculus/ca70-everything-from-one-point): it's $`\ln(2)`$, about 0.693.

## An error bound for free

The sum $`s`$ is between $`s_N`$ and $`s_{N + 1}`$. The distance of those two is $`b_{N + 1}`$. So:

> [!NOTE]
> The error after $`N`$ terms is at most the first term that you leave out: $`|s - s_N| \le b_{N + 1}`$. And the rest has the sign of that term.

For $`\ln(2)`$ with an error of at most 0.01, you need $`\frac{1}{N + 1} \le 0.01`$, so 99 terms. That's a lot of work for two digits. For $`\sum_{n=0}^{\infty} \frac{(-1)^n}{n!}`$, five terms are enough: they go up to $`\frac{1}{4!}`$, and the next one, $`\frac{1}{5!} = \frac{1}{120}`$, is already below 0.01.

## What if they don't fall?

Going to 0 with changing signs isn't enough. Take these terms:

```math
1 - \frac{1}{2} + \frac{1}{2} - \frac{1}{4} + \frac{1}{3} - \frac{1}{8} + \frac{1}{4} - \frac{1}{16} + \dots
```

The positive ones are $`\frac{1}{n}`$, the negative ones are $`\frac{1}{2^n}`$. All of them go to 0, and the signs change every time. But the negative ones add up to only 1, and the positive ones pass every number. So the series diverges. The step back is too short again and again.

> [!PITFALL]
> Check all three conditions: the signs change, the sizes **fall** (from some place on), and they go to 0. If the sizes don't go to 0, the series diverges anyway, by [RA18](/tracks/real-analysis/ra18-small-isnt-enough).

> [!TIP]
> `restafter((-1)^n/n, 10)` ([try it](/math#restafter%28%28-1%29%5En%2Fn%2C%2010%29)) traps the rest after 10 terms, and `enoughterms((-1)^n/n, 1/100)` ([try it](/math#enoughterms%28%28-1%29%5En%2Fn%2C%201%2F100%29)) counts how many terms you need until the bound is **below** 0.01.

## Practice

Does it converge?

1. $`\sum \frac{(-1)^n}{\sqrt{n}}`$
2. $`\sum (-1)^n \frac{n}{2n + 1}`$
3. $`\sum \frac{(-1)^n}{\ln(n)}`$, from $`n = 2`$ on
4. $`\sum \frac{\cos(n\pi)}{n^2}`$

How large can the error be?

5. $`1 - \frac{1}{4} + \frac{1}{9} - \frac{1}{16} + \dots`$ after 9 terms
6. $`1 - \frac{1}{3} + \frac{1}{5} - \frac{1}{7} + \dots`$ after 50 terms

And now:

7. $`s_7 = 2.31`$ and $`s_8 = 2.27`$ in an alternating series as above. What do you know about $`s`$?
8. $`s_{10}`$ was reached with a minus. Is it too large or too small?
9. How many terms of $`1 - \frac{1}{2} + \frac{1}{3} - \dots`$ make sure that the error is at most $`\frac{1}{1000}`$?

:::solution Answers
1. Yes. $`\frac{1}{\sqrt{n}}`$ falls to 0.
2. No. The sizes go to $`\frac{1}{2}`$.
3. Yes. $`\frac{1}{\ln(n)}`$ falls to 0.
4. Yes. $`\cos(n\pi) = (-1)^n`$.
5. At most $`\frac{1}{100}`$, the size of term 10.
6. At most $`\frac{1}{101}`$. Term number $`n`$ is $`\frac{1}{2n - 1}`$.
7. It's between $`2.27`$ and $`2.31`$.
8. Too small. The next step goes up again, and the sum is in between.
9. $`999`$. The next term is $`\frac{1}{1000}`$.
:::
