---
title: "AB75: Swap the zeros"
group: "Unit 5: Fields and codes"
summary: √2 and −√2 follow the same rules, so you can swap them and nobody notices. How many such swaps does an equation have?
---
## What you'll learn

- what a symmetry of a field is
- why it can only mix the zeros of a polynomial
- what the Galois group of an equation is

## Nobody notices

In $`\mathbb{Q}(\sqrt{2})`$, replace every $`\sqrt{2}`$ by $`-\sqrt{2}`$. So $`a + b\sqrt{2}`$ becomes $`a - b\sqrt{2}`$. All sums and products stay right. If somebody swaps the two overnight, you can't find out by calculating.

> [!NOTE]
> An **automorphism** of a field $`L`$ is a map from $`L`$ to itself that keeps plus and times and hits every member once.

Fractions never move: 1 goes to 1, so $`1 + 1`$ goes to $`1 + 1`$, and so on. Here's the key: let $`f`$ be a polynomial with fractions, and $`f(a) = 0`$. An automorphism $`s`$ doesn't change the numbers of $`f`$, so $`f(s(a)) = 0`$.

> [!NOTE]
> An automorphism sends each zero of a polynomial over $`\mathbb{Q}`$ to a zero of the same polynomial.

You've seen it with the twins in [AB67](/tracks/abstract-algebra/ab67-a-field-in-a-field). There, the Frobenius map moved the zeros.

## The group of an equation

Take all zeros of a polynomial $`f`$, and the smallest field $`L`$ with all of them in it, the **splitting field**. The automorphisms of $`L`$ are a group, because you can do two in a row, and undo each one. It's the **Galois group** of $`f`$. Each automorphism is a permutation of the zeros, and that permutation says everything.

> [!NOTE]
> The Galois group of $`f`$ has exactly $`[L : \mathbb{Q}]`$ members.

**Two square roots.** $`f = (x^2 - 2)(x^2 - 3)`$ has the zeros $`\pm\sqrt{2}`$ and $`\pm\sqrt{3}`$. Each root can change its sign alone. That's 4 automorphisms, and each one undoes itself: $`Z_2 \times Z_2`$. And $`[L : \mathbb{Q}] = 4`$. It fits.

**A cube root.** $`f = x^3 - 2`$ has the zeros $`a`$, $`aw`$ and $`aw^2`$, with $`a = \sqrt[3]{2}`$ and a third root of one, $`w = \frac{-1 + i\sqrt{3}}{2}`$. $`\mathbb{Q}(a)`$ has the degree 3 and only real numbers. So $`w`$ is new, and it has the degree 2. Together: $`3 \cdot 2 = 6`$. There are only 6 permutations of three zeros, so all of them are allowed. The group is $`S_3`$.

**Fifth roots of one.** $`f = x^4 + x^3 + x^2 + x + 1`$ has the zeros $`w, w^2, w^3`$ and $`w^4`$. If you know where $`w`$ goes, you know everything. $`w \to w^k`$ has 4 choices, and doing two of them multiplies the exponents. So the group is $`U_5`$, a clock with 4 hours. You can't mix these zeros freely: $`w^2`$ is always the square of $`w`$.

## All or not all

The group is small if the zeros depend on each other a lot. It's all of $`S_n`$ if they have nothing to do with each other. So the group measures how hard an equation is. Évariste Galois had this idea in 1830, when he was 18.

For degree 3, there's a quick test. If $`f = x^3 + px + q`$ is irreducible, its group is $`Z_3`$ if $`-4p^3 - 27q^2`$ is a square, and $`S_3`$ if not. For $`x^3 - 3x + 1`$, it's $`108 - 27 = 81 = 9^2`$, so the group is $`Z_3`$.

> [!PITFALL]
> $`\mathbb{Q}(\sqrt[3]{2})`$ alone has only one automorphism, because the other two zeros aren't in it. You need the splitting field.

> [!TIP]
> `galois(x^3 - 2)` ([try it](/math#galois%28x%5E3%20-%202%29)) finds the group up to degree 5, and `splittypes(x^3 - 2)` ([try it](/math#splittypes%28x%5E3%20-%202%29)) shows its traces on many clocks.

## Practice

How many members does the Galois group have?

1. $`x^2 - 5`$
2. $`x^3 - 5`$
3. $`x^3 - 3x + 1`$
4. $`x^4 + x^3 + x^2 + x + 1`$
5. $`(x^2 - 2)(x^2 - 8)`$

And now:

6. An automorphism sends $`\sqrt{2}`$ to $`-\sqrt{2}`$ and $`\sqrt{3}`$ to itself. Where does $`\sqrt{6}`$ go?
7. How many automorphisms does $`\mathbb{Q}(\sqrt[3]{5})`$ have?
8. What's $`-4p^3 - 27q^2`$ for $`x^3 - 2`$?
9. The polynomial of degree 6 for the seventh roots of one has the zeros $`w`$ to $`w^6`$. How many members does its group have?

:::solution Answers
1. $`2`$. $`\sqrt{5}`$ can change its sign.
2. $`6`$. As for $`x^3 - 2`$.
3. $`3`$. 81 is a square.
4. $`4`$. One for each place where $`w`$ can go.
5. $`2`$. $`\sqrt{8} = 2\sqrt{2}`$, so there's only one square root to choose.
6. $`-\sqrt{6}`$. $`\sqrt{6} = \sqrt{2} \cdot \sqrt{3}`$.
7. $`1`$. The other zeros aren't real.
8. $`-108`$. $`-27 \cdot 4 = -108`$.
9. $`6`$. $`\varphi(7) = 6`$.
:::

## Self-check

> [!CHECK]
> - Why does an automorphism send zeros to zeros?
> - What's a splitting field?
> - Why does $`x^3 - 2`$ have a larger group than $`x^3 - 3x + 1`$?
