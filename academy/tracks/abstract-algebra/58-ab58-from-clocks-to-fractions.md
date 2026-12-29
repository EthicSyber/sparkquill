---
title: "AB58: From clocks to fractions"
group: "Unit 4: Rings and polynomials"
summary: Is a polynomial irreducible over the fractions? There are infinitely many numbers to try, but one look at a clock can be enough.
---
## What you'll learn

- why whole numbers are enough for factors over the fractions
- how a clock can prove that there are no factors
- how Eisenstein's test works

## Only whole numbers

Take a polynomial with whole numbers whose numbers share no factor, such as $`6x^2 - x - 2`$. Over the fractions, it could split in strange ways, such as $`(4x + 2)(\frac{3}{2}x - 1)`$. But you can always move the denominators away: $`(2x + 1)(3x - 2)`$.

> [!NOTE]
> **Gauss's lemma:** if a polynomial with whole numbers splits over $`\mathbb{Q}`$, it also splits into factors of the same degrees with whole numbers.

> **Why?** The key: if the numbers of $`g`$ share no prime, and the numbers of $`h`$ don't either, the same is true for $`gh`$. Suppose that a prime $`p`$ divides all numbers of $`gh`$. On the clock $`Z_p`$, $`gh = 0`$, but $`g`$ and $`h`$ aren't. But $`Z_p[x]`$ has no zero divisors. So pull all denominators and shared factors out of the two factors. What's in front has to be 1 or $`-1`$, and whole factors are left. ∎

It follows what you know from [AT25](/tracks/algebra-2/at25-find-them-all): a zero $`\frac{r}{s}`$ in lowest terms gives the factor $`sx - r`$. So $`r`$ divides the last number, and $`s`$ the first one.

## Look at a clock

If $`f = gh`$ with whole numbers, then it's also true on every clock. Turn that around:

> [!NOTE]
> If $`f`$ is irreducible over $`Z_p`$, and $`p`$ doesn't divide the first number, then $`f`$ is irreducible over $`\mathbb{Q}`$.

**An example.** $`x^3 + 5x^2 - 8x + 7`$. On $`Z_2`$, that's $`x^3 + x^2 + 1`$, and it's in the table of the last lesson. So it's irreducible, and you didn't try a single fraction.

## Eisenstein's test

> [!NOTE]
> Let a prime $`p`$ divide all numbers of $`f`$ except the first one, and let $`p^2`$ not divide the last one. Then $`f`$ is irreducible over $`\mathbb{Q}`$.

> **Why?** Suppose that $`f = gh`$. On $`Z_p`$, only $`ax^n`$ is left of $`f`$. So $`g`$ and $`h`$ are only $`bx^k`$ and $`cx^m`$ there. So $`p`$ divides the last number of both, and $`p^2`$ divides the last number of $`f`$. But it doesn't. ∎

So $`x^5 - 6x + 3`$ is irreducible, with $`p = 3`$. And $`x^n - 2`$ is irreducible for every $`n`$. So there are irreducible polynomials of every degree over $`\mathbb{Q}`$.

Sometimes you have to move the polynomial first. For $`x^4 + x^3 + x^2 + x + 1`$, no prime works. But put in $`x + 1`$ for $`x`$. That's allowed, because factors of one give factors of the other:

```math
x^4 + 5x^3 + 10x^2 + 10x + 5
```

Now 5 works.

> [!PITFALL]
> If $`f`$ splits on a clock, that says nothing. $`x^4 + 1`$ splits on **every** clock $`Z_p`$, and it's still irreducible over $`\mathbb{Q}`$. Put in $`x + 1`$, and use Eisenstein with 2.

> [!TIP]
> `irreducible(x^4 + x^3 + x^2 + x + 1)` ([try it](/math#irreducible%28x%5E4%20%2B%20x%5E3%20%2B%20x%5E2%20%2B%20x%20%2B%201%29)) gives the answer with a proof. It tries Eisenstein first, also with $`x + 1`$ and its neighbors, and then the clocks.

## Practice

Is it irreducible over $`\mathbb{Q}`$?

1. $`x^4 + 10x + 5`$
2. $`x^2 - 5x + 6`$
3. $`x^3 + x + 1`$
4. $`x^4 + 4`$
5. $`2x^3 + 7x^2 - 14x + 21`$

And now:

6. For $`x^6 + 12x + 6`$, two primes divide 12 and 6. For how many of them does Eisenstein's test work?
7. What's the only positive zero of $`2x^3 - x^2 + 2x - 1`$? Write a fraction.
8. How many fractions could be a zero of $`2x^3 + x + 3`$, if you only look at the first and the last number?
9. Can a polynomial of degree 5 be irreducible over $`\mathbb{R}`$?

:::solution Answers
1. Yes. Eisenstein with 5.
2. No. $`(x - 2)(x - 3)`$.
3. Yes. It's irreducible over $`Z_2`$. Or: neither 1 nor $`-1`$ is a zero.
4. No. $`(x^2 + 2x + 2)(x^2 - 2x + 2)`$, though it has no real zero.
5. Yes. Eisenstein with 7: it doesn't divide 2, and 49 doesn't divide 21.
6. $`2`$. 2 and 3 divide everything after the first number, and neither 4 nor 9 divides 6.
7. $`\frac{1}{2}`$. $`2 \cdot \frac{1}{8} - \frac{1}{4} + 1 - 1 = 0`$.
8. $`8`$. $`1, 3, \frac{1}{2}, \frac{3}{2}`$ and their opposites.
9. No. Every polynomial of odd degree has a real zero, so there's a factor of degree 1.
:::

## Self-check

> [!CHECK]
> - What does Gauss's lemma save you?
> - What can a clock prove, and what can't it prove?
> - Which three things does Eisenstein's test check?
