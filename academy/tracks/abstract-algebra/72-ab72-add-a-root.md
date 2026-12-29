---
title: "AB72: Add a root"
group: "Unit 5: Fields and codes"
summary: Take the fractions, and add √2. You need a few more numbers so that it's a field again. How many more?
---
## What you'll learn

- what the smallest field with a new number looks like
- how to measure how large it is
- how to find a polynomial for a number made of roots

## The smallest field

Now leave the finite fields, and start with $`\mathbb{Q}`$. Add $`\sqrt{2}`$. Then you also need $`3 + \sqrt{2}`$, $`5\sqrt{2}`$, $`\frac{1}{1 + \sqrt{2}}`$ and so on.

> [!NOTE]
> $`\mathbb{Q}(a)`$ is the smallest field that has all fractions and $`a`$ in it.

It looks endless, but it's quite small. All of its numbers have the form $`a + b\sqrt{2}`$ with fractions $`a`$ and $`b`$. Even quotients: multiply top and bottom by $`1 - \sqrt{2}`$.

```math
\frac{1}{1 + \sqrt{2}} = \frac{1 - \sqrt{2}}{1 - 2} = -1 + \sqrt{2}
```

## The smallest polynomial

Which polynomials have the zero $`\sqrt{2}`$? $`x^2 - 2`$, and all of its multiples. As in [AB60](/tracks/abstract-algebra/ab60-sets-that-swallow), they're an ideal, so there's one generator.

> [!NOTE]
> The **minimal polynomial** of $`a`$ is the monic polynomial over $`\mathbb{Q}`$ of the smallest degree with the zero $`a`$. It's irreducible, and it divides every other polynomial with the zero $`a`$.

If it has a factor of smaller degree, one of the factors has the zero $`a`$, so it wasn't the smallest one. And now everything from [AB61](/tracks/abstract-algebra/ab61-rests-of-polynomials) and [AB63](/tracks/abstract-algebra/ab63-when-the-rests-are-a-field) fits together: send $`x`$ to $`a`$. The kernel is $`(f)`$, so

```math
\mathbb{Q}(a) = \mathbb{Q}[x]/(f)
```

If $`f`$ has the degree $`n`$, every number in $`\mathbb{Q}(a)`$ is a mix of $`1, a, a^2`$ up to $`a^{n - 1}`$, in exactly one way.

> [!NOTE]
> The **degree** $`[L : K]`$ of a larger field $`L`$ over $`K`$ is the number of vectors in a basis of $`L`$ over $`K`$. $`[\mathbb{Q}(a) : \mathbb{Q}]`$ is the degree of the minimal polynomial.

| Number | Minimal polynomial | Degree |
|---|---|---|
| $`\frac{3}{4}`$ | $`x - \frac{3}{4}`$ | 1 |
| $`\sqrt{2}`$ | $`x^2 - 2`$ | 2 |
| $`\frac{1 + \sqrt{5}}{2}`$ | $`x^2 - x - 1`$ | 2 |
| $`\sqrt[3]{2}`$ | $`x^3 - 2`$ | 3 |

For $`\sqrt[3]{2}`$, Eisenstein with 2 shows that $`x^3 - 2`$ is irreducible. So $`1, \sqrt[3]{2}, \sqrt[3]{4}`$ is a basis, and you can't leave out $`\sqrt[3]{4}`$.

## Find the polynomial

What's the minimal polynomial of $`z = 1 + \sqrt{3}`$? Get the root alone, and square it: $`z - 1 = \sqrt{3}`$, so $`z^2 - 2z + 1 = 3`$. That's $`x^2 - 2x - 2`$. Its zeros aren't fractions, so it's irreducible.

## Numbers without any polynomial

Some numbers aren't a zero of any polynomial with fractions. They're called **transcendental**. $`\pi`$ is one, and so is $`e`$. It's hard to prove, but there's a surprise: almost all real numbers are like that. You can put all polynomials in a list, one after the other, but [DM30](/tracks/discrete-math/dm30-more-than-endless) showed that you can't do it with the real numbers.

> [!PITFALL]
> "Has a root sign" doesn't mean "degree 2 or more". $`\sqrt{9}`$ has the degree 1. First simplify.

> [!TIP]
> `minimal(1 + sqrt(3))` ([try it](/math#minimal%281%20%2B%20sqrt%283%29%29)) finds the polynomial, for any sum and product of roots.

## Practice

What's the degree of the number over $`\mathbb{Q}`$?

1. $`\sqrt{7}`$
2. $`\sqrt[3]{5}`$
3. $`\sqrt{16}`$
4. $`\sqrt[7]{2}`$

And now:

5. What's the minimal polynomial of $`2 + \sqrt{5}`$?
6. What's the minimal polynomial of $`3i`$?
7. Write $`\frac{1}{2 + \sqrt{3}}`$ in the form $`a + b\sqrt{3}`$.
8. Is $`\pi`$ in a field with a finite degree over $`\mathbb{Q}`$?
9. $`w`$ is a fifth root of 1, but not 1. Its polynomial is $`x^4 + x^3 + x^2 + x + 1`$. What's $`w^{12} + w^7`$ in the form $`c \cdot w^k`$ with $`k`$ from 0 to 4?

:::solution Answers
1. $`2`$. $`x^2 - 7`$.
2. $`3`$. $`x^3 - 5`$.
3. $`1`$. It's 4.
4. $`7`$. $`x^7 - 2`$, by Eisenstein.
5. $`x^2 - 4x - 1`$. $`(z - 2)^2 = 5`$.
6. $`x^2 + 9`$. $`(3i)^2 = -9`$.
7. $`2 - \sqrt{3}`$. $`(2 + \sqrt{3})(2 - \sqrt{3}) = 4 - 3 = 1`$.
8. No. Its powers 1, $`\pi`$, $`\pi^2`$ and so on would be too many for a finite basis. So some mix would be 0, and that's a polynomial.
9. $`2w^2`$. $`w^5 = 1`$, so both are $`w^2`$.
:::

## Self-check

> [!CHECK]
> - What's $`\mathbb{Q}(a)`$?
> - Why is a minimal polynomial irreducible?
> - What does the degree of a field count?
