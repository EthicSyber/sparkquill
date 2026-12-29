---
title: "AB64: How many members?"
group: "Unit 5: Fields and codes"
summary: There's a field with 8 members and one with 9, but none with 6 or 10. A short look at 1 + 1 + 1 explains why.
---
## What you'll learn

- what the characteristic of a field is
- why a finite field has a prime power of members
- why the freshman's dream is true in all of these fields

## Add 1 again and again

Take a finite field, and add up $`1`$, $`1 + 1`$, $`1 + 1 + 1`$ and so on. There are only finitely many members, so at some point you're back at 0.

> [!NOTE]
> The **characteristic** of a field is the smallest $`n > 0`$ for which $`n`$ ones add up to 0. If that never happens, as in $`\mathbb{Q}`$ and $`\mathbb{R}`$, the characteristic is 0.

In $`Z_5`$, it's 5. In the field with 4 members from [AB61](/tracks/abstract-algebra/ab61-rests-of-polynomials), $`1 + 1 = 0`$, so it's 2.

> [!NOTE]
> The characteristic of a finite field is a prime number $`p`$.

> **Why?** If $`n = ab`$ with smaller numbers, then $`a`$ ones times $`b`$ ones is $`n`$ ones, so it's 0. A field has no zero divisors. So $`a`$ ones or $`b`$ ones are already 0, and $`n`$ wasn't the smallest. ∎

So 0, 1, $`1 + 1`$ and so on are a copy of $`Z_p`$. Every finite field has a clock inside.

## Now count

Let $`K`$ be a finite field with $`Z_p`$ inside. You can add members of $`K`$, and you can multiply them by numbers from $`Z_p`$. That makes $`K`$ a vector space over $`Z_p`$, as in [LA35](/tracks/linear-algebra/la35-just-enough).

Take a basis $`b_1`$ to $`b_n`$. Each member is a mix in exactly one way:

```math
c_1b_1 + c_2b_2 + \dots + c_nb_n
```

There are $`p`$ choices for each of the $`n`$ numbers. So $`K`$ has $`p^n`$ members.

> [!NOTE]
> The number of members of a finite field is a power of a prime number.

So nobody will ever find a field with 6 or 10 members. And from [AB63](/tracks/abstract-algebra/ab63-when-the-rests-are-a-field), you know how to build one with $`p^n`$ members: take an irreducible polynomial of degree $`n`$ over $`Z_p`$. Then $`1, x, x^2`$ up to $`x^{n - 1}`$ is the basis.

## The dream comes true

In a field with characteristic $`p`$, $`p`$ times anything is 0. So all parts in between disappear, as in [AB54](/tracks/abstract-algebra/ab54-polynomials-on-a-clock):

```math
(a + b)^p = a^p + b^p
```

That's true for all members, not only for numbers of the clock. You'll need it soon.

> [!PITFALL]
> The characteristic isn't the number of members. A field with 8 members has the characteristic 2. And there are infinite fields with characteristic 2, too, such as all fractions of polynomials over $`Z_2`$.

> [!TIP]
> `finitefield(16)` ([try it](/math#finitefield%2816%29)) says how to build the field, and `finitefield(12)` ([try it](/math#finitefield%2812%29)) says why there's none.

## Practice

Is there a field with so many members?

1. $`27`$
2. $`36`$
3. $`121`$

And now:

4. What's the characteristic of a field with 49 members?
5. What's the characteristic of $`\mathbb{Q}`$?
6. What's $`a + a`$ in a field with 8 members?
7. What's $`1 + 1 + 1 + 1`$ in a field with 9 members?
8. How many of the numbers from 2 to 20 are sizes of finite fields?
9. A field with 81 members is a vector space over $`Z_3`$. How many vectors does a basis have?

:::solution Answers
1. Yes. $`27 = 3^3`$.
2. No. $`36 = 2^2 \cdot 3^2`$ has two different primes.
3. Yes. $`121 = 11^2`$.
4. $`7`$. $`49 = 7^2`$.
5. $`0`$. Ones never add up to 0 there.
6. $`0`$. $`a + a = (1 + 1) \cdot a`$, and $`1 + 1 = 0`$.
7. $`1`$. $`1 + 1 + 1 = 0`$, and one more is left.
8. $`12`$. The eight primes 2, 3, 5, 7, 11, 13, 17 and 19, and 4, 8, 9 and 16.
9. $`4`$. $`81 = 3^4`$.
:::

## Self-check

> [!CHECK]
> - Why is the characteristic of a finite field a prime number?
> - Where does the power $`p^n`$ come from?
> - Why is $`(a + b)^p = a^p + b^p`$ in such a field?
