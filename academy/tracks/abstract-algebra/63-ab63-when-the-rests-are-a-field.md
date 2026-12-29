---
title: "AB63: When the rests are a field"
group: "Unit 4: Rings and polynomials"
summary: Divide whole numbers by a prime, and you get a field. Divide polynomials by an irreducible one, and you get a new field.
---
## What you'll learn

- when a quotient is a field
- how to find an inverse in it
- how to build a field with 4, 8, 9 or 25 members

## The same rule twice

$`\mathbb{Z}/(n)`$ is a field if $`n`$ is a prime number. Polynomials work the same way:

> [!NOTE]
> Let $`K`$ be a field. $`K[x]/(f)`$ is a field exactly if $`f`$ is irreducible over $`K`$.

> **Why?** Let $`f`$ be irreducible, and take a rest $`g \ne 0`$. $`f`$ and $`g`$ share no factor, because $`f`$ only has itself, and $`g`$ has a smaller degree. So Euclid gives $`sf + tg = 1`$, as in [AB56](/tracks/abstract-algebra/ab56-what-two-polynomials-share). In the quotient, $`f`$ is 0, so $`tg = 1`$. $`t`$ is the inverse of $`g`$. If $`f = gh`$ with smaller degrees, then $`gh = 0`$ in the quotient, and that's impossible in a field. ∎

In the language of ideals: $`(f)`$ is as large as possible. Between it and the whole ring, there's nothing. Such an ideal is called **maximal**, and a quotient by a maximal ideal is always a field.

## Find an inverse

What's the inverse of $`x + 1`$ in $`Z_5[x]/(x^2 + 2)`$? $`x^2 + 2`$ has no zero on $`Z_5`$, so it's a field with 25 members. Divide:

```math
x^2 + 2 = (x + 4)(x + 1) + 3
```

So $`3 = -(x + 4)(x + 1)`$ in the quotient. Multiply by 2, the inverse of 3: $`1 = -2(x + 4)(x + 1)`$. And $`-2(x + 4) = 3x + 12`$, so the inverse is $`3x + 2`$.

Check: $`(3x + 2)(x + 1) = 3x^2 + 5x + 2`$. The middle part is 0, and $`x^2 = -2`$, so that's $`-6 + 2 = -4 = 1`$.

## A field for every prime power

| Members | Built as |
|---|---|
| 4 | $`Z_2[x]/(x^2 + x + 1)`$ |
| 8 | $`Z_2[x]/(x^3 + x + 1)`$ |
| 9 | $`Z_3[x]/(x^2 + 1)`$ |
| 25 | $`Z_5[x]/(x^2 + 2)`$ |

All you need is an irreducible polynomial of the right degree. The field with 9 members looks like the Gaussian integers on a clock: numbers $`a + bi`$ with $`a`$ and $`b`$ from $`Z_3`$.

Your phone uses the one with 256 members each time it locks something with AES. You saw it in [DM92](/tracks/discrete-math/dm92-a-field-with-256-numbers).

## Checkpoint

Look at how far two operations have taken you:

- Zero divisors, units and fields sort all numbers of a ring.
- A small rest gives Euclid, and Euclid gives unique prime factors. That's true for whole numbers, for numbers with $`i`$, and for polynomials.
- An ideal is what you may throw away, and the quotient is a new ring in which it's 0.
- An irreducible polynomial builds a field in which it has a zero.

The last point is the door to the next unit. Which fields can you build? How do they repair scratched discs? And why does no formula solve every equation of degree five?

> [!PITFALL]
> $`Z_9`$ isn't the field with 9 members. In $`Z_9`$, $`3 \cdot 3 = 0`$. A field with $`p^n`$ members is never the clock $`Z_{p^n}`$ if $`n > 1`$.

> [!TIP]
> `restinverse(x + 1, x^2 + 2, Z_5)` ([try it](/math#restinverse%28x%20%2B%201%2C%20x%5E2%20%2B%202%2C%20Z_5%29)) finds an inverse with all steps, and `restring(x^3 + x + 1, Z_2)` ([try it](/math#restring%28x%5E3%20%2B%20x%20%2B%201%2C%20Z_2%29)) shows the field with 8 members.

## Practice

Is it a field?

1. $`Z_3[x]/(x^2 + 1)`$
2. $`Z_5[x]/(x^2 + 1)`$
3. $`\mathbb{Q}[x]/(x^3 - 2)`$
4. $`\mathbb{R}[x]/(x^3 - 2)`$

What's the inverse? Write a rest with numbers from the clock.

5. $`x`$ in $`Z_2[x]/(x^3 + x + 1)`$
6. $`x + 1`$ in $`Z_3[x]/(x^2 + 1)`$
7. $`2x`$ in $`Z_5[x]/(x^2 + 2)`$

And now:

8. How many units does $`Z_2[x]/(x^4 + x + 1)`$ have?
9. For how many of the numbers $`c`$ from 1 to 10 is $`Z_{11}[x]/(x^2 - c)`$ a field?

:::solution Answers
1. Yes. $`x^2 + 1`$ has no zero on $`Z_3`$.
2. No. 2 is a zero: $`4 + 1 = 5`$.
3. Yes. Eisenstein with 2.
4. No. The third root of 2 is a real zero.
5. $`x^2 + 1`$. $`x \cdot (x^2 + 1) = x^3 + x = 1`$.
6. $`x + 2`$. $`(x + 1)(x + 2) = x^2 + 3x + 2 = -1 + 2 = 1`$.
7. $`x`$. $`2x \cdot x = 2x^2 = -4 = 1`$.
8. $`15`$. It's a field with 16 members.
9. $`5`$. Half of the numbers from 1 to 10 aren't squares.
:::

## Self-check

> [!CHECK]
> - When is $`K[x]/(f)`$ a field?
> - Which old method finds an inverse there?
> - How do you build a field with 49 members?
