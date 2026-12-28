---
title: "DM12: Case by case"
group: "Unit 1: Logic and proofs"
summary: Split a statement into a few cases that cover everything, and prove each one alone.
---
## What you'll learn

- how to split a proof into cases
- how to check that no case is missing
- how to decide whether to prove a claim or to break it

## Two cases

**For every whole number $`n`$, $`n^2 + n`$ is even.**

$`n`$ is even or odd, and there's nothing else. So look at both:

> **Case 1:** $`n = 2k`$. Then $`n^2 + n = 4k^2 + 2k = 2(2k^2 + k)`$.
>
> **Case 2:** $`n = 2k + 1`$. Then $`n^2 + n = 4k^2 + 6k + 2 = 2(2k^2 + 3k + 1)`$.
>
> Both are even. ∎

This is a **proof by cases**. There are two rules: each case has to be proved, and together **they have to cover everything**.

Often there's more than one way. $`n^2 + n = n(n + 1)`$ is a product of two neighbors. One of them is even, so the product is even. If a proof has many cases, look for an idea that needs fewer.

## Rests make good cases

When you divide by 3, the rest is 0, 1 or 2. So every whole number is $`3k`$, $`3k + 1`$ or $`3k + 2`$. What rests can a square have?

| $`n`$ | $`n^2`$ | Rest after dividing by 3 |
|---|---|---|
| $`3k`$ | $`9k^2 = 3 \cdot 3k^2`$ | 0 |
| $`3k + 1`$ | $`9k^2 + 6k + 1 = 3(3k^2 + 2k) + 1`$ | 1 |
| $`3k + 2`$ | $`9k^2 + 12k + 4 = 3(3k^2 + 4k + 1) + 1`$ | 1 |

A square never leaves the rest 2. So without any calculation, you know that 1,000,001 isn't a square: the sum of its digits is 2, so it leaves the rest 2.

Three cases said something about infinitely many numbers. You'll do a lot more with rests in Unit 5.

## Above and below zero

The absolute value is made of two cases:

```math
|x| = \begin{cases} x & \text{if } x \ge 0 \\ -x & \text{if } x < 0 \end{cases}
```

So a proof about it has cases, too. **For all real numbers, $`|x + y| \le |x| + |y|`$.**

> $`x \le |x|`$ and $`y \le |y|`$, so $`x + y \le |x| + |y|`$. In the same way, $`-(x + y) \le |x| + |y|`$. And $`|x + y|`$ is one of these two, $`x + y`$ or $`-(x + y)`$. ∎

```graph
alt: Sliders for x and y. An arrow from 0 to x and an arrow from there to x + y on a number line.
title: With different signs, you walk back
number line: -10..10
y: -1..2
slider a = 5 (-5..5 step 1)
slider b = -3 (-5..5 step 1)
vector (0, 0.5) (a, 0.5) "x"
vector (a, 1.1) (a + b, 1.1) "y"
point (a + b, 0)
show "|x + y|" = abs(a + b)
show "|x| + |y|" = abs(a) + abs(b)
```

## A thousand cases

In 1976, two mathematicians proved that every map can be colored with four colors, so that neighbors never have the same one. They split it into nearly 2000 cases, and a computer checked them all. It was the first famous proof that nobody can read from beginning to end. Many people didn't like that at all.

## Prove it or break it?

You're given a claim, and nobody tells you whether it's true. Play first:

1. Try small numbers, and then strange ones: 0, 1, negative numbers, fractions, very large ones.
2. If one of them breaks the claim, you're done. Write down the counterexample.
3. If none does, ask yourself **why** it always works. The answer is your proof.

Take "If $`a \mid bc`$, then $`a \mid b`$ or $`a \mid c`$". For 3, 6 and 5 it's fine. But $`6 \mid 4 \cdot 9`$, and 6 divides neither 4 nor 9. Broken. And where does it break? Only if $`a`$ isn't prime, so that its factors can be shared. You found something better than the claim you started with.

> [!PITFALL]
> "$`x > 0`$ or $`x < 0`$" isn't everything. The forgotten case is nearly always 0, or the one where two things are equal.

> [!TIP]
> `forall(mod(n^2, 3) != 2, n, 0, 50)` ([try it](/math#forall%28mod%28n%5E2%2C%203%29%20%21%3D%202%2C%20n%2C%200%2C%2050%29)) looks for a counterexample. Division has a letter in the tools, too: `mod(1000001, 3)` ([try it](/math#mod%281000001%2C%203%29)).

## Practice

Which cases would you take?

1. A proof about the last digit of $`n^2`$.
2. A proof about $`|x - 3|`$.
3. A proof about whether $`n`$ is a multiple of 4.

Which rests are possible?

4. $`n^2`$ divided by 4
5. $`n^2`$ divided by 5

True or false? Give a reason or a counterexample.

6. $`|x - y| = |x| - |y|`$ for all real numbers.
7. $`n(n + 1)(n + 2)`$ is a multiple of 3 for all whole numbers.
8. The sum of two prime numbers is always even.
9. If $`x^2 = y^2`$, then $`x = y`$.

:::solution Answers
1. Ten cases, one for each last digit of $`n`$.
2. $`x \ge 3`$ and $`x < 3`$.
3. $`4k`$, $`4k + 1`$, $`4k + 2`$ and $`4k + 3`$.
4. $`0`$ and $`1`$
5. $`0`$, $`1`$ and $`4`$
6. False. For 1 and 2, it's 1 on the left and $`-1`$ on the right.
7. True. One of three numbers in a row is a multiple of 3.
8. False. $`2 + 3 = 5`$.
9. False. $`2`$ and $`-2`$ have the same square.
:::

## Self-check

> [!CHECK]
> - Which two rules does a proof by cases have?
> - Why are three cases enough for all squares and the number 3?
> - Which numbers should you try first if you want to break a claim?

## Checkpoint

Cases work if there are only a few. For infinitely many numbers in a row, there's a wonderful machine: [DM13](/tracks/discrete-math/dm13-dominoes).
