---
title: "AT62: The whole of algebra 2"
group: "Unit 5: Sequences and series"
summary: Five units on one page, a set of mixed problems, and where the road goes from here.
---
## What you'll learn

- how the five units fit together
- how to tell which tool a problem needs
- what comes after algebra 2

## One idea in five units

Unit 1 gave you the word **function**. Every unit after it was about one more family of functions, and you asked the same questions each time: what may go in, what can come out, where are the zeros, what does the graph do far out, and how do I get back?

| Family | Rule | How it changes | How you get back |
|---|---|---|---|
| linear | $`y = mx + b`$ | the same step | subtract, divide |
| quadratic | $`y = ax^2 + bx + c`$ | the steps of the steps are the same | square root, two answers |
| rational | $`y = \frac{p(x)}{q(x)}`$ | breaks where $`q(x) = 0`$ | multiply by the bottom, then test |
| root | $`y = \sqrt{x}`$ | slower and slower | square, then test |
| exponential | $`y = a \cdot b^x`$ | the same factor | logarithm |
| logarithm | $`y = \log_b x`$ | each factor gives the same step | raise the base |

Sequences are the same families again, at whole places only: arithmetic ones are linear, geometric ones are exponential.

## Which tool does it need?

| You see | Think of | Lesson |
|---|---|---|
| "for every", "depends on" | a function | [AT12](/tracks/algebra-2/at12-a-function-for-a-question) |
| a square root of a negative number | $`i`$ | [AT13](/tracks/algebra-2/at13-a-root-for-minus-one) |
| a polynomial of degree 3 or more | try the divisors of the last number, then divide | [AT25](/tracks/algebra-2/at25-find-them-all) |
| $`x`$ below a fraction bar | domain first, multiply, test at the end | [AT30](/tracks/algebra-2/at30-x-below-the-line) |
| $`x`$ under a root | get the root alone, square, test at the end | [AT35](/tracks/algebra-2/at35-equations-with-roots) |
| $`x`$ in an exponent | the power alone, then a logarithm | [AT45](/tracks/algebra-2/at45-solve-for-the-exponent) |
| $`x`$ in a logarithm | put them together, raise the base, test | [AT46](/tracks/algebra-2/at46-equations-with-logarithms) |
| the same step again and again | arithmetic: first plus last | [AT55](/tracks/algebra-2/at55-first-plus-last) |
| the same factor again and again | geometric: 1 minus $`r^n`$ over 1 minus $`r`$ | [AT56](/tracks/algebra-2/at56-add-up-the-factors) |
| "for every $`n`$" | induction | [AT61](/tracks/algebra-2/at61-true-for-every-n) |

## This unit on one page

| You want | Do this |
|---|---|
| the $`n`$-th term, same step | $`a_1 + (n-1) \cdot d`$ |
| the $`n`$-th term, same factor | $`a_1 \cdot r^{n-1}`$ |
| the rule, when the second differences are $`c`$ | start with $`\frac{c}{2} \cdot n^2`$ |
| an arithmetic sum | $`\frac{n}{2} \cdot (a_1 + a_n)`$ |
| a geometric sum | $`a_1 \cdot \frac{1 - r^n}{1 - r}`$ |
| a geometric sum without end | $`\frac{a_1}{1 - r}`$, only for $`-1 < r < 1`$ |
| $`(a + b)^n`$ | row $`n`$ of Pascal's triangle |

## Practice

One or two from each unit. Take your time, and look back when you're stuck.

1. $`f(x) = x^2 - 3x`$. What is $`f(-2)`$?
2. What's the inverse of $`f(x) = \frac{x + 5}{2}`$?
3. Multiply out $`(3 + 2i)(1 - 4i)`$.
4. Solve $`x^2 - 2x + 10 = 0`$ with complex numbers.
5. Solve $`x^3 - 7x + 6 = 0`$.
6. Solve $`\frac{6}{x} = x - 1`$.
7. Solve $`\sqrt{x + 6} = x`$.
8. Solve $`3 \cdot 2^x = 96`$.
9. Solve $`\log_2 x + \log_2 (x - 2) = 3`$.
10. $`a_1 = 6`$, $`d = 7`$. What's the sum of the first 20 terms?
11. Work out $`\sum_{k=1}^{\infty} 5 \cdot \left(\frac{1}{6}\right)^k`$.
12. Multiply out $`(x - 1)^5`$.

:::solution Answers
1. $`10`$
2. $`f^{-1}(x) = 2x - 5`$
3. $`11 - 10i`$
4. $`x = 1 - 3i \text{ or } x = 1 + 3i`$
5. $`x = -3 \text{ or } x = 1 \text{ or } x = 2`$
6. $`x = -2 \text{ or } x = 3`$
7. $`x = 3`$. Squaring also gives -2, but $`\sqrt{4}`$ isn't -2.
8. $`x = 5`$
9. $`x = 4`$. The other solution of the quadratic is -2, and it has no logarithm.
10. $`1450`$, because the last term is 139, and $`\frac{20}{2} \cdot (6 + 139) = 1450`$.
11. $`1`$
12. $`x^5 - 5x^4 + 10x^3 - 10x^2 + 5x - 1`$
:::

## Self-check

> [!CHECK]
> - Which equations need a test at the end, and why?
> - Which two families of functions undo each other?
> - Which family does a geometric sequence belong to?

## Checkpoint

You've finished algebra 2. Play the [Sequences and series](/decks/sequences-and-series) deck, where you type the answers, [Endless sequences](/decks/generate:sequences) for new numbers on every run, and the [Algebra 2 quiz](/decks/algebra-2-quiz) across all five units.

You've also touched the door of calculus twice: the average rate of change over a tiny step ([AT8](/tracks/algebra-2/at08-how-fast-it-changes)), and the limit of a sequence ([AT57](/tracks/algebra-2/at57-where-is-it-going)). Put the two together, and you get the slope of a curve at a single point. Before that, one family of functions is still missing: the ones that repeat, as waves do. Those are the functions of trigonometry.
