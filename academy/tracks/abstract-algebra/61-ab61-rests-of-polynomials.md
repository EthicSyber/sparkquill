---
title: "AB61: Rests of polynomials"
group: "Unit 4: Rings and polynomials"
summary: Divide by x² + 1 and keep only the rests. What you get are the complex numbers, and nobody had to imagine anything.
---
## What you'll learn

- how to make a new ring from an ideal
- why the rests of polynomials are a ring
- where $`i`$ really comes from

## Throw away an ideal

In [AB27](/tracks/abstract-algebra/ab27-calculate-with-whole-classes), the cosets of a normal subgroup became a group. An ideal does the same for a ring. The cosets $`a + I`$ can be added, and multiplied, too:

```math
(a + I)(b + I) = ab + I
```

> [!NOTE]
> If $`I`$ is an ideal of $`R`$, the cosets are a ring, the **quotient ring** $`R/I`$.

> **Why?** It mustn't matter which member you choose. $`(a + s)(b + t) = ab + at + sb + st`$ with $`s`$ and $`t`$ in $`I`$. The last three parts are in $`I`$, because it swallows. ∎

You've known the first example for long: $`\mathbb{Z}/(12)`$ is the clock $`Z_{12}`$. "12 is 0 now."

## Polynomials with a rule

Now take $`\mathbb{R}[x]`$ and the ideal $`(x^2 + 1)`$. Each coset has one rest after dividing by $`x^2 + 1`$, so it has the form $`a + bx`$. In the quotient, $`x^2 + 1`$ is 0. So $`x^2 = -1`$. Multiply:

```math
(a + bx)(c + dx) = ac + (ad + bc)x + bdx^2 = (ac - bd) + (ad + bc)x
```

That's exactly how complex numbers multiply. So $`\mathbb{R}[x]/(x^2 + 1)`$ is $`\mathbb{C}`$, and $`x`$ is $`i`$. You don't have to believe that a root of $`-1`$ exists. You build it.

> [!NOTE]
> In $`R[x]/(f)`$, the polynomial $`f`$ is 0. So $`x`$ is a zero of $`f`$ there.

Do it with $`x^2 - 2`$ over $`\mathbb{Q}`$, and you get all numbers $`a + b\sqrt{2}`$.

## A tiny one

Over a clock, the ring is finite. Take $`Z_2[x]/(x^2 + x + 1)`$. The rests are $`0`$, $`1`$, $`x`$ and $`x + 1`$, and the rule is $`x^2 = x + 1`$, because minus is plus here.

| $`\cdot`$ | $`1`$ | $`x`$ | $`x + 1`$ |
|---|---|---|---|
| $`1`$ | $`1`$ | $`x`$ | $`x + 1`$ |
| $`x`$ | $`x`$ | $`x + 1`$ | $`1`$ |
| $`x + 1`$ | $`x + 1`$ | $`1`$ | $`x`$ |

Each row has a 1, so it's a field with 4 members! It isn't $`Z_4`$, where $`2 \cdot 2 = 0`$.

> [!NOTE]
> If $`f`$ has the degree $`n`$, then $`Z_p[x]/(f)`$ has $`p^n`$ members.

## The theorem again

As for groups in [AB30](/tracks/abstract-algebra/ab30-one-theorem-ties-it-together): if $`f`$ is a ring homomorphism from $`R`$ to $`S`$, then $`R`$ divided by the kernel is the same as the image. Put $`i`$ in for $`x`$, and send every polynomial in $`\mathbb{R}[x]`$ to its value in $`\mathbb{C}`$. The kernel is $`(x^2 + 1)`$, and every complex number gets hit. So you see it once more: $`\mathbb{R}[x]/(x^2 + 1)`$ is $`\mathbb{C}`$.

> [!PITFALL]
> The quotient depends on $`f`$. $`Z_2[x]/(x^2 + 1)`$ has 4 members, too. But $`(x + 1)^2 = x^2 + 1 = 0`$ there, so it has a zero divisor.

> [!TIP]
> `restring(x^2 + x + 1, Z_2)` ([try it](/math#restring%28x%5E2%20%2B%20x%20%2B%201%2C%20Z_2%29)) writes down the table and says whether it's a field.

## Practice

Calculate in $`\mathbb{Q}[x]/(x^2 - 2)`$, and write the answer as $`a + bx`$.

1. $`(1 + x)(3 + 2x)`$
2. $`x^3`$

Calculate in $`Z_3[x]/(x^2 + 1)`$, with numbers from 0 to 2.

3. $`(x + 1)^2`$
4. $`(x + 1)(x + 2)`$
5. $`x^4`$

And now:

6. How many members does $`Z_5[x]/(x^3 + x + 1)`$ have?
7. How many members does $`Z_2[x]/(x^8 + x^4 + x^3 + x + 1)`$ have?
8. Is $`x + 1`$ a zero divisor in $`Z_2[x]/(x^3 + 1)`$?
9. What's the inverse of $`x`$ in $`\mathbb{R}[x]/(x^2 + 1)`$?

:::solution Answers
1. $`7 + 5x`$. $`3 + 2x + 3x + 2x^2`$, and $`2x^2 = 4`$.
2. $`2x`$. $`x \cdot x^2 = x \cdot 2`$.
3. $`2x`$. $`x^2 + 2x + 1`$, and $`x^2 = -1`$.
4. $`1`$. $`x^2 + 3x + 2 = -1 + 2`$.
5. $`1`$. $`(-1)^2 = 1`$.
6. $`125`$. $`5^3 = 125`$.
7. $`256`$. $`2^8 = 256`$. That's the field from [DM92](/tracks/discrete-math/dm92-a-field-with-256-numbers).
8. Yes. $`(x + 1)(x^2 + x + 1) = x^3 + 1`$, and that's 0.
9. $`-x`$. $`x \cdot (-x) = -x^2 = 1`$. That's $`\frac{1}{i} = -i`$.
:::

## Self-check

> [!CHECK]
> - Why does an ideal have to swallow, so that cosets can be multiplied?
> - What's $`x`$ in $`\mathbb{R}[x]/(x^2 + 1)`$?
> - How many members does $`Z_p[x]/(f)`$ have?
