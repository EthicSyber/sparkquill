---
title: "AB59: Two ways apart"
group: "Unit 4: Rings and polynomials"
summary: 6 is 2 times 3, and nothing else. But add the square root of -5 to the whole numbers, and there's a second way.
---
## What you'll learn

- a ring in which factors aren't unique
- the difference between irreducible and prime
- why this mistake changed mathematics

## A small ring

Take all numbers $`a + b\sqrt{-5}`$ with whole $`a`$ and $`b`$. That's the ring $`\mathbb{Z}[\sqrt{-5}]`$. It has a norm, too: $`N(a + b\sqrt{-5}) = a^2 + 5b^2`$, and norms multiply as in [AB51](/tracks/abstract-algebra/ab51-whole-numbers-with-i). Its only units are 1 and $`-1`$.

Now factor 6:

```math
6 = 2 \cdot 3 = (1 + \sqrt{-5})(1 - \sqrt{-5})
```

Can you split the factors further, until both ways meet? The norms are 4, 9, 6 and 6. A real factor of one of them would have the norm 2 or 3. But $`a^2 + 5b^2 = 2`$ has no solution, and $`a^2 + 5b^2 = 3`$ has none, either. So nothing splits. These are two truly different ways.

## Irreducible isn't prime

> [!NOTE]
> Take a member $`p`$ of an integral domain that isn't 0 and isn't a unit.
>
> - $`p`$ is **irreducible** if $`p = ab`$ only works when $`a`$ or $`b`$ is a unit.
> - $`p`$ is **prime** if it divides $`a`$ or $`b`$ whenever it divides $`ab`$.

In $`\mathbb{Z}`$, nobody needs two words. Here, you do. 2 is irreducible. But it divides $`(1 + \sqrt{-5})(1 - \sqrt{-5}) = 6`$, and neither of the two factors, because $`\frac{1 + \sqrt{-5}}{2}`$ isn't in the ring. So 2 isn't prime.

> [!NOTE]
> - A prime member is always irreducible.
> - If every irreducible member is prime, factors are unique.

> **Why?** Let $`p`$ be prime and $`p = ab`$. Then it divides one of them, say $`a = pc`$. So $`p = pcb`$, and $`1 = cb`$. So $`b`$ is a unit. For the second one, take two ways to factor a number. The first prime of one way divides a factor of the other way, and because that one is irreducible, they're the same up to a unit. Cancel, and go on. ∎

A ring with unique factors is called a **unique factorization domain**. Every Euclidean ring is one: $`\mathbb{Z}`$, $`\mathbb{Z}[i]`$ and the polynomials over a field. So in $`\mathbb{Z}[\sqrt{-5}]`$, no way to divide with a small rest can exist.

## A famous mistake

In 1847, Gabriel Lamé told the academy in Paris that he had proved Fermat's last theorem: $`x^n + y^n = z^n`$ has no solution with positive whole numbers for $`n > 2`$. He had split $`x^n + y^n`$ into factors, in a ring like these. Joseph Liouville asked at once whether factors are unique there. They aren't, for example for $`n = 23`$.

Ernst Kummer had already seen that, and he found a way to repair it for many $`n`$. He calculated with "ideal numbers" that aren't there. From them came the ideals of the next lesson. The full theorem was only proved in 1994, by Andrew Wiles.

> [!PITFALL]
> $`6 = 2 \cdot 3 = (-2) \cdot (-3)`$ isn't a second way. Factors that differ only by a unit count as the same.

> [!TIP]
> In $`\mathbb{Z}[i]`$, both ways always meet: `gaussfactor(6)` ([try it](/math#gaussfactor%286%29)).

## Practice

Work in $`\mathbb{Z}[\sqrt{-5}]`$.

1. What's the norm of $`3 + 2\sqrt{-5}`$?
2. What's $`(2 + \sqrt{-5})(2 - \sqrt{-5})`$?
3. Is 3 irreducible?
4. Is 3 prime?
5. Is 29 irreducible?
6. How many members have the norm 9?

And now:

7. Is $`x`$ irreducible in $`\mathbb{Q}[x]`$?
8. Is every irreducible number of $`\mathbb{Z}`$ a prime?
9. In $`\mathbb{Z}[\sqrt{-3}]`$, $`4 = 2 \cdot 2 = (1 + \sqrt{-3})(1 - \sqrt{-3})`$. What's the norm of all four factors, if it's $`a^2 + 3b^2`$?

:::solution Answers
1. $`29`$. $`9 + 5 \cdot 4 = 29`$.
2. $`9`$. $`4 + 5 = 9`$. That's $`3 \cdot 3`$, so 9 has two ways as well.
3. Yes. A real factor would have the norm 3.
4. No. It divides $`(1 + \sqrt{-5})(1 - \sqrt{-5}) = 6`$, but neither factor.
5. No. $`29 = (3 + 2\sqrt{-5})(3 - 2\sqrt{-5})`$.
6. $`6`$. 3, $`-3`$, and $`\pm 2 \pm \sqrt{-5}`$.
7. Yes. Its degree is 1.
8. Yes. $`\mathbb{Z}`$ is Euclidean, so irreducible and prime are the same.
9. $`4`$. $`2^2 = 4`$ and $`1 + 3 = 4`$. The norm 2 is impossible, so none of them splits.
:::

## Self-check

> [!CHECK]
> - How do you prove that 2 doesn't split in $`\mathbb{Z}[\sqrt{-5}]`$?
> - What's the difference between irreducible and prime?
> - What do Euclidean rings always have?
