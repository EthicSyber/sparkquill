---
title: "NM26: One zero at a time"
group: "Unit 2: Solving equations step by step"
summary: Find a zero, take it out of the polynomial, and look for the next one.
---
## What you'll learn

- how to take a zero out of a polynomial
- why you should polish at the end
- why polynomials can be terribly touchy

## Take it out

$`f(x) = x^3 - 6x^2 + 11x - 6`$ has three zeros. Newton's method finds one of them, say 1. If you start again, how do you make sure that you don't get 1 again?

Take it out. If 1 is a zero, the polynomial can be divided by $`x - 1`$. Horner's way from [NM14](/tracks/numerical-methods/nm14-fewer-steps) does that in passing:

| Coefficient | Times 1 | Sum |
|---|---|---|
| $`1`$ | | $`1`$ |
| $`-6`$ | $`1`$ | $`-5`$ |
| $`11`$ | $`-5`$ | $`6`$ |
| $`-6`$ | $`6`$ | $`0`$ |

The last sum is the value, and it's 0. The other sums are the coefficients of what's left:

```math
x^3 - 6x^2 + 11x - 6 = (x - 1)(x^2 - 5x + 6)
```

Now look for a zero of $`x^2 - 5x + 6`$. It's one degree smaller, and 1 is gone. This is called **deflation**: you let the air out.

At the end, there's a quadratic, and for that, you've got a formula. Here, the zeros are 2 and 3.

## Polish at the end

A computer never finds exactly 1. It finds 1.0000000001 or so. Then the polynomial that's left is a little bit wrong, too, and so is its zero. The next one is found from two wrong polynomials, and so on.

The cure is cheap. Use the zeros of the small polynomials only as **guesses**. Then take one or two Newton steps with the **original** polynomial. This is called polishing.

> **Deflate to find the zeros. Polish them with the polynomial that you started with.**

It also helps to begin with the zero of the smallest size. Then the errors stay smaller.

## A famous shock

In 1963, James Wilkinson looked at a harmless polynomial. Its zeros are the numbers from 1 to 20:

```math
(x - 1)(x - 2)(x - 3) \cdots (x - 20)
```

If you multiply it out, the coefficient of $`x^{19}`$ is $`-210`$. He changed it by a tiny bit, by $`2^{-23}`$. That's about 0.0000001. The zero at 20 moved to 20.85. And ten of the zeros weren't real anymore: 16 and 17, for example, turned into $`16.73 \pm 2.81i`$.

The zeros weren't hard to find. The **question** was touchy, as in [NM11](/tracks/numerical-methods/nm11-touchy-questions). The coefficients just aren't a good way to store this polynomial. That's why good programs don't look for the zeros of a polynomial in this way if they can avoid it. They turn the question into one about the eigenvalues of a matrix.

> [!PITFALL]
> If the last sum isn't 0, your number isn't a zero. The other sums are still useful, but there's a rest: $`f(x) = (x - r) \cdot q(x) + f(r)`$.

> [!TIP]
> `deflate(x^3 - 6x^2 + 11x - 6, 1)` ([try it](/math#deflate%28x%5E3%20-%206x%5E2%20%2B%2011x%20-%206%2C%201%29)) makes the table and gives you the polynomial that's left.

## Practice

1. $`x^3 - 7x + 6`$ has the zero 1. What's left is $`x^2 + x + c`$. What's $`c`$?
2. What's the larger one of the other two zeros?
3. $`x^2 - 9x + 14`$ has the zero 2. What's the other one?
4. $`2x^2 - 5x + 3`$ has the zero 1. What's the other one?
5. $`x^3 - 8`$ has the zero 2. What's left?
6. You divide $`x^2 + 1`$ by $`x - 3`$. What's the rest?
7. A polynomial of degree 6 has lost 4 of its zeros. What's the degree of what's left?
8. After the deflation, you have the guess 2.1 for a zero of $`x^2 - 4`$. Take one step to polish it. Give 4 places after the point.
9. The sum of the numbers from 1 to 20 is the size of the coefficient of $`x^{19}`$. How large is it?

:::solution Answers
1. $`-6`$. The sums are 1, 1, $`-6`$ and 0.
2. $`2`$. $`x^2 + x - 6 = (x - 2)(x + 3)`$
3. $`7`$. What's left is $`x - 7`$.
4. $`\frac{3}{2}`$. What's left is $`2x - 3`$.
5. $`x^2 + 2x + 4`$. The sums are 1, 2, 4 and 0.
6. $`10`$. That's the value at 3.
7. $`2`$. Now the formula can do the rest.
8. $`2.0024`$. $`\frac{1}{2} (2.1 + \frac{4}{2.1}) \approx 2.0024`$
9. $`210`$. $`\frac{20 \cdot 21}{2}`$
:::

## Self-check

> [!CHECK]
> - What do the sums in Horner's way tell you?
> - Why do you polish with the original polynomial?
> - What did Wilkinson's polynomial show?

## Checkpoint

One equation is solved. Real problems often have thousands, with thousands of unknowns. Most of them are linear, and you know how to solve those. But a computer rounds, and that can ruin it all. [NM27](/tracks/numerical-methods/nm27-swap-before-you-divide).
