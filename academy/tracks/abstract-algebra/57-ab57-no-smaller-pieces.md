---
title: "AB57: No smaller pieces"
group: "Unit 4: Rings and polynomials"
summary: Some polynomials can't be factored any further. Over a clock, you can list them all, like the first prime numbers.
---
## What you'll learn

- what an irreducible polynomial is
- how to test small degrees by looking for zeros
- how many there are

## The primes among the polynomials

> [!NOTE]
> A polynomial $`f`$ over a field, of degree 1 or more, is **irreducible** if it isn't a product of two polynomials of smaller degree.

It depends on the field. $`x^2 + 1`$ is irreducible over $`\mathbb{R}`$. Over $`\mathbb{C}`$, it's $`(x + i)(x - i)`$, and over $`Z_5`$, it's $`(x + 2)(x + 3)`$.

Degree 1 is always irreducible. For the degrees 2 and 3, there's a simple test:

> [!NOTE]
> A polynomial of degree 2 or 3 over a field is irreducible exactly if it has no zero in the field.

> **Why?** If it splits, one of the two factors has the degree 1, because 3 is $`1 + 2`$ and 2 is $`1 + 1`$. And $`ax + b`$ has the zero $`-\frac{b}{a}`$. The other way around, a zero gives a factor $`x - a`$. ∎

So over $`Z_2`$, you only try 0 and 1. $`x^3 + x + 1`$ has the values 1 and 1. Irreducible!

## A sieve

As with the prime numbers in [DM69](/tracks/discrete-math/dm69-the-sieve), list the polynomials over $`Z_2`$ and cross out all products:

| Degree | Irreducible over $`Z_2`$ |
|---|---|
| 1 | $`x`$, $`x + 1`$ |
| 2 | $`x^2 + x + 1`$ |
| 3 | $`x^3 + x + 1`$, $`x^3 + x^2 + 1`$ |
| 4 | $`x^4 + x + 1`$, $`x^4 + x^3 + 1`$, $`x^4 + x^3 + x^2 + x + 1`$ |

For the degree 4, no zeros aren't enough. $`x^4 + x^2 + 1`$ has none over $`Z_2`$, but it's $`(x^2 + x + 1)^2`$. So also try the irreducible ones of degree 2.

## Count them

How many monic polynomials of degree 2 are irreducible over $`Z_p`$? There are $`p^2`$ in all. The others are products $`(x - a)(x - b)`$: $`p`$ with $`a = b`$, and $`\frac{p(p - 1)}{2}`$ with different ones. So

```math
p^2 - p - \frac{p(p - 1)}{2} = \frac{p^2 - p}{2}
```

are left. For $`p = 3`$, that's 3: $`x^2 + 1`$, $`x^2 + x + 2`$ and $`x^2 + 2x + 2`$.

The next unit shows the pattern for all degrees. There are irreducible polynomials of every degree over every $`Z_p`$, and among all monic ones of degree $`n`$, about one in $`n`$ is irreducible.

> [!PITFALL]
> "No zeros" means irreducible only for the degrees 2 and 3. From 4 on, two factors without zeros can hide in there.

> [!TIP]
> `irreducibles(Z_2, 4)` ([try it](/math#irreducibles%28Z_2%2C%204%29)) lists them, `factormod(x^4 + x^2 + 1, Z_2)` ([try it](/math#factormod%28x%5E4%20%2B%20x%5E2%20%2B%201%2C%20Z_2%29)) takes one apart, and `irreducible(x^3 + x + 1, Z_2)` ([try it](/math#irreducible%28x%5E3%20%2B%20x%20%2B%201%2C%20Z_2%29)) gives a reason.

## Practice

Is it irreducible?

1. $`x^2 + x + 1`$ over $`Z_2`$
2. $`x^2 + x + 1`$ over $`Z_3`$
3. $`x^2 + 2`$ over $`Z_5`$
4. $`x^3 + 2`$ over $`Z_7`$
5. $`x^3 + x + 1`$ over $`Z_3`$

And now:

6. How many monic irreducible polynomials of degree 2 are there over $`Z_5`$?
7. Factor $`x^3 + 1`$ over $`Z_2`$. What's the factor of degree 2?
8. For how many of the numbers $`c`$ from 0 to 6 is $`x^2 + c`$ irreducible over $`Z_7`$?
9. Into how many irreducible factors does $`x^4 + 1`$ split over $`Z_2`$, with repetition?

:::solution Answers
1. Yes. The values at 0 and 1 are both 1.
2. No. 1 is a zero: $`1 + 1 + 1 = 3`$.
3. Yes. The squares on $`Z_5`$ are 0, 1 and 4, and none is $`-2 = 3`$.
4. Yes. The cubes on $`Z_7`$ are 0, 1 and 6, and none is $`-2 = 5`$.
5. No. 1 is a zero: $`1 + 1 + 1 = 3`$.
6. $`10`$. $`\frac{25 - 5}{2} = 10`$.
7. $`x^2 + x + 1`$. $`(x + 1)(x^2 + x + 1) = x^3 + 1`$, because $`2x^2`$ and $`2x`$ are 0.
8. $`3`$. $`-c`$ must not be a square. The squares are 0, 1, 2 and 4, so 3 numbers are left.
9. $`4`$. It's $`(x + 1)^4`$.
:::

## Self-check

> [!CHECK]
> - Why does the test with zeros work for the degree 3, but not for 4?
> - Can a polynomial be irreducible over one field and split over another?
> - How do you find all irreducible polynomials of a small degree?
