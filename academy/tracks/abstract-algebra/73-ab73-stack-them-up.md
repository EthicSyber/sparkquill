---
title: "AB73: Stack them up"
group: "Unit 5: Fields and codes"
summary: Add √2, then √3. The degrees multiply, and that simple rule rules out a lot of numbers.
---
## What you'll learn

- how the degree of a tower of fields works
- which numbers can't be in a field
- why sums and products of roots always have a polynomial

## Two steps

Start with $`\mathbb{Q}`$, and add $`\sqrt{2}`$. The degree is 2. Now add $`\sqrt{3}`$ to that. Is it already there? If $`\sqrt{3} = a + b\sqrt{2}`$, then $`3 = a^2 + 2b^2 + 2ab\sqrt{2}`$. So $`ab = 0`$, and 3 or $`\frac{3}{2}`$ would be the square of a fraction. No.

So $`\sqrt{3}`$ is new, and the second step has the degree 2, too. Every number is $`u + v\sqrt{3}`$ with $`u`$ and $`v`$ from $`\mathbb{Q}(\sqrt{2})`$. Write both out:

```math
a + b\sqrt{2} + c\sqrt{3} + d\sqrt{6}
```

That's a basis of $`2 \cdot 2 = 4`$ numbers: $`1, \sqrt{2}, \sqrt{3}, \sqrt{6}`$.

> [!NOTE]
> **Tower rule:** if $`K`$ is inside $`L`$ and $`L`$ is inside $`M`$, then $`[M : K] = [M : L] \cdot [L : K]`$.

> **Why?** Take a basis $`u_1, u_2`$ and so on of $`M`$ over $`L`$, and a basis $`v_1, v_2`$ and so on of $`L`$ over $`K`$. Every number of $`M`$ is a mix of the $`u_i`$ with numbers from $`L`$, and those are mixes of the $`v_j`$. So the products $`u_iv_j`$ are enough. And if a mix of them is 0, all numbers in front of the $`u_i`$ are 0, and then all in front of the $`v_j`$. ∎

## One number is enough

Take $`z = \sqrt{2} + \sqrt{3}`$. Then $`z^2 = 5 + 2\sqrt{6}`$, so $`(z^2 - 5)^2 = 24`$:

```math
z^4 - 10z^2 + 1 = 0
```

This polynomial is irreducible, so $`\mathbb{Q}(z)`$ has the degree 4. It's inside $`\mathbb{Q}(\sqrt{2}, \sqrt{3})`$, which has the degree 4, too. So they're the same field!

## What can't be there

If $`a`$ is in $`L`$, then $`\mathbb{Q}(a)`$ is a floor of the tower between $`\mathbb{Q}`$ and $`L`$.

> [!NOTE]
> The degree of a number in $`L`$ divides the degree of $`L`$.

So $`\sqrt[3]{2}`$ can't be written with square roots, no matter how many you use and how you nest them. Each new square root multiplies the degree by 1 or 2. You get 1, 2, 4, 8 and so on, and 3 divides none of them.

## Everything stays algebraic

A number is **algebraic** if it's a zero of a polynomial with fractions. Let $`a`$ and $`b`$ be algebraic. $`\mathbb{Q}(a, b)`$ has a finite degree $`n`$. Take any number $`c`$ in it, such as $`a + b`$, $`ab`$ or $`\frac{a}{b}`$. The $`n + 1`$ powers $`1, c, c^2`$ up to $`c^n`$ can't all be independent. So some mix is 0, and that's a polynomial for $`c`$.

> [!NOTE]
> The algebraic numbers are a field.

So $`\sqrt{2} + \sqrt[3]{5} \cdot i`$ has a polynomial, and you know it without finding it.

> [!PITFALL]
> The degrees of two numbers don't always multiply. $`\sqrt{2}`$ and $`\sqrt{8}`$ have the degree 2 each, but $`\sqrt{8} = 2\sqrt{2}`$, so the field with both only has the degree 2. If the degrees share no factor, they do multiply.

> [!TIP]
> `minimal(sqrt(2) + sqrt(3))` ([try it](/math#minimal%28sqrt%282%29%20%2B%20sqrt%283%29%29)) gives the polynomial of degree 4.

## Practice

What's the degree over $`\mathbb{Q}`$?

1. $`\mathbb{Q}(\sqrt{2}, \sqrt{5})`$
2. $`\mathbb{Q}(\sqrt{2}, \sqrt{3}, \sqrt{6})`$
3. $`\mathbb{Q}(\sqrt{2}, \sqrt{3}, \sqrt{5})`$
4. $`\mathbb{Q}(\sqrt{2}, \sqrt[3]{2})`$

And now:

5. Can a field with the degree 6 have a number with the degree 4 in it?
6. $`L`$ has the degree 5 over $`\mathbb{Q}`$. How many fields are strictly between them?
7. What's $`(\sqrt{3} + \sqrt{7})^2`$ in the form $`a + b\sqrt{21}`$?
8. What's the minimal polynomial of $`\sqrt{3} + \sqrt{7}`$?
9. Is $`\sqrt[3]{2}`$ in $`\mathbb{Q}(\sqrt{2}, \sqrt{3}, \sqrt{5}, \sqrt{7})`$?

:::solution Answers
1. $`4`$. $`2 \cdot 2 = 4`$.
2. $`4`$. $`\sqrt{6} = \sqrt{2} \cdot \sqrt{3}`$ is already there.
3. $`8`$. $`2 \cdot 2 \cdot 2 = 8`$.
4. $`6`$. 2 and 3 both divide it, and it's at most 6.
5. No. 4 doesn't divide 6.
6. $`0`$. 5 is a prime number.
7. $`10 + 2\sqrt{21}`$. $`3 + 7 + 2\sqrt{21}`$.
8. $`x^4 - 20x^2 + 16`$. $`(z^2 - 10)^2 = 84`$.
9. No. The degree is a power of 2.
:::

## Self-check

> [!CHECK]
> - What does the tower rule say?
> - Why can't $`\sqrt[3]{2}`$ be made of square roots?
> - Why is the sum of two algebraic numbers algebraic?
