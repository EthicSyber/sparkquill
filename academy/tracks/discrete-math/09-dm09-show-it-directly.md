---
title: "DM9: Show it directly"
group: "Unit 1: Logic and proofs"
summary: Start with what you know, write it as a formula, and calculate until the goal stands there.
---
## What you'll learn

- how to write a direct proof
- how to turn words such as "even" into formulas
- how a proof looks on paper

## An observation

$`3 + 5 = 8`$, $`7 + 9 = 16`$, $`11 + 1 = 12`$. It seems that the sum of two odd numbers is always even. Is it, for all of them? You can't try them all. You need a reason that doesn't depend on the numbers.

```graph
alt: Two rows of unit squares in pairs. Each of the two odd numbers has one square left over, and the two leftover squares make a pair.
title: Two leftovers make a pair
grid: none
x: -1..13
y: -1..3
polygon (0, 0) (4, 0) (4, 2) (0, 2)
polygon (4, 0) (5, 0) (5, 1) (4, 1)
polygon (7, 0) (12, 0) (12, 2) (7, 2)
polygon (6, 1) (7, 1) (7, 2) (6, 2)
segment (0, 1) (4, 1)
segment (7, 1) (12, 1)
segment (1, 0) (1, 2)
segment (2, 0) (2, 2)
segment (3, 0) (3, 2)
segment (8, 0) (8, 2)
segment (9, 0) (9, 2)
segment (10, 0) (10, 2)
segment (11, 0) (11, 2)
text (2.5, -0.5) "9"
text (9.5, -0.5) "11"
```

Both numbers are pairs with one square left over. Push them together, and the two leftovers make a pair.

## From words to formulas

The picture is an idea. To make it a proof, say exactly what the words mean:

> **A whole number is even if it is $`2k`$ for some whole number $`k`$, and odd if it is $`2k + 1`$.**

Now the proof:

> Let $`a`$ and $`b`$ be odd. Then there are whole numbers $`m`$ and $`n`$ with $`a = 2m + 1`$ and $`b = 2n + 1`$. So
>
> $`a + b = 2m + 1 + 2n + 1 = 2(m + n + 1)`$.
>
> That's 2 times a whole number, so $`a + b`$ is even. ∎

The little square at the end says "done". Look at how it's built:

1. **Start** with what is given: "Let $`a`$ and $`b`$ be odd."
2. **Translate** it into a formula.
3. **Calculate** towards the goal. You know what it has to look like: 2 times something.
4. **Translate back**: "so it's even".

This is a **direct proof** of $`p \to q`$. You assume $`p`$, and you go step by step until you reach $`q`$.

## Two letters, please

Why $`m`$ and $`n`$, and not $`k`$ both times? With $`a = 2k + 1`$ and $`b = 2k + 1`$, both numbers would be the same. You'd have proved it only for $`3 + 3`$ and $`5 + 5`$, and not for $`3 + 5`$. Things that can be different need different letters.

## Another one

**If $`a`$ divides $`b`$ and $`a`$ divides $`c`$, then $`a`$ divides $`b + c`$.**

"$`a`$ divides $`b`$" is written $`a \mid b`$. It means that $`b = ak`$ for some whole number $`k`$, so $`3 \mid 12`$, because $`12 = 3 \cdot 4`$.

> Let $`a \mid b`$ and $`a \mid c`$. Then $`b = am`$ and $`c = an`$ with whole numbers $`m`$ and $`n`$. So $`b + c = am + an = a(m + n)`$, and that's $`a`$ times a whole number. ∎

It's nearly the same proof. Many proofs are: translate, calculate, translate back.

## Write forwards, think backwards

You'd like to prove that $`\frac{a + b}{2} \ge \sqrt{ab}`$ for all numbers $`a, b \ge 0`$. Where do you start? Play with the goal first. Multiply by 2 and square it: $`(a + b)^2 \ge 4ab`$. That's $`a^2 - 2ab + b^2 \ge 0`$, so $`(a - b)^2 \ge 0`$. And this is always true!

That was only the search. Write the proof in the other direction, from the truth to the goal:

> $`(a - b)^2 \ge 0`$. Add $`4ab`$ on both sides: $`(a + b)^2 \ge 4ab`$. Both sides are at least 0, so you may take the root: $`a + b \ge 2\sqrt{ab}`$. Divide by 2. ∎

> [!PITFALL]
> Never start a proof with what you want to show. From $`1 = -1`$ you get $`1 = 1`$ by squaring, and that's true, but it doesn't prove the first line.

> [!TIP]
> Try a few numbers before you prove anything: `forall(mod(n^2 - n, 2) = 0, n, -20, 20)` ([try it](/math#forall%28mod%28n%5E2%20-%20n%2C%202%29%20%3D%200%2C%20n%2C%20-20%2C%2020%29)). If one fails, you save yourself the work.

## Practice

$`k`$, $`m`$ and $`n`$ are whole numbers. Even or odd?

1. $`2(3k + 5)`$
2. $`4k + 3`$
3. $`2m + 2n + 1`$

Finish the formula.

4. An odd number squared: $`(2k + 1)^2 = 2 \cdot (\ldots) + 1`$. What's in the brackets?
5. An even number times any number: $`2k \cdot n = 2 \cdot (\ldots)`$. What's in the brackets?
6. Three whole numbers in a row: $`n + (n + 1) + (n + 2) = 3 \cdot (\ldots)`$. What's in the brackets?

And in general:

7. What does question 6 prove?
8. How do you write "$`n`$ leaves the rest 2 when you divide it by 5"?
9. Somebody proves "odd times odd is odd" with $`(2k + 1)(2k + 1)`$. What's wrong?

:::solution Answers
1. Even.
2. Odd, because it's $`2(2k + 1) + 1`$.
3. Odd.
4. $`2k^2 + 2k`$
5. $`kn`$
6. $`n + 1`$
7. The sum of three whole numbers in a row is always a multiple of 3. It's three times the middle one.
8. $`n = 5k + 2`$ for some whole number $`k`$.
9. Both numbers are the same. It only proves that the square of an odd number is odd.
:::

## Self-check

> [!CHECK]
> - What are the four parts of a direct proof?
> - Why do two odd numbers need two letters?
> - What does $`a \mid b`$ mean as a formula?

## Checkpoint

Sometimes the direct way is blocked. Then walk around the house and try the back door: [DM10](/tracks/discrete-math/dm10-from-the-other-side).
