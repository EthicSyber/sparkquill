---
title: "AB65: Powers make everything"
group: "Unit 5: Fields and codes"
summary: In a finite field, one member makes all others as its powers. That turns times into plus, and long calculations into a look at a list.
---
## What you'll learn

- why the powers of one member can be everything
- how to multiply with a list of powers
- which orders the members have

## One list for a whole field

Take the field with 8 members: rests over $`Z_2`$ after dividing by $`x^3 + x + 1`$. The rule is $`x^3 = x + 1`$. Write down the powers of $`x`$. Multiply by $`x`$ each time, and replace $`x^3`$:

| Power | Rest |
|---|---|
| $`x^1`$ | $`x`$ |
| $`x^2`$ | $`x^2`$ |
| $`x^3`$ | $`x + 1`$ |
| $`x^4`$ | $`x^2 + x`$ |
| $`x^5`$ | $`x^2 + x + 1`$ |
| $`x^6`$ | $`x^2 + 1`$ |
| $`x^7`$ | $`1`$ |

All 7 members except 0 are there! It's no accident. In [AB55](/tracks/abstract-algebra/ab55-divide-and-count-the-zeros), you proved it with the number of zeros:

> [!NOTE]
> In a field with $`q`$ members, the $`q - 1`$ units are a clock. So one member makes all of them as its powers. It's called **primitive**.

A clock with $`q - 1`$ hours has $`\varphi(q - 1)`$ generators, so that's the number of primitive members.

## Times becomes plus

With the list, multiplying is easy. What's $`(x^2 + x)(x^2 + 1)`$? Look up the powers: they're $`x^4`$ and $`x^6`$. So the product is $`x^{10}`$. Since $`x^7 = 1`$, that's $`x^3`$, and the list says $`x + 1`$.

Inverses are easy, too: $`x^2 \cdot x^5 = x^7 = 1`$, so the inverse of $`x^2`$ is $`x^2 + x + 1`$.

It's like the logarithms from [AT42](/tracks/algebra-2/at42-products-become-sums): look up, add, look back. Programs do exactly this in the field with 256 members.

The way back is hard in a large field: which power of $`x`$ is a given member? That's the discrete logarithm from [DM85](/tracks/discrete-math/dm85-a-secret-in-public), and secrets are built on it.

## Which orders?

By [AB21](/tracks/abstract-algebra/ab21-the-size-must-fit), every order divides $`q - 1`$. And in a clock, each divisor $`d`$ comes up, with $`\varphi(d)`$ members.

> [!NOTE]
> In a field with $`q`$ members, $`a^{q - 1} = 1`$ for every $`a \ne 0`$. So $`a^q = a`$ for all $`a`$, with 0, too.

That's Fermat's little theorem for all finite fields.

> [!PITFALL]
> $`x`$ isn't always primitive. $`x^4 + x^3 + x^2 + x + 1`$ is irreducible over $`Z_2`$, so it builds a field with 16 members. But $`x^5 = 1`$ there. Only 5 of the 15 units are powers of $`x`$. With $`x^4 + x + 1`$, you get all 15.

> [!TIP]
> `powertable(x, x^3 + x + 1, Z_2)` ([try it](/math#powertable%28x%2C%20x%5E3%20%2B%20x%20%2B%201%2C%20Z_2%29)) writes the list, and `restpower(x, 100, x^3 + x + 1, Z_2)` ([try it](/math#restpower%28x%2C%20100%2C%20x%5E3%20%2B%20x%20%2B%201%2C%20Z_2%29)) jumps to one power.

## Practice

Use the list above. Write each answer as a rest with a degree below 3.

1. $`x^4 \cdot x^5`$
2. The inverse of $`x^4`$
3. $`(x + 1)^2`$
4. $`x^{100}`$

And now:

5. How many primitive members does the field with 8 members have?
6. How many does the field with 16 members have?
7. How many members of the field with 16 members have the order 3?
8. Is there a member with the order 5 in the field with 9 members?
9. In the field with 32 members, how many members have the order 31?

:::solution Answers
1. $`x^2`$. $`x^9 = x^7 \cdot x^2`$.
2. $`x + 1`$. $`x^4 \cdot x^3 = 1`$, and $`x^3 = x + 1`$.
3. $`x^2 + 1`$. It's $`x^3 \cdot x^3 = x^6`$.
4. $`x^2`$. $`100 = 14 \cdot 7 + 2`$.
5. $`6`$. $`\varphi(7) = 6`$: all except 0 and 1.
6. $`8`$. $`\varphi(15) = 8`$.
7. $`2`$. $`\varphi(3) = 2`$.
8. No. 5 doesn't divide 8.
9. $`30`$. 31 is a prime number, so it's all units except 1.
:::

## Self-check

> [!CHECK]
> - What's a primitive member?
> - How do you multiply with a list of powers?
> - Why is $`a^q = a`$ for every member?
