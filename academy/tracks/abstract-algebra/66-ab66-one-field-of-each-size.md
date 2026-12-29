---
title: "AB66: One field of each size"
group: "Unit 5: Fields and codes"
summary: For each prime power, there's a field. And there's only one, no matter which polynomial builds it.
---
## What you'll learn

- which polynomial has all members of a field as its zeros
- why there's a field for each prime power
- how to count irreducible polynomials of any degree

## Everyone is a zero

In a field with $`q`$ members, $`a^q = a`$ for every $`a`$. So all $`q`$ members are zeros of $`x^q - x`$. It can't have more than $`q`$ zeros, so that's all of them:

```math
x^q - x = \text{the product of all } x - a
```

> [!NOTE]
> A field with $`q`$ members is exactly the set of zeros of $`x^q - x`$.

This describes the field without any choice. That's the reason why two fields with $`q`$ members are always the same field with other names. For $`q = 8`$, you can build it with $`x^3 + x + 1`$ or with $`x^3 + x^2 + 1`$, and you get the same thing in different clothes. So it has a name of its own: $`\mathbb{F}_q`$.

## Factor it over the clock

What does $`x^q - x`$ look like if you only have the numbers of $`Z_p`$? Try $`q = 4`$ and $`q = 8`$ over $`Z_2`$, where minus is plus:

```math
x^4 + x = x(x + 1)(x^2 + x + 1)
```

```math
x^8 + x = x(x + 1)(x^3 + x + 1)(x^3 + x^2 + 1)
```

For 8, all irreducible polynomials of the degrees 1 and 3 are there, once each. For 4, it's all of the degrees 1 and 2.

> [!NOTE]
> Over $`Z_p`$, $`x^{p^n} - x`$ is the product of all monic irreducible polynomials whose degree divides $`n`$, once each.

> **Why?** Let $`f`$ be irreducible of degree $`d`$. It builds a field with $`p^d`$ members in which $`x`$ is a zero of $`f`$. If $`d`$ divides $`n`$, then taking the power $`p^d`$ again and again leads to $`x^{p^n} = x`$, so $`f`$ divides $`x^{p^n} - x`$. The other way round, $`f`$ can only divide it if $`d`$ divides $`n`$. The next lesson shows that. And no factor comes twice, because the derivative is $`p^nx^{p^n - 1} - 1 = -1`$. ∎

## Now count

Compare the degrees. Let $`N_d`$ be the number of monic irreducible polynomials of degree $`d`$. For $`n = 4`$ and $`p = 2`$, the divisors are 1, 2 and 4:

```math
2^4 = N_1 + 2N_2 + 4N_4 = 2 + 2 + 4N_4
```

So $`N_4 = 3`$. That's the pattern that [AB57](/tracks/abstract-algebra/ab57-no-smaller-pieces) promised:

> [!NOTE]
> $`p^n`$ is the sum of $`d \cdot N_d`$ over all divisors $`d`$ of $`n`$.

Most of the sum comes from $`d = n`$. So $`N_n`$ is about $`\frac{p^n}{n}`$, and **it's never 0**: the other divisors are at most $`\frac{n}{2}`$, and together, they can't reach $`p^n`$. So there's an irreducible polynomial of every degree, and a field for every prime power.

> [!PITFALL]
> "The same field" doesn't mean that $`x`$ is the same member. In the field from $`x^3 + x + 1`$, $`x`$ is a zero of that polynomial. In the other one, it isn't. You have to translate.

> [!TIP]
> `factormod(x^8 - x, Z_2)` ([try it](/math#factormod%28x%5E8%20-%20x%2C%20Z_2%29)) shows all factors, and `irreducibles(Z_2, 6)` ([try it](/math#irreducibles%28Z_2%2C%206%29)) counts.

## Practice

How many monic irreducible polynomials are there?

1. Degree 5 over $`Z_2`$
2. Degree 6 over $`Z_2`$
3. Degree 3 over $`Z_3`$
4. Degree 2 over $`Z_{11}`$

And now:

5. Into how many irreducible factors does $`x^{16} - x`$ split over $`Z_2`$?
6. What's the largest degree among them?
7. How many zeros does $`x^9 - x`$ have in the field with 9 members?
8. How many zeros does $`x^9 - x`$ have in $`Z_3`$?
9. What's the sum of all members of the field with 8 members?

:::solution Answers
1. $`6`$. $`32 = 2 + 5 \cdot 6`$.
2. $`9`$. $`64 = 2 + 2 \cdot 1 + 3 \cdot 2 + 6 \cdot 9`$.
3. $`8`$. $`27 = 3 + 3 \cdot 8`$.
4. $`55`$. $`121 = 11 + 2 \cdot 55`$.
5. $`6`$. Two of degree 1, one of degree 2, and three of degree 4.
6. $`4`$. The degrees are the divisors of 4.
7. $`9`$. All members.
8. $`3`$. $`a^3 = a`$, so $`a^9 = a`$, too.
9. $`0`$. Each member $`a`$ has the partner $`a + 1`$. The sum of a pair is 1, and four ones make 0.
:::

## Self-check

> [!CHECK]
> - Which polynomial has all members of $`\mathbb{F}_q`$ as its zeros?
> - Why are there irreducible polynomials of every degree?
> - Why is there only one field of each size?
