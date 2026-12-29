---
title: "AB50: Who has a partner?"
group: "Unit 4: Rings and polynomials"
summary: A number that you can divide by is called a unit. If all numbers except 0 are units, the ring is a field.
---
## What you'll learn

- what a unit is
- what a field is
- why a finite ring has no numbers in between

## Units

> [!NOTE]
> $`a`$ is a **unit** if there's a $`b`$ with $`ab = ba = 1`$. This $`b`$ is the inverse $`a^{-1}`$.

The units of a ring are a group with times. You've met many of these groups:

| Ring | Units |
|---|---|
| $`\mathbb{Z}`$ | $`1`$ and $`-1`$ |
| $`\mathbb{Q}`$ | all except 0 |
| $`Z_{12}`$ | $`1, 5, 7, 11`$, the group $`U_{12}`$ |
| $`\mathbb{Q}[x]`$ | all numbers except 0, but no other polynomials |
| matrices | the ones whose determinant is a unit |

In $`\mathbb{Q}[x]`$, $`x`$ has no partner: degrees add up when you multiply, and nothing has the degree $`-1`$.

A unit is never a zero divisor. From $`ab = 0`$ follows $`b = a^{-1} \cdot 0 = 0`$.

## Fields

> [!NOTE]
> A **field** is a commutative ring in which $`1 \ne 0`$ and every member except 0 is a unit.

In a field, you can add, subtract, multiply and divide, as with fractions. $`\mathbb{Q}`$, $`\mathbb{R}`$ and $`\mathbb{C}`$ are fields. Everything that you know from algebra works in every field: solving equations, matrices, lines and parabolas.

$`\mathbb{Z}`$ isn't a field, though it has no zero divisors. On a clock, that can't happen:

> [!NOTE]
> A finite integral domain is a field. So $`Z_n`$ is a field exactly if $`n`$ is a prime number.

> **Why?** Take $`a \ne 0`$, and multiply all members by $`a`$. You may cancel $`a`$, so all products are different. There are as many products as members, so every member is one of them. Also 1. ∎

It's the same idea as in the table of a group in [AB10](/tracks/abstract-algebra/ab10-the-whole-table). It only works because the ring is finite. In $`\mathbb{Z}`$, the multiples of 2 are all different, too, but they miss the 1.

So in a finite commutative ring, every member except 0 is either a unit or a zero divisor. In $`Z_{12}`$, that's $`4 + 7 = 11`$ numbers.

## Calculate in a field

Solve $`3x + 4 = 2`$ on $`Z_7`$: $`3x = -2 = 5`$. The inverse of 3 is 5, because $`3 \cdot 5 = 15`$ leaves 1. So $`x = 5 \cdot 5 = 25`$, and that's 4. Check: $`3 \cdot 4 + 4 = 16`$ leaves 2.

Even the formula for quadratic equations works, as long as 2 has an inverse.

> [!PITFALL]
> $`\frac{1}{2}`$ on $`Z_7`$ isn't $`0.5`$. It's the number that makes 1 with 2, and that's 4.

> [!TIP]
> `modinv(3, 7)` ([try it](/math#modinv%283%2C%207%29)) finds an inverse, and `congruence(3, -2, 7)` ([try it](/math#congruence%283%2C%20-2%2C%207%29)) solves $`3x = -2`$ on $`Z_7`$.

## Practice

1. How many units does $`Z_{20}`$ have?
2. What's the inverse of 4 on $`Z_{11}`$?
3. Solve $`5x + 1 = 3`$ on $`Z_{13}`$.
4. What's $`\frac{2}{3}`$ on $`Z_7`$?
5. Is $`Z_{51}`$ a field?
6. How many matrices with 2 rows and 2 columns and numbers from $`Z_2`$ are units?
7. How many units does $`\mathbb{Z}[x]`$ have?
8. A field has 9 members. How many units does it have?
9. Which number is the only one that's its own inverse on $`Z_{17}`$, besides 1?

:::solution Answers
1. $`8`$. $`\varphi(20) = 8`$.
2. $`3`$. $`4 \cdot 3 = 12`$ leaves 1.
3. $`3`$. $`5 \cdot 3 + 1 = 16`$ leaves 3.
4. $`3`$. $`3 \cdot 3 = 9`$ leaves 2.
5. No. $`51 = 3 \cdot 17`$.
6. $`6`$. The first row can be anything except 0 0, and the second one anything except 0 0 and the first one: $`3 \cdot 2 = 6`$.
7. $`2`$. 1 and $`-1`$.
8. $`8`$. All except 0.
9. $`16`$. It's $`-1`$. In a field, $`x^2 = 1`$ has only the solutions 1 and $`-1`$.
:::

## Self-check

> [!CHECK]
> - What's the difference between a unit and a zero divisor?
> - What does a field have that $`\mathbb{Z}`$ doesn't have?
> - Why does the proof about finite rings fail for $`\mathbb{Z}`$?
