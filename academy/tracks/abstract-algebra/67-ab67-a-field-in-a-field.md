---
title: "AB67: A field in a field"
group: "Unit 5: Fields and codes"
summary: The field with 64 members has one with 8 inside, but none with 16. And one map walks through all of it like the hand of a clock.
---
## What you'll learn

- which fields are inside a finite field
- what the Frobenius map does
- how to find the twins of a member

## Who's inside whom?

Let $`\mathbb{F}_{q}`$ be inside a larger field $`K`$. As in [AB64](/tracks/abstract-algebra/ab64-how-many-members), $`K`$ is a vector space, this time over $`\mathbb{F}_q`$. So $`K`$ has $`q^k`$ members. With $`q = p^m`$, that's $`p^{mk}`$.

> [!NOTE]
> $`\mathbb{F}_{p^n}`$ has a field with $`p^m`$ members inside exactly if $`m`$ divides $`n`$. There's only one of each size.

> **Why?** You've just seen that $`m`$ has to divide $`n`$. If it does, take all members with $`a^{p^m} = a`$. There are $`p^m`$ of them, because $`x^{p^m} - x`$ divides $`x^{p^n} - x`$, and that has all its zeros in the field. They're a field: from $`a^{p^m} = a`$ and $`b^{p^m} = b`$ follows the same for $`ab`$, and with the freshman's dream for $`a + b`$. ∎

For $`64 = 2^6`$, the divisors of 6 are 1, 2, 3 and 6:

```graph
alt: A family tree with F64 at the top. Below it are F8 on the left and F4 on the right, and at the bottom is F2, which is linked to both.
title: The fields inside the one with 64 members
grid: none
x: 0..6
y: 0..7
segment (3, 5.72) (1, 4.28)
segment (3, 5.72) (5, 3.28)
segment (1, 3.72) (3, 1.28)
segment (5, 2.72) (3, 1.28)
text (3, 6) "64"
text (1, 4) "8"
text (5, 3) "4"
text (3, 1) "2"
```

It's the same picture as for the subgroups of $`Z_6`$ in [AB19](/tracks/abstract-algebra/ab19-the-family-tree), turned upside down. Keep that in mind.

## The map that takes powers

> [!NOTE]
> The **Frobenius map** sends each member $`a`$ of $`\mathbb{F}_{p^n}`$ to $`a^p`$. It keeps plus and times, and it only changes places.

Times is clear: $`(ab)^p = a^pb^p`$. Plus is the freshman's dream. And no two members go to the same place, because the kernel is an ideal, and a field has only two of them.

The map leaves the clock $`Z_p`$ alone, because $`a^p = a`$ there. Do it $`n`$ times, and $`a^{p^n} = a`$: you're back. So the Frobenius map is a symmetry of the field, and it makes a clock with $`n`$ hours.

## Twins

Take $`f`$ with numbers from $`Z_p`$, and let $`a`$ be a zero of it. The map doesn't change the numbers of $`f`$. So from $`f(a) = 0`$ follows $`f(a^p) = 0`$. With $`a`$, all of $`a^p, a^{p^2}`$ and so on are zeros, too.

**An example.** Take $`\mathbb{F}_{16}`$ with $`x^4 = x + 1`$, and $`a = x^2 + x`$.

```math
a^2 = x^4 + x^2 = x^2 + x + 1, \qquad a^4 = x^4 + x^2 + 1 = x^2 + x
```

So $`a`$ has one twin, $`a + 1`$. Both are zeros of $`(t - a)(t - a - 1) = t^2 + t + 1`$. The members 0, 1, $`a`$ and $`a + 1`$ are the field with 4 members inside.

> [!PITFALL]
> 8 divides 16, but $`\mathbb{F}_8`$ isn't inside $`\mathbb{F}_{16}`$. Look at the exponents: 3 doesn't divide 4.

> [!TIP]
> `minpoly(x^2 + x, x^4 + x + 1, Z_2)` ([try it](/math#minpoly%28x%5E2%20%2B%20x%2C%20x%5E4%20%2B%20x%20%2B%201%2C%20Z_2%29)) lists the twins and multiplies them to a polynomial.

## Practice

Is the first field inside the second one?

1. $`\mathbb{F}_4`$ in $`\mathbb{F}_{64}`$
2. $`\mathbb{F}_4`$ in $`\mathbb{F}_{32}`$
3. $`\mathbb{F}_9`$ in $`\mathbb{F}_{81}`$

And now:

4. How many fields are inside $`\mathbb{F}_{4096}`$, with itself? $`4096 = 2^{12}`$
5. How many members does the largest smaller field in it have?
6. How many members do $`\mathbb{F}_4`$ and $`\mathbb{F}_8`$ share inside $`\mathbb{F}_{64}`$?
7. How many members of $`\mathbb{F}_{64}`$ are in no smaller field?
8. How often do you have to use the Frobenius map of $`\mathbb{F}_{81}`$ until every member is back?
9. What's $`x^{16}`$ in $`\mathbb{F}_{16}`$, for $`x^4 = x + 1`$?

:::solution Answers
1. Yes. $`4 = 2^2`$ and $`64 = 2^6`$, and 2 divides 6.
2. No. $`32 = 2^5`$, and 2 doesn't divide 5.
3. Yes. $`9 = 3^2`$ and $`81 = 3^4`$.
4. $`6`$. 12 has the divisors 1, 2, 3, 4, 6 and 12.
5. $`64`$. $`2^6`$.
6. $`2`$. Only 0 and 1.
7. $`54`$. $`64 - (4 + 8 - 2) = 54`$. These are the zeros of the 9 polynomials of degree 6.
8. $`4`$. $`81 = 3^4`$.
9. $`x`$. $`a^{16} = a`$ for all members.
:::

## Self-check

> [!CHECK]
> - When is $`\mathbb{F}_{p^m}`$ inside $`\mathbb{F}_{p^n}`$?
> - Why does the Frobenius map keep plus?
> - What do twins have in common?
