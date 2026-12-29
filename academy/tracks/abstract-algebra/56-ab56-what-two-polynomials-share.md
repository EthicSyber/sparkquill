---
title: "AB56: What two polynomials share"
group: "Unit 4: Rings and polynomials"
summary: Euclid's old method doesn't care whether you divide numbers or polynomials. It finds common factors without factoring anything.
---
## What you'll learn

- how to find the greatest common divisor of two polynomials
- how to write it as a mix of the two
- how to find factors that come twice

## Divide again and again

What do $`x^4 - 1`$ and $`x^3 + x^2 + x + 1`$ share? You could factor both. But Euclid doesn't need factors. Divide, and go on with the rest, as in [AB52](/tracks/abstract-algebra/ab52-divide-them-anyway):

```math
x^4 - 1 = (x - 1)(x^3 + x^2 + x + 1) + 0
```

That was quick: the second one divides the first. Now try $`x^3 - 1`$ and $`x^2 + 2x - 3`$ over the fractions:

```math
x^3 - 1 = (x - 2)(x^2 + 2x - 3) + (7x - 7)
```

```math
x^2 + 2x - 3 = \frac{1}{7}(x + 3)(7x - 7) + 0
```

The last rest that isn't 0 is $`7x - 7`$. In $`\mathbb{Q}[x]`$, 7 is a unit, so you can take $`x - 1`$ just as well. A polynomial that starts with 1 is called **monic**. The greatest common divisor is always given as a monic one, so that there's only one.

## Back up

As with numbers in [DM68](/tracks/discrete-math/dm68-two-jugs-of-water), you can go back and mix:

```math
x - 1 = \frac{1}{7}(x^3 - 1) - \frac{1}{7}(x - 2)(x^2 + 2x - 3)
```

> [!NOTE]
> Over a field, for all polynomials $`f`$ and $`g`$ that aren't both 0, there are polynomials $`s`$ and $`t`$ with $`sf + tg = \gcd(f, g)`$.

If they share no factor, that's $`sf + tg = 1`$. This one line does a lot of work in the lessons to come.

And as for $`\mathbb{Z}[i]`$: polynomials over a field are products of irreducible ones, in only one way, up to the order and up to numbers in front.

## Twice the same factor

Is there a factor that comes twice in $`f = x^3 - 3x + 2`$? If $`f = (x - a)^2 \cdot q`$, the product rule from [calculus](/tracks/calculus) shows that $`x - a`$ also divides the derivative $`f'`$. So look at what $`f`$ and $`f'`$ share.

Here, $`f' = 3x^2 - 3`$, and $`\gcd(f, f') = x - 1`$. So $`x - 1`$ comes twice: $`f = (x - 1)^2(x + 2)`$.

You don't need limits for that. Over any field, just say that the derivative of $`x^n`$ is $`nx^{n-1}`$, and the product rule is true.

> [!NOTE]
> A polynomial has a factor that comes more than once exactly if it shares a factor with its derivative.

Over a clock, one thing is strange. Over $`Z_3`$, the derivative of $`x^3 + 1`$ is $`3x^2 = 0`$. Then $`f`$ shares all of itself with $`f'`$. And indeed, $`x^3 + 1 = (x + 1)^3`$.

> [!PITFALL]
> The derivative can be 0 even if the polynomial isn't a number. Over $`Z_p`$, that happens for all polynomials in $`x^p`$.

> [!TIP]
> `gcdmod(x^4 - 1, x^3 + x, Z_3)` ([try it](/math#gcdmod%28x%5E4%20-%201%2C%20x%5E3%20%2B%20x%2C%20Z_3%29)) shows the way down and the mix. For fractions, `polydiv(x^3 - 1, x^2 + 2x - 3)` ([try it](/math#polydiv%28x%5E3%20-%201%2C%20x%5E2%20%2B%202x%20-%203%29)) does one step.

## Practice

What's the greatest common divisor, as a monic polynomial?

1. $`x^2 - 4`$ and $`x^2 - 5x + 6`$ over $`\mathbb{Q}`$
2. $`2x + 4`$ and $`x^2 - 4`$ over $`\mathbb{Q}`$
3. $`x^2 + 1`$ and $`x + 1`$ over $`Z_2`$
4. $`x^2 + 1`$ and $`x^3 + 2x + 2`$ over $`Z_3`$
5. $`x^6 - 1`$ and $`x^4 - 1`$ over $`\mathbb{Q}`$

And now:

6. Which zero of $`x^3 - 5x^2 + 8x - 4`$ comes twice?
7. What's the derivative of $`x^5 + x^2`$ over $`Z_5`$?
8. Does $`x^4 + x + 1`$ have a factor over $`Z_2`$ that comes twice?
9. $`\gcd(f, g) = 1`$. How many zeros do $`f`$ and $`g`$ share?

:::solution Answers
1. $`x - 2`$. $`(x - 2)(x + 2)`$ and $`(x - 2)(x - 3)`$.
2. $`x + 2`$. $`2x + 4 = 2(x + 2)`$, and 2 is a unit.
3. $`x + 1`$. $`x^2 + 1 = (x + 1)^2`$ over $`Z_2`$.
4. $`1`$. $`x^3 + 2x + 2 = x(x^2 + 1) + x + 2`$, and $`x^2 + 1 = (x + 1)(x + 2) + 2`$.
5. $`x^2 - 1`$. As with exponents: 6 and 4 share 2.
6. $`2`$. The derivative is $`3x^2 - 10x + 8 = (3x - 4)(x - 2)`$, and $`f(2) = 0`$.
7. $`2x`$. $`5x^4`$ is 0.
8. No. The derivative is $`4x^3 + 1 = 1`$, and it shares nothing.
9. $`0`$. A common zero $`a`$ would give the common factor $`x - a`$.
:::

## Self-check

> [!CHECK]
> - What does Euclid's method need from a ring?
> - Why do you take the monic one?
> - How do you find a double factor without factoring?
