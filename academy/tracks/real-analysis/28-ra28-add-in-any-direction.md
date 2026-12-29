---
title: "RA28: Add in any direction"
group: "Unit 2: Infinite sums"
summary: A table of numbers has two sums, by rows and by columns, and they can be different.
---
## What you'll learn

- how an endless table can have two sums
- when the order of two sums doesn't matter
- a trick that finds hard sums

## Two bookkeepers

Two bookkeepers add up the same table. One adds up each row first, and then the results. The other one starts with the columns. For a finite table, both get the same number. Now look at this endless one:

| | | | | |
|---|---|---|---|---|
| 1 | -1 | 0 | 0 | ... |
| 0 | 1 | -1 | 0 | ... |
| 0 | 0 | 1 | -1 | ... |
| 0 | 0 | 0 | 1 | ... |

Every row has the sum $`1 - 1 = 0`$. So the first one gets 0. But the first column has the sum 1, and all other columns have the sum $`-1 + 1 = 0`$. So the second one gets 1.

Nobody made a mistake. In symbols, with $`a_{ij}`$ in row $`i`$ and column $`j`$:

```math
\sum_{i=1}^{\infty}\left(\sum_{j=1}^{\infty} a_{ij}\right) \ne \sum_{j=1}^{\infty}\left(\sum_{i=1}^{\infty} a_{ij}\right)
```

Each side is a limit of limits, and limits don't always trade places. That's a big topic of unit 5.

## When it's safe

> [!NOTE]
> **Tables without minus signs.** If all $`a_{ij} \ge 0`$, both orders give the same result, a number or $`\infty`$.

> **Why?** Let $`S`$ be the supremum of all sums of finitely many entries. Every sum by rows is at most $`S`$: take the first $`m`$ rows, and only the first $`n`$ entries of each. That's a finite sum, so it's at most $`S`$, and that stays true in the limit $`n \to \infty`$, and then for $`m \to \infty`$. On the other hand, any finite choice of entries sits inside finitely many rows, so the sum by rows is at least that. So it's exactly $`S`$. The same is true for the columns. ∎

> [!NOTE]
> **Tables that converge absolutely.** If the table of the sizes $`|a_{ij}|`$ has a finite sum, both orders give the same number.

> **Why?** Write each entry as $`p_{ij} - m_{ij}`$, where $`p_{ij}`$ is the entry if it's positive, and $`m_{ij}`$ its size if it's negative, and 0 otherwise. Both tables have no minus signs, and finite sums. So you may swap in each one, and then subtract. ∎

In the example above, the sizes add up to $`2 + 2 + 2 + \dots = \infty`$. So there's no promise.

## Swap, and win

Swapping isn't only a danger, it's a tool. *What's the sum of all numbers $`\frac{1}{n^k}`$ with $`n \ge 2`$ and $`k \ge 2`$?* So $`\frac{1}{4} + \frac{1}{8} + \frac{1}{16} + \dots`$, plus $`\frac{1}{9} + \frac{1}{27} + \dots`$, plus $`\frac{1}{16} + \frac{1}{64} + \dots`$ and so on.

If you first fix $`k`$, you need $`\sum \frac{1}{n^2}`$, $`\sum \frac{1}{n^3}`$ and so on, and nobody knows a simple form for all of those. But no term is negative, so swap. Fix $`n`$, and you get a geometric series:

```math
\sum_{k=2}^{\infty} \frac{1}{n^k} = \frac{1}{n^2} \cdot \frac{1}{1 - \frac{1}{n}} = \frac{1}{n(n - 1)}
```

And that's a telescope ([RA17](/tracks/real-analysis/ra17-almost-all-cancels)): $`\sum_{n=2}^{\infty} \frac{1}{n(n - 1)} = 1`$. All these fractions together are exactly 1.

> [!PITFALL]
> Even if both orders give the same number, the sizes can add up to $`\infty`$, and a third order gives something else. Only the sizes tell you that you're safe.

> [!TIP]
> With `partialsums(1/n^2 + 1/n^3 + 1/n^4, n, 2, 100)` ([try it](/math#partialsums%281%2Fn%5E2%20%2B%201%2Fn%5E3%20%2B%201%2Fn%5E4%2C%20n%2C%202%2C%20100%29)), you can check how close the first three columns already come to 1.

## Practice

A table has $`a_{ij} = \frac{1}{2^i 3^j}`$ with $`i, j \ge 1`$.

1. What's the sum of row 1?
2. What's the sum of the whole table?
3. May you swap the order?

And now:

4. A table has 1 in each place $`(i, i)`$, $`-1`$ in each place $`(i + 1, i)`$, and 0 everywhere else. What do the rows add up to, all together?
5. And the columns?
6. All entries are at least 0, and the sum by rows is 5. What's the sum by columns?
7. $`\sum_{n=1}^{\infty} \frac{n}{2^n}`$ is a table: row $`n`$ has $`n`$ times the number $`\frac{1}{2^n}`$. Add by columns. What's the sum?
8. In the first table of this lesson, what do rows 1 to 3 add up to, if you only take columns 1 to 3?
9. And what do rows 1 to 3 add up to with all their columns?

:::solution Answers
1. $`\frac{1}{4}`$. It's $`\frac{1}{2}\left(\frac{1}{3} + \frac{1}{9} + \dots\right)`$.
2. $`1 \cdot \frac{1}{2} = \frac{1}{2}`$.
3. Yes. No entry is negative.
4. $`1`$. Row 1 has the sum 1, and all others $`-1 + 1 = 0`$.
5. $`0`$. Each column has the sum $`1 - 1 = 0`$.
6. $`5`$.
7. $`2`$. Column 1 is $`\frac{1}{2} + \frac{1}{4} + \dots = 1`$. Column 2 starts at row 2, so it's $`\frac{1}{2}`$, and the next one is $`\frac{1}{4}`$. Together, that's $`1 + \frac{1}{2} + \frac{1}{4} + \dots`$
8. $`1`$. Row 3 loses its $`-1`$, because that's in column 4.
9. $`0`$. That's how the two limits get apart.
:::
