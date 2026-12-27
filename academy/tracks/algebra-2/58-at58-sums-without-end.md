---
title: "AT58: Sums without end"
group: "Unit 5: Sequences and series"
summary: You can add endlessly many numbers and still get a finite sum, if they shrink by a fixed factor.
---
## What you'll learn

- how an endless sum can have a value
- the formula for an infinite geometric series
- how to turn 0.777… into a fraction

## Half of what's left

Eat half a pizza, then half of what's left, then half of that again. After $`n`$ bites you've had

```math
\frac{1}{2} + \frac{1}{4} + \frac{1}{8} + \dots + \left(\frac{1}{2}\right)^n = 1 - \left(\frac{1}{2}\right)^n
```

There's always a crumb left, and the crumb goes to 0. The sums $`\frac{1}{2}, \frac{3}{4}, \frac{7}{8}, \frac{15}{16}`$ are a sequence, too, and its limit is 1. That's what we call the value of the endless sum:

```math
\sum_{k=1}^{\infty} \left(\frac{1}{2}\right)^k = 1
```

> **The value of an infinite series is the limit of its sums.** Nobody adds endlessly many numbers. You look at where the sums are going.

```graph
alt: A square with side 1, cut into a half, a quarter, an eighth, a sixteenth and so on. The pieces get smaller and smaller toward one corner, and together they fill the square.
x: -0.05..1.05
y: -0.05..1.05
xstep: 2
ystep: 2
size: equal
grid: none
polygon (0, 0) (1, 0) (1, 1) (0, 1)
segment (0.5, 0) (0.5, 1)
segment (0.5, 0.5) (1, 0.5)
segment (0.75, 0.5) (0.75, 1)
segment (0.75, 0.75) (1, 0.75)
segment (0.875, 0.75) (0.875, 1)
segment (0.875, 0.875) (1, 0.875)
text (0.25, 0.5) "1/2"
text (0.75, 0.25) "1/4"
text (0.625, 0.75) "1/8"
text (0.875, 0.625) "1/16"
```

## The formula

In [AT56](/tracks/algebra-2/at56-add-up-the-factors) you found $`s_n = a_1 \cdot \frac{1 - r^n}{1 - r}`$. If $`r`$ is between -1 and 1, then $`r^n`$ goes to 0 ([AT57](/tracks/algebra-2/at57-where-is-it-going)), and this is left:

```math
s = \frac{a_1}{1 - r} \qquad \text{for } -1 < r < 1
```

> **The first term, divided by 1 minus the factor.**

*Work out 12 + 4 + 4/3 + …* The factor is $`\frac{1}{3}`$:

```math
s = \frac{12}{1 - \frac{1}{3}} = \frac{12}{\frac{2}{3}} = 18
```

*Work out 8 − 4 + 2 − 1 + …* The factor is $`-\frac{1}{2}`$:

```math
s = \frac{8}{1 + \frac{1}{2}} = \frac{16}{3}
```

> [!PITFALL]
> Check the factor first. For $`1 + 2 + 4 + 8 + \dots`$ the formula says $`\frac{1}{1 - 2} = -1`$, and that's nonsense: the sums grow without end. The series **diverges**, and the formula doesn't hold.

## Repeating decimals

$`0.777\dots`$ is a geometric series in disguise: $`\frac{7}{10} + \frac{7}{100} + \frac{7}{1000} + \dots`$, with the factor $`\frac{1}{10}`$.

```math
0.777\dots = \frac{\frac{7}{10}}{1 - \frac{1}{10}} = \frac{7}{9}
```

With two repeating digits the factor is $`\frac{1}{100}`$:

```math
0.363636\dots = \frac{\frac{36}{100}}{1 - \frac{1}{100}} = \frac{36}{99} = \frac{4}{11}
```

So every repeating decimal is a fraction: the digits that repeat, over just as many nines. And with a 9 you get a famous one:

```math
0.999\dots = \frac{9}{9} = 1
```

It isn't "almost 1". It's another way to write 1. There's no room for a number between the two.

## A ball that bounces

*A ball falls from 2 m, and bounces back to 60% of its height each time. How far does it travel?* It falls 2 m once. After that, every height counts twice, up and down: $`1.2`$ m, then $`0.72`$ m, and so on.

```math
2 + 2 \cdot \frac{1.2}{1 - 0.6} = 2 + 6 = 8
```

Endlessly many bounces, and only 8 m.

> [!NOTE]
> Terms that go to 0 aren't enough. $`1 + \frac{1}{2} + \frac{1}{3} + \frac{1}{4} + \dots`$ grows past every number, only very slowly. Group it: $`\frac{1}{3} + \frac{1}{4}`$ is more than $`\frac{1}{2}`$, the next four terms are together more than $`\frac{1}{2}`$, the next eight again. That's the **harmonic series**, and it isn't geometric.

## Practice

1. Work out $`\sum_{k=1}^{\infty} \left(\frac{1}{3}\right)^k`$.
2. $`a_1 = 10`$, $`r = \frac{1}{5}`$. What's the sum without end?
3. Work out $`\sum_{k=0}^{\infty} 6 \cdot \left(\frac{3}{4}\right)^k`$.
4. $`a_1 = 9`$, $`r = -\frac{1}{2}`$. What's the sum without end?
5. Does $`\sum_{k=1}^{\infty} \left(\frac{5}{4}\right)^k`$ have a value?
6. Write $`0.444\dots`$ as a fraction.
7. Write $`0.272727\dots`$ as a fraction in lowest terms.
8. An infinite geometric series has the first term 6 and the sum 8. What is $`r`$?
9. For which $`x`$ does $`1 + x + x^2 + x^3 + \dots`$ have a value?
10. A pendulum swings 50 cm, and each swing is 90% as long as the one before it. How far does it swing in all, in centimeters?

:::solution Answers
1. $`\frac{1}{2}`$
2. $`\frac{25}{2}`$
3. $`24`$
4. $`6`$
5. No. The factor is above 1, so the sums grow without end.
6. $`\frac{4}{9}`$
7. $`\frac{3}{11}`$
8. $`\frac{1}{4}`$, because $`\frac{6}{1 - r} = 8`$ gives $`1 - r = \frac{3}{4}`$.
9. $`-1 < x < 1`$
10. $`500`$
:::

## Self-check

> [!CHECK]
> - What is the value of a series without end?
> - What do you check before you use the formula?
> - Why is $`0.999\dots`$ the same number as 1?
