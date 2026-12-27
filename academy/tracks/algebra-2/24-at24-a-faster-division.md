---
title: "AT24: A faster division"
group: "Unit 3: Polynomials, fractions and roots"
summary: Dividing by x - a takes one line of numbers. Multiply, add, multiply, add.
---
## What you'll learn

- how to divide by $`x - a`$ without writing any powers
- how the same line gives you the value at $`a`$

## Only the numbers

In a long division, you write the same powers again and again, although only the coefficients matter. So leave the powers out. This is called **synthetic division**.

*Divide $`2x^3 - 5x^2 + x + 7`$ by $`x - 2`$.* Write the 2 on the left, and the coefficients in a row:

```text
2 |  2   -5    1    7
  |       4   -2   -2
  -------------------
     2   -1   -1    5
```

1. Bring the first number down: 2.
2. **Multiply** it by the 2 on the left, and write the result under the next number: 4.
3. **Add** the column: $`-5 + 4 = -1`$.
4. Go on in the same way: multiply, add, multiply, add.

The last number is the remainder. The others are the coefficients of the quotient, which starts one degree lower:

```math
2x^3 - 5x^2 + x + 7 = (x - 2)(2x^2 - x - 1) + 5
```

> [!PITFALL]
> A missing power needs a 0. And for $`x + 3`$, write **-3** on the left, because it's the zero that goes there.

*Divide $`x^3 - 7x + 6`$ by $`x + 3`$.* There's no $`x^2`$, so there's a 0:

```text
-3 |  1    0   -7    6
   |      -3    9   -6
   -------------------
      1   -3    2    0
```

Nothing is left, so $`x^3 - 7x + 6 = (x + 3)(x^2 - 3x + 2)`$.

## Why does it work?

The remainder is the value at 2, as you know from the remainder theorem in [AL46](/tracks/algebra/al46-long-division). Now write the polynomial in a different way. Take out $`x`$ again and again:

```math
2x^3 - 5x^2 + x + 7 = ((2x - 5)x + 1)x + 7
```

Put in 2 and calculate from the inside: 2, times 2 minus 5 is -1, times 2 plus 1 is -1, times 2 plus 7 is 5. These are exactly the numbers in the bottom row. So the last one is the value at 2.

And the quotient? Multiply it back. In $`(x - 2)(2x^2 - x - 1)`$, the coefficient of $`x^2`$ is $`-1 - 2 \cdot 2 = -5`$. So -1 has to be $`-5 + 2 \cdot 2`$, and that's the rule: the number above, plus 2 times the number before.

> [!TIP]
> It's also the fastest way to work out a value. You never need a power, only one multiplication and one addition for each degree. Computers do it like that, too. It's called **Horner's method**.

> [!NOTE]
> It only works for divisors of the form $`x - a`$. For $`x^2 + 1`$, you still need the long division.

## Practice

1. Divide $`x^2 + 5x + 6`$ by $`x + 2`$.
2. Divide $`x^3 - 4x^2 + x + 6`$ by $`x - 2`$.
3. Divide $`x^3 + 2x - 3`$ by $`x - 1`$.
4. Divide $`2x^3 + 3x^2 - 4`$ by $`x + 2`$.
5. Divide $`x^4 - 1`$ by $`x - 1`$.
6. What is $`x^3 - 6x^2 + 2x + 5`$ for $`x = 5`$?
7. What is $`2x^4 - 3x^3 + x - 8`$ for $`x = 2`$?
8. Is $`x + 3`$ a factor of $`x^3 + 27`$?
9. For which $`k`$ is $`x - 2`$ a factor of $`x^3 - 3x^2 + kx - 4`$?
10. What's the remainder when you divide $`x^{100} - 1`$ by $`x + 1`$?

:::solution Answers
1. $`x + 3`$
2. $`x^2 - 2x - 3`$
3. $`x^2 + x + 3`$
4. $`2x^2 - x + 2`$, and the remainder is $`-8`$.
5. $`x^3 + x^2 + x + 1`$. There are three zeros in the first row.
6. $`-10`$. The bottom row is 1, -1, -3, -10.
7. $`2`$. The bottom row is 2, 1, 2, 5, 2.
8. Yes. The bottom row is 1, -3, 9, 0.
9. $`k = 4`$. The remainder is $`2k - 8`$, and it has to be 0.
10. $`0`$. It's the value at -1, and $`(-1)^{100} = 1`$.
:::

## Self-check

> [!CHECK]
> - What do you write on the left when you divide by $`x + 5`$?
> - Where in the bottom row do you find the remainder?
> - Which two things does one synthetic division tell you?

## Checkpoint

A division is one line now. So you can afford to try a few numbers, until every zero is found: [AT25](/tracks/algebra-2/at25-find-them-all).
