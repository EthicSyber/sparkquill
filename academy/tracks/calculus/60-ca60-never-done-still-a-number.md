---
title: "CA60: Never done, still a number"
group: "Unit 5: Series"
summary: Add without an end, and look at where the sums are going.
---
## What you'll learn

- what an endless sum means
- how to add up a series where nearly everything cancels
- the difference between a sequence and a series

## Look at the sums

Nobody can add endlessly many numbers. In [AT58](/tracks/algebra-2/at58-sums-without-end) you found a way around that: stop after $`n`$ numbers, write down the sum so far, and see where these **partial sums** are going.

*Add up $`\frac{1}{1 \cdot 2} + \frac{1}{2 \cdot 3} + \frac{1}{3 \cdot 4} + \dots`$ without an end.*

```math
s_1 = \frac{1}{2} \qquad s_2 = \frac{2}{3} \qquad s_3 = \frac{3}{4} \qquad s_4 = \frac{4}{5}
```

It looks as if $`s_n = \frac{n}{n + 1}`$. The sums come as close to 1 as you like, and they never get past it. So the value of this **series** is 1.

```graph
alt: The first ten partial sums as points: one half, two thirds, three quarters and so on. They climb more and more slowly toward a dashed line at the height 1.
title: Every sum is a bit closer to 1
x: -0.5..10.8
y: -0.15..1.25
xstep: 1
ystep: 0.5
dashed segment (0, 1) (10.8, 1)
point (1, 0.5000)
point (2, 0.6667)
point (3, 0.7500)
point (4, 0.8000)
point (5, 0.8333)
point (6, 0.8571)
point (7, 0.8750)
point (8, 0.8889)
point (9, 0.9000)
point (10, 0.9091)
```

> **A series converges if its partial sums have a limit. That limit is its value. If they have none, the series diverges.**

It's the same idea as in [CA51](/tracks/calculus/ca51-all-the-way-to-infinity): stop somewhere, then let the end run away.

## Why does it come out so neatly?

Take the fraction apart, as in [CA48](/tracks/calculus/ca48-taken-apart):

```math
\frac{1}{k(k + 1)} = \frac{1}{k} - \frac{1}{k + 1}
```

Now write the sum down, and look at what happens:

```math
s_n = \left(1 - \frac{1}{2}\right) + \left(\frac{1}{2} - \frac{1}{3}\right) + \left(\frac{1}{3} - \frac{1}{4}\right) + \dots + \left(\frac{1}{n} - \frac{1}{n + 1}\right) = 1 - \frac{1}{n + 1}
```

Every number is taken away again by the next pair of brackets. Only the first and the last are left. The sum folds up like an old telescope, so it's called a **telescoping** series.

Sometimes more is left. In $`\frac{1}{k(k + 2)} = \frac{1}{2}\left(\frac{1}{k} - \frac{1}{k + 2}\right)`$, a number is taken away two steps later. So the first **two** numbers stay, 1 and $`\frac{1}{2}`$:

```math
\sum_{k=1}^{\infty} \frac{1}{k(k + 2)} = \frac{1}{2}\left(1 + \frac{1}{2}\right) = \frac{3}{4}
```

## The one you know

The geometric series multiplies by the same factor $`r`$ again and again. It converges if $`-1 < r < 1`$:

```math
\sum_{k=0}^{\infty} a r^k = \frac{a}{1 - r}
```

The $`a`$ is always the **first term**, wherever the counting starts. For $`\sum_{k=2}^{\infty} \frac{1}{3^k}`$ it's $`\frac{1}{9}`$, so the value is $`\frac{1}{9} : \frac{2}{3} = \frac{1}{6}`$.

> [!PITFALL]
> A **sequence** is a list of numbers. A **series** is what you get when you add them up. The sequence $`1, 1, 1, \dots`$ has the limit 1. The series $`1 + 1 + 1 + \dots`$ has none.

> [!TIP]
> [`partialsums(1/(n*(n+1)), n, 1, 10)`](/math#partialsums%281%2F%28n%2A%28n%2B1%29%29%2C%20n%2C%201%2C%2010%29) lists the first sums, and [`sum(1/(n*(n+1)), n, 1, inf)`](/math#sum%281%2F%28n%2A%28n%2B1%29%29%2C%20n%2C%201%2C%20inf%29) finds the value.

## Practice

Find the value.

1. $`\sum_{k=0}^{\infty} \left(\dfrac{2}{3}\right)^k`$
2. $`\sum_{k=1}^{\infty} \dfrac{5}{4^k}`$
3. $`\sum_{k=0}^{\infty} \left(-\dfrac{1}{2}\right)^k`$
4. $`\sum_{k=3}^{\infty} \dfrac{1}{2^k}`$
5. $`\sum_{k=3}^{\infty} \dfrac{1}{k(k + 1)}`$
6. $`\sum_{k=1}^{\infty} \dfrac{2}{4k^2 - 1}`$
7. $`\sum_{k=1}^{\infty} \dfrac{1}{k(k + 3)}`$
8. The partial sums of a series are $`s_n = \dfrac{3n}{n + 2}`$. What's its value?
9. A ball falls from a height of 2 meters. After every bounce, it reaches $`\dfrac{3}{4}`$ of the height before. How far does it travel in all?

:::solution Answers
1. $`3`$
2. $`\dfrac{5}{3}`$, because the first term is $`\frac{5}{4}`$.
3. $`\dfrac{2}{3}`$
4. $`\dfrac{1}{4}`$
5. $`\dfrac{1}{3}`$
6. $`1`$, because the term is $`\frac{1}{2k - 1} - \frac{1}{2k + 1}`$.
7. $`\dfrac{11}{18}`$, which is a third of $`1 + \frac{1}{2} + \frac{1}{3}`$.
8. $`3`$
9. $`14`$ meters: 2 down, and then every height twice.
:::

## Self-check

> [!CHECK]
> - What's a partial sum?
> - Why does nearly everything cancel in a telescoping series?
> - What does $`a`$ stand for in $`\frac{a}{1 - r}`$?

## Checkpoint

Most series don't fold up so nicely. Often you only want to know whether there's a value at all. The quickest check comes first: [CA61](/tracks/calculus/ca61-the-terms-have-to-vanish).
