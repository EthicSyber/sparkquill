---
title: "AL38: What a polynomial is"
group: "Unit 5: Polynomials"
summary: Numbers times powers, added up. You've written numbers that way all your life.
---
## What you'll learn

- what counts as a polynomial, and what doesn't
- what its degree and its coefficients say
- why 347 is a polynomial in disguise

## You already know one

What does 347 mean? Three hundreds, four tens and seven ones:

```math
347 = 3 \cdot 10^2 + 4 \cdot 10 + 7
```

Put $`x`$ where the 10 is, and you have a **polynomial**:

```math
3x^2 + 4x + 7
```

A polynomial is a sum of **terms**, and each term is a number times a whole power of the letter. The 7 fits in too: it's $`7 \cdot x^0`$. A minus sign is fine, because $`x^2 - 5x`$ is $`x^2 + (-5x)`$.

So everything you're about to learn, you have done with digits before. It's even easier here, because nothing is ever carried.

## The names of the parts

Take $`4x^3 - x + 6`$.

| Name | What it is | Here |
|---|---|---|
| term | one part of the sum | $`4x^3`$, $`-x`$ and $`6`$ |
| coefficient | the number in front of a power | 4, then -1 |
| constant | the term without a letter | 6 |
| degree | the highest exponent | 3 |
| leading coefficient | the number in front of the highest power | 4 |

A coefficient takes its sign along. And a letter without a number has the coefficient 1, or -1 after a minus sign.

What about $`x^2`$? It isn't there, so its coefficient is **0**: $`4x^3 + 0x^2 - x + 6`$. That's the same 0 as in 4096, where it keeps a place free. You'll need it for dividing.

## The highest power first

$`5x - 2 + x^2`$ is easier to read as $`x^2 + 5x - 2`$. That's the **standard form**: like terms collected, and the exponents going down.

```math
\begin{aligned}
3 - 2x + 5x^2 + 6x &= 5x^2 - 2x + 6x + 3 \\
&= 5x^2 + 4x + 3
\end{aligned}
```

> [!PITFALL]
> The degree is the highest exponent, not the first one you see. $`7x - x^4`$ has the degree 4, and its leading coefficient is -1.

## Names by degree and by length

| Degree | Name | Example |
|---|---|---|
| 0 | constant | $`8`$ |
| 1 | linear | $`2x - 3`$ |
| 2 | quadratic | $`x^2 - 5x + 6`$ |
| 3 | cubic | $`x^3 - 4x`$ |

One term alone is a **monomial**, two make a **binomial**, three a **trinomial**. After that people just say polynomial.

With several letters, the degree of a term is the sum of its exponents. $`x^2 y`$ has the degree 3.

## What isn't a polynomial

Only whole exponents from 0 up are allowed. So these are none:

- $`\frac{1}{x}`$, because that's $`x^{-1}`$
- $`\sqrt{x}`$, because that's $`x^{\frac{1}{2}}`$
- $`2^x`$, because the letter is the exponent

$`\frac{x^2}{3}`$ is one. The number in front is $`\frac{1}{3}`$, and coefficients may be any numbers.

Why draw the line there? You can work out a polynomial for **any** number, with nothing but multiplying and adding. There's no zero to divide by, and no root of a negative number.

## Put a number in

For $`x = -2`$:

```math
\begin{aligned}
x^3 - 3x^2 + 4 &= (-2)^3 - 3 \cdot (-2)^2 + 4 \\
&= -8 - 12 + 4 \\
&= -16
\end{aligned}
```

First the powers, then the products, then the sum. And negative numbers go in parentheses.

> [!TIP]
> To find the sum of the coefficients, put in 1. Every power of 1 is 1, so only the coefficients are left. You'll use that to check long calculations.

## Practice

Write 1 to 3 in standard form.

1. $`4 + x^2 - 3x`$
2. $`2x - x^3 + 5x + 1`$
3. $`6 - x + 2x^2 - 6 + 3x`$
4. What is the degree of $`5x^2 - x^7 + 3`$?
5. What is the degree of $`3x^2 y^2 + x^3`$?
6. What is $`x^2 - 5x + 6`$ for $`x = 4`$?
7. What is $`2x^3 + x^2 - 1`$ for $`x = -1`$?
8. Is $`\frac{4}{x} + x`$ a polynomial?
9. Which polynomial gives the number 5,083 when you put in 10?

:::solution Answers
1. $`x^2 - 3x + 4`$
2. $`-x^3 + 7x + 1`$
3. $`2x^2 + 2x`$. The 6 cancels out.
4. $`7`$. The order doesn't matter.
5. $`4`$. In the first term the exponents add up to 4.
6. $`2`$, from $`16 - 20 + 6`$.
7. $`-2`$, from $`-2 + 1 - 1`$.
8. No. In the first term the letter is below the line.
9. $`5x^3 + 8x + 3`$. The 0 is the missing square.
:::

## Self-check

> [!CHECK]
> - What's the coefficient of $`x^2`$ in $`x^3 - x`$?
> - Which exponents may a polynomial have?
> - What do you get when you put in 1?

## Checkpoint

You can name the parts of a polynomial and put it in order. Next: [AL39](/tracks/algebra/al39-add-and-subtract-polynomials), where you add them like numbers, but without carrying.
