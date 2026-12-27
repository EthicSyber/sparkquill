---
title: "AT22: Count the zeros"
group: "Unit 3: Polynomials, fractions and roots"
summary: A polynomial of degree n has exactly n zeros. You only have to count the right way.
---
## What you'll learn

- why a polynomial of degree $`n`$ has $`n`$ zeros
- what it means that a zero counts twice
- what the count says about graphs

## One zero, one factor, and again

You know two facts:

- Every polynomial that isn't just a number has a zero in the complex numbers ([AT21](/tracks/algebra-2/at21-zeros-in-pairs)).
- If $`a`$ is a zero, you can take out the factor $`x - a`$, and what's left has a degree that's 1 smaller ([AL46](/tracks/algebra/al46-long-division)).

Put them together. Take a polynomial of degree 4. It has a zero, so take out its factor. The rest has degree 3, so it has a zero as well. Take out that factor, too, and go on until only a number is left. That took four steps. For example:

```math
x^4 - 16 = (x - 2)(x + 2)(x - 2i)(x + 2i)
```

> **A polynomial of degree $`n`$ is a number times $`n`$ factors of the form $`x - a`$.**

## The same zero more than once

Two of the factors can be the same:

```math
x^3 - 3x + 2 = (x - 1)(x - 1)(x + 2) = (x - 1)^2 (x + 2)
```

There are only two different zeros, 1 and -2. But 1 belongs to two factors, so you say that it's a **double zero**, or that it counts twice. In $`(x - 5)^3`$, the 5 is a triple zero.

> **Counted that way, a polynomial of degree $`n`$ has exactly $`n`$ complex zeros.**

In algebra, the rule was "at most $`n`$". Now you see where the missing ones were: some were complex, and some were hidden behind another one.

> [!PITFALL]
> The degree counts **all** zeros, and the graph shows only the real ones. $`x^4 - 16`$ has four zeros, but its graph meets the x-axis in two places.

## Real coefficients

When all coefficients are real, zeros that aren't real come in pairs ([AT21](/tracks/algebra-2/at21-zeros-in-pairs)). So their number is always even. Look at what's left for the real ones:

| Degree | Zeros that aren't real | Real zeros that are left |
|---|---|---|
| 2 | 0 or 2 | 2 or 0 |
| 3 | 0 or 2 | 3 or 1 |
| 4 | 0, 2 or 4 | 4, 2 or 0 |
| 5 | 0, 2 or 4 | 5, 3 or 1 |

With an odd degree, one real zero always remains. You knew that from the ends of the graph. Now you know it without a graph.

> [!TIP]
> Use the count as a check. If you've found three zeros of a polynomial of degree 5, you aren't finished.

## Practice

1. How many complex zeros does $`x^5 - 3x + 1`$ have, if a double one counts twice?
2. Which degree does $`(x - 4)^3 (x + 1)`$ have?
3. How often does the zero 4 count in $`(x - 4)^3 (x + 1)`$?
4. Write $`x^3 + 4x`$ as a product of three factors.
5. Which zeros does $`x^2 (x^2 + 9)`$ have, and how often does each one count?
6. A polynomial of degree 6 has real coefficients. Exactly two of its zeros aren't real. How many real zeros does it have, if a double one counts twice?
7. Can a polynomial of degree 4 with real coefficients have exactly three real zeros, if a double one counts twice?
8. How many real zeros does a polynomial of degree 7 with real coefficients have at least?
9. A polynomial has the zeros $`i`$, $`-i`$ and 2, and 2 counts twice. Which degree does it have?
10. How many zeros does the polynomial 7 have?

:::solution Answers
1. 5
2. 4, from $`3 + 1`$.
3. Three times.
4. $`x(x - 2i)(x + 2i)`$
5. 0 counts twice, and $`3i`$ and $`-3i`$ count once each. That's 4, the degree.
6. 4
7. No. The fourth one wouldn't be real, and it can't be alone.
8. One. At most six of them come in pairs.
9. 4
10. None. It's just a number, with the degree 0, and it's never 0.
:::

## Self-check

> [!CHECK]
> - Why does taking out a factor again and again stop after $`n`$ steps?
> - What's a double zero?
> - Why is the number of zeros that aren't real an even number?

## Checkpoint

You can count zeros now, even the double ones. What does a double zero look like? [AT23](/tracks/algebra-2/at23-touch-or-cross).
