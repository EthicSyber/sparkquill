---
title: "AT57: Where is it going?"
group: "Unit 5: Sequences and series"
summary: Some sequences get as close as you like to one number. That number is their limit.
---
## What you'll learn

- what it means that a sequence has a limit
- which sequences don't have one
- how to find the limit of a fraction and of a power

## Closer and closer

Look at $`a_n = \frac{n}{n+1}`$:

| $`n`$ | 1 | 2 | 10 | 100 | 1000 |
|---|---|---|---|---|---|
| $`a_n`$ | 0.5 | 0.667 | 0.909 | 0.990 | 0.999 |

The terms get close to 1. How close? As close as you like: whatever tiny distance you ask for, from some place on **all** terms are closer than that. So 1 is the **limit** of the sequence:

```math
\lim_{n \to \infty} \frac{n}{n+1} = 1
```

Read it as "the limit of $`\frac{n}{n+1}`$ for $`n`$ to infinity is 1". Infinity isn't a place you ever get to. It only says that $`n`$ grows without end.

```graph
alt: Points at the places 1 to 12 that climb from height 0.5 and get closer and closer to a dashed line at height 1, without reaching it.
title: a_n = n/(n + 1)
x: 0..13
y: 0..1.3
xstep: 1
ystep: 0.5
dashed line (0, 1) (1, 1)
point (1, 1/2)
point (2, 2/3)
point (3, 3/4)
point (4, 4/5)
point (5, 5/6)
point (6, 6/7)
point (7, 7/8)
point (8, 8/9)
point (9, 9/10)
point (10, 10/11)
point (11, 11/12)
point (12, 12/13)
```

A sequence with a limit **converges**. One without a limit **diverges**.

## The one to know

> **$`\frac{1}{n}`$ goes to 0. So do $`\frac{1}{n^2}`$, $`\frac{5}{n}`$ and every fixed number over a power of $`n`$.**

With it you get every fraction of polynomials. Divide the top and the bottom by the highest power of $`n`$ below, as you did for functions far out ([AT33](/tracks/algebra-2/at33-far-out)):

```math
\frac{6n^2 + 5}{2n^2 - n} = \frac{6 + \frac{5}{n^2}}{2 - \frac{1}{n}}
```

The small fractions go to 0, so the limit is $`\frac{6}{2} = 3`$.

## Powers

What happens to $`r^n`$ depends only on $`r`$:

| $`r`$ | Example | $`r^n`$ for $`n \to \infty`$ |
|---|---|---|
| between -1 and 1 | $`0.5^n`$, $`(-0.9)^n`$ | goes to **0** |
| 1 | $`1^n`$ | stays 1 |
| above 1 | $`1.01^n`$ | grows without end |
| -1 | $`(-1)^n`$ | jumps between -1 and 1 |
| below -1 | $`(-2)^n`$ | jumps, and farther each time |

The first line is the important one. Even $`0.99^n`$ goes to 0. It only takes longer: $`0.99^{1000} \approx 0.00004`$.

*What's the limit of $`5 + 3 \cdot 0.8^n`$?* The power goes to 0, so 5 stays.

## Two ways not to have a limit

- **It grows without end**, as $`n^2`$ does. One also writes $`\lim_{n \to \infty} n^2 = \infty`$, but infinity isn't a number, and the sequence diverges.
- **It can't decide**, as $`(-1)^n`$. Its terms are always at -1 or at 1. No single number has all later terms close to it.

> [!NOTE]
> Signs that take turns don't rule out a limit. $`\frac{(-1)^n}{n}`$ jumps from one side of 0 to the other, but the jumps get smaller and smaller. The limit is 0.

> [!NOTE]
> You know one more limit already: $`\left(1 + \frac{1}{n}\right)^n`$ goes to $`e \approx 2.718`$ ([AT39](/tracks/algebra-2/at39-interest-and-the-number-e)).

## Practice

1. What's the limit of $`\frac{4}{n}`$?
2. What's the limit of $`\frac{3n + 1}{n}`$?
3. What's the limit of $`\frac{2n^2 - 7}{5n^2 + n}`$?
4. What's the limit of $`\frac{n + 10}{n^2}`$?
5. What's the limit of $`7 - 0.3^n`$?
6. What's the limit of $`\left(-\frac{2}{3}\right)^n`$?
7. Does $`a_n = (-1)^n + 2`$ have a limit?
8. What's the limit of $`10 \cdot \left(1 - 0.5^n\right)`$?
9. From which place on is $`\frac{1}{n}`$ smaller than 0.001?
10. Does $`a_n = 1.001^n`$ have a limit?

:::solution Answers
1. $`0`$
2. $`3`$
3. $`\frac{2}{5}`$
4. $`0`$
5. $`7`$
6. $`0`$
7. No. The terms are 1 and 3 in turns.
8. $`10`$
9. $`1001`$, because $`\frac{1}{1000}`$ is exactly 0.001, and it has to be smaller.
10. No. The factor is above 1, so it grows without end, only slowly at first.
:::

## Self-check

> [!CHECK]
> - What does "as close as you like" mean?
> - Which powers go to 0?
> - Why doesn't $`(-1)^n`$ have a limit?
