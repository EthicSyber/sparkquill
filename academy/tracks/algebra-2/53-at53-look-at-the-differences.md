---
title: "AT53: Look at the differences"
group: "Unit 5: Sequences and series"
summary: When the steps change, look at the steps of the steps. If those are all the same, the rule is a quadratic.
---
## What you'll learn

- how to find a quadratic rule from a row of numbers
- why the second differences tell you $`a`$
- what to do when they aren't the same either

## The steps of the steps

$`3, 8, 15, 24, 35`$ is neither arithmetic nor geometric. But look at the differences:

| Place | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Terms | 3 | 8 | 15 | 24 | 35 |
| First differences | 5 | 7 | 9 | 11 | |
| Second differences | 2 | 2 | 2 | | |

The **first differences** grow by the same number every time. So the **second differences** are all the same.

> **If the second differences are all the same number, the rule is $`a_n = a n^2 + b n + c`$, and $`a`$ is half of that number.**

Why half? Take one step in $`n^2`$: from $`n^2`$ to $`(n+1)^2`$ it's $`2n + 1`$. At the next place, that step is 2 larger. So $`n^2`$ has the second difference 2, and $`a n^2`$ has $`2a`$.

## Find the whole rule

*Find the rule of 3, 8, 15, 24, 35.* The second difference is 2, so $`a = 1`$. Take $`n^2`$ away from every term, and see what's left:

| Place | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Term | 3 | 8 | 15 | 24 | 35 |
| $`n^2`$ | 1 | 4 | 9 | 16 | 25 |
| What's left | 2 | 4 | 6 | 8 | 10 |

What's left is arithmetic: $`2n`$. So the rule is

```math
a_n = n^2 + 2n
```

Test it at a place you haven't used: $`6^2 + 2 \cdot 6 = 48`$. And the sequence goes on with a step of $`11 + 2 = 13`$, which gives $`35 + 13 = 48`$. It fits.

## One with a fraction

*The triangular numbers: 1, 3, 6, 10, 15.* First differences 2, 3, 4, 5, second differences 1, 1, 1. So $`a = \frac{1}{2}`$.

Take $`\frac{1}{2} n^2`$ away: $`\frac{1}{2}, 1, \frac{3}{2}, 2, \frac{5}{2}`$ are left, which is $`\frac{1}{2} n`$.

```math
a_n = \frac{1}{2} n^2 + \frac{1}{2} n = \frac{n(n+1)}{2}
```

In [AT50](/tracks/algebra-2/at50-from-one-to-the-next), you needed all the terms before the 100th. Now it's $`\frac{100 \cdot 101}{2} = 5050`$.

## And if they aren't the same?

Go on to the third differences. If those are the same, the rule has $`n^3`$ in it. For $`1, 8, 27, 64, 125`$, the third differences are 6. In general, a polynomial of degree $`k`$ takes $`k`$ rounds, and then the differences are $`k!`$ times the number in front of $`n^k`$. The mark $`!`$ is read "factorial": $`3! = 3 \cdot 2 \cdot 1 = 6`$.

For $`2, 4, 8, 16`$, the differences are $`2, 4, 8`$: the same sequence again. No number of rounds makes them equal, because an exponential function isn't a polynomial.

> [!PITFALL]
> You can always draw a parabola through three points. So three terms prove nothing: their second difference is only one number, and one number is always "the same". Look at four terms at the very least, better five.

## Practice

1. What's the second difference of 5, 11, 21, 35, 53?
2. Find the rule of 2, 5, 10, 17, 26.
3. Find the rule of 2, 6, 12, 20, 30.
4. Find the rule of 5, 11, 21, 35, 53.
5. Find the rule of 0, 1, 3, 6, 10.
6. Find the rule of 9, 6, 1, -6, -15.
7. What's the next term of 4, 7, 12, 19, 28?
8. What's the third difference of 2, 9, 28, 65, 126?
9. Find the rule of 2, 9, 28, 65, 126.
10. In a group of $`n`$ people everybody shakes hands with everybody once. For 2, 3, 4, 5 people that's 1, 3, 6, 10 handshakes. How many are there for 20 people?

:::solution Answers
1. $`4`$
2. $`a_n = n^2 + 1`$
3. $`a_n = n^2 + n`$
4. $`a_n = 2n^2 + 3`$
5. $`a_n = \frac{1}{2} n^2 - \frac{1}{2} n`$
6. $`a_n = 10 - n^2`$
7. $`39`$
8. $`6`$
9. $`a_n = n^3 + 1`$
10. $`190`$, because $`\frac{20 \cdot 19}{2} = 190`$.
:::

## Self-check

> [!CHECK]
> - Why does $`n^2`$ have the second difference 2?
> - What's left after you take $`a n^2`$ away?
> - Which sequences never get equal differences?
