---
title: "DM92: A field with 256 numbers"
group: "Unit 6: The math behind encryption"
summary: Bytes that you can add, multiply and divide, thanks to polynomials with the coefficients 0 and 1.
---
## What you'll learn

- what a field is, and which sizes there are
- how to multiply rows of bits
- where AES and QR codes use that

## Add, take away, multiply, divide

> [!NOTE]
> A **field** is a set in which you can add, subtract, multiply, and divide by everything but 0, with the usual rules.

The fractions are one, and so are the real numbers. And so is the clock of a prime $`p`$: by [DM75](/tracks/discrete-math/dm75-divide-on-a-clock), every number but 0 has an inverse. It's called $`\mathbb{F}_p`$.

The clock with 256 places isn't a field. 2 has no inverse, because 2 and 256 aren't coprime. What a pity, because a byte has exactly 256 values, and computers would love to calculate with them. Is there another way?

> [!NOTE]
> There's a field with $`q`$ elements exactly when $`q = p^k`$ is a power of a prime. And for each such $`q`$, there's only one, apart from the names.

$`256 = 2^8`$. So there **is** one. It only needs another multiplication.

## Bits as polynomials

Read a row of bits as the coefficients of a polynomial:

```math
1011 \quad \to \quad x^3 + x + 1
```

The coefficients are on the clock with 2 places. So $`1 + 1 = 0`$, and adding two rows is just the XOR from [DM81](/tracks/discrete-math/dm81-a-key-as-long-as-the-message). There's no carrying, and $`-1 = 1`$, so plus and minus are the same.

When you multiply, the degree grows, and the result doesn't fit into the byte any more. So take a **rest**, as on a clock, but for a polynomial that can't be split. That's the prime of this world.

## A field with 8 numbers

Take three bits, and as the modulus $`x^3 + x + 1`$. "The rest for the modulus" means that $`x^3 + x + 1 = 0`$, so

```math
x^3 = x + 1
```

Whenever $`x^3`$ comes up, put in $`x + 1`$.

*110 times 111:* that's $`(x^2 + x)(x^2 + x + 1)`$.

```math
x^4 + x^3 + x^2 + x^3 + x^2 + x = x^4 + x
```

Everything that's there twice is gone. Now $`x^4 = x \cdot x^3 = x \cdot (x + 1) = x^2 + x`$. So the result is $`x^2 + x + x = x^2`$, and that's 100. As numbers: 6 times 7 is 4 in this field.

The powers of $`x`$ go through all the numbers but 0:

| Power | Polynomial | Bits |
|---|---|---|
| $`x^0`$ | $`1`$ | 001 |
| $`x^1`$ | $`x`$ | 010 |
| $`x^2`$ | $`x^2`$ | 100 |
| $`x^3`$ | $`x + 1`$ | 011 |
| $`x^4`$ | $`x^2 + x`$ | 110 |
| $`x^5`$ | $`x^2 + x + 1`$ | 111 |
| $`x^6`$ | $`x^2 + 1`$ | 101 |

And $`x^7 = 1`$ again. So $`x`$ is a primitive root, and multiplying is adding exponents, as in [DM83](/tracks/discrete-math/dm83-one-number-makes-them-all): $`110 \cdot 111 = x^4 \cdot x^5 = x^9 = x^2`$ ✓.

## The byte field

AES, the cipher that locks most of what you send, uses 8 bits and the modulus

```math
x^8 + x^4 + x^3 + x + 1
```

As a number, that's 283. In this field, 87 times 131 is 193. The heart of AES takes each byte, puts its **inverse** in this field in its place, and mixes the bytes of a column with a matrix whose entries are 1, 2 and 3 from this field.

QR codes calculate in a field with 256 numbers, too, with another modulus, 285. That's how your phone can read them with a scratch or a sticker on top: the lost bytes are solutions of an equation.

> [!PITFALL]
> $`\mathbb{F}_8`$ isn't the clock with 8 places. There, $`2 \cdot 4 = 0`$. In the field, $`2 \cdot 4`$ is $`x \cdot x^2 = x^3`$, and that's 3.

> [!TIP]
> `fieldmul(6, 7, 11)` ([try it](/math#fieldmul%286%2C%207%2C%2011%29)) multiplies 110 by 111. The 11 is the modulus $`x^3 + x + 1`$, written as a number.

## Practice

Is there a field with so many elements?

1. 9
2. 12
3. 32

In the field with 8 numbers from above:

4. $`5 + 3`$ (101 and 011)
5. $`2 \cdot 3`$
6. $`2 \cdot 4`$
7. The inverse of 2, so the number that gives 1 with it

Think:

8. What's $`a + a`$ for every $`a`$ in a field with $`2^k`$ elements?
9. In the byte field, how large is the group of all numbers but 0?

:::solution Answers
1. Yes, because $`9 = 3^2`$.
2. No. 12 isn't a power of a prime.
3. Yes, because $`32 = 2^5`$.
4. $`6`$, because it's an XOR: 110.
5. $`6`$, because $`x(x + 1) = x^2 + x`$ is 110.
6. $`3`$, because $`x^3 = x + 1`$ is 011.
7. $`5`$, because $`x \cdot x^6 = x^7 = 1`$, and $`x^6`$ is 101.
8. $`0`$, because $`1 + 1 = 0`$.
9. $`255`$
:::

## Self-check

> [!CHECK]
> - Why isn't the clock with 256 places a field?
> - What do you do with an $`x^3`$ in the field with 8 numbers?
> - What takes the place of the prime here?

## Checkpoint

You have clocks that are fields, and a group that waits for something better than powers. Draw a curve, and add its points: [DM93](/tracks/discrete-math/dm93-adding-points-on-a-curve).
