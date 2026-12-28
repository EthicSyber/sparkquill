---
title: "DM37: The sum of two"
group: "Unit 3: Counting"
summary: Pascal's triangle is a machine for choices, and it's full of patterns that you can prove with a story.
---
## What you'll learn

- why each number is the sum of the two above it
- what the rows and the diagonals add up to
- what the triangle has to do with $`(a + b)^n`$

## One person decides

How many teams of 3 can you choose from 7 people? Look at one of them, Ada. Each team is of one of two kinds:

- **With Ada:** choose 2 more from the other 6. That's $`\binom{6}{2} = 15`$.
- **Without Ada:** choose all 3 from the other 6. That's $`\binom{6}{3} = 20`$.

No team is of both kinds, so add: $`15 + 20 = 35`$. It works for all numbers:

> [!NOTE]
> ```math
> \binom{n}{k} = \binom{n - 1}{k - 1} + \binom{n - 1}{k}
> ```

This is **Pascal's rule**. If you write the numbers in rows, each one is the sum of the two above it:

```text
row 0                  1
row 1                1   1
row 2              1   2   1
row 3            1   3   3   1
row 4          1   4   6   4   1
row 5        1   5  10  10   5   1
row 6      1   6  15  20  15   6   1
row 7    1   7  21  35  35  21   7   1
```

Rows and places both start at 0. So $`\binom{7}{3}`$ is in row 7 at place 3: it's 35.

"Look at one member, with or without it" is one of the strongest ideas in counting. You'll need it three more times in this unit.

## Across a row

The numbers in row 5 add up to $`1 + 5 + 10 + 10 + 5 + 1 = 32 = 2^5`$. No accident: together, they count **all** subsets of a set with 5 members, sorted by size.

```math
\binom{n}{0} + \binom{n}{1} + \dots + \binom{n}{n} = 2^n
```

And with changing signs, a row gives 0: $`1 - 5 + 10 - 10 + 5 - 1 = 0`$. So there are as many subsets with an even size as with an odd size. You can also see it with Ada: take her out of a subset if she's in, and put her in if she isn't. That pairs up the even ones with the odd ones.

## Down a diagonal

Start at the right edge of row 2 and go down along a diagonal: $`1, 3, 6, 10`$. Their sum is 20, and that's the number in the next row, one place further on. In general:

```math
\binom{k}{k} + \binom{k + 1}{k} + \dots + \binom{n}{k} = \binom{n + 1}{k + 1}
```

It's called the **hockey stick**, because the numbers and their sum look like one.

> Choose $`k + 1`$ of the numbers from 1 to $`n + 1`$, and sort your choices by the **largest** number. If the largest is $`m + 1`$, the other $`k`$ come from the $`m`$ numbers below it, so there are $`\binom{m}{k}`$ choices. Add them up for each $`m`$ from $`k`$ to $`n`$. ∎

## Multiply out

What's $`(a + b)^4`$? Four brackets, and from each one you take $`a`$ or $`b`$. To get $`a^2 b^2`$, you take $`b`$ from exactly 2 of the 4 brackets. There are $`\binom{4}{2} = 6`$ ways to do that, so there's $`6a^2 b^2`$ in the result. That's the **binomial theorem**:

```math
(a + b)^n = \sum_{k=0}^{n} \binom{n}{k} a^{n-k} b^k
```

You've used it in [AT60](/tracks/algebra-2/at60-pascals-triangle). Now you know that it's a question about counting. And with $`a = b = 1`$, it says again that a row adds up to $`2^n`$.

> [!PITFALL]
> The third number in row 7 is $`\binom{7}{2}`$, not $`\binom{7}{3}`$, because the places start at 0.

> [!TIP]
> `pascal(7)` ([try it](/math#pascal%287%29)) shows a row, and `expand((a + b)^4)` ([try it](/math#expand%28%28a%20%2B%20b%29%5E4%29)) multiplies out.

## Practice

1. Row 7 is 1, 7, 21, 35, 35, 21, 7, 1. What's $`\binom{8}{3}`$, without a new calculation?
2. What's the sum of all numbers in row 9?
3. How many subsets with an odd number of members does a set with 6 members have?
4. $`\binom{2}{2} + \binom{3}{2} + \binom{4}{2} + \binom{5}{2}`$
5. Which number stands in front of $`a^3 b^2`$ in $`(a + b)^5`$?
6. Which number stands in front of $`x^2`$ in $`(x + 2)^4`$?
7. $`1 - 6 + 15 - 20 + 15 - 6 + 1`$
8. $`\binom{n}{2} = 28`$. What's $`n`$?
9. $`\binom{20}{7} + \binom{20}{8}`$ is one number of the triangle. Which one?

:::solution Answers
1. $`56`$, because $`21 + 35 = 56`$.
2. $`512`$, because $`2^9 = 512`$.
3. $`32`$, half of the 64.
4. $`20`$, which is $`\binom{6}{3}`$.
5. $`10`$
6. $`24`$, because $`\binom{4}{2} \cdot 2^2 = 6 \cdot 4`$.
7. $`0`$
8. $`8`$, because $`\frac{8 \cdot 7}{2} = 28`$.
9. $`\binom{21}{8}`$
:::

## Self-check

> [!CHECK]
> - Which two kinds of teams stand behind Pascal's rule?
> - Why does a row add up to a power of 2?
> - What do the brackets in $`(a + b)^n`$ have to do with choosing?

## Checkpoint

You've proved formulas by telling a story about teams. That's a method of its own, and [DM38](/tracks/discrete-math/dm38-count-it-twice) is about it.
