---
title: "AT25: Find all of them"
group: "Unit 3: Polynomials, fractions and roots"
summary: Try, divide, and go on with what's left. At two, the formula takes over.
---
## What you'll learn

- how to find every zero of a polynomial, complex ones included
- how to use a zero you've been given
- what to do when only even powers appear

## The plan

1. **Count.** The degree says how many zeros you're looking for ([AT22](/tracks/algebra-2/at22-count-the-zeros)).
2. **Try** the numbers that are possible: divisors of the constant over divisors of the leading coefficient ([AL55](/tracks/algebra/al55-find-a-zero-first)).
3. **Divide** as soon as you've found one. Go on with the quotient, not with the old polynomial.
4. When the degree is down to **2**, use the quadratic formula ([AT18](/tracks/algebra-2/at18-every-quadratic-has-a-solution)).

*Find every zero of $`x^4 - 2x^3 + x^2 + 8x - 20`$.* There are four. Possible are 1, 2, 4, 5, 10, 20 and their negatives. 1 gives -12. Try 2:

```text
2 |  1   -2    1    8  -20
  |       2    0    2   20
  ------------------------
     1    0    1   10    0
```

It's a zero. Go on with $`x^3 + x + 10`$. All its coefficients are positive, so no positive number can be a zero. Try -2:

```text
-2 |  1    0    1   10
   |      -2    4  -10
   -------------------
      1   -2    5    0
```

That leaves $`x^2 - 2x + 5`$, and there you complete the square:

```math
\begin{aligned}
x^2 - 2x + 5 &= 0 \\
(x - 1)^2 &= -4 \\
x &= 1 \pm 2i
\end{aligned}
```

So the four zeros are 2, -2, $`1 + 2i`$ and $`1 - 2i`$.

> [!PITFALL]
> A number that worked can work again. Test it on the quotient before you cross it off. And don't stop at the real zeros when the question says "every zero".

## When you know a complex one

*$`x^3 - 5x^2 + 8x - 6`$ has the zero $`1 + i`$. Find the others.* The coefficients are real, so $`1 - i`$ is a zero, too. The two belong to the equation $`x^2 - 2x + 2 = 0`$ ([AT21](/tracks/algebra-2/at21-zeros-in-pairs)), so $`x^2 - 2x + 2`$ is a factor. Divide by it:

```math
x^3 - 5x^2 + 8x - 6 = (x^2 - 2x + 2)(x - 3)
```

The third zero is 3. You can see it without the division, too: the constants have to give $`2 \cdot (-3) = -6`$.

## Only even powers

*Find every zero of $`x^4 - x^2 - 12`$.* There's no $`x^3`$ and no $`x`$. So it's a quadratic in disguise. Write $`u`$ for $`x^2`$:

```math
u^2 - u - 12 = (u - 4)(u + 3)
```

So $`x^2 = 4`$ or $`x^2 = -3`$. The zeros are 2, -2, $`i\sqrt{3}`$ and $`-i\sqrt{3}`$.

> [!NOTE]
> Sometimes no number on the list works. For degree 3 and 4 there are formulas, but they're so long that hardly anybody uses them. From degree 5 on, there can't be one: Niels Henrik Abel proved that in 1824. Then you find decimals. `zeros(x^5 - x - 1)` in the [math tools](/math) does it.

## Practice

Find every zero, complex ones included.

1. Find every zero of $`x^3 - 3x^2 + 4x - 12`$.
2. Find every zero of $`x^3 - 8`$.
3. Find every zero of $`x^3 - x^2 - 7x + 15`$.
4. Find every zero of $`x^3 - 5x^2 + 17x - 13`$.
5. Find every zero of $`2x^3 - 3x^2 + 8x - 12`$.
6. Find every zero of $`x^4 + 5x^2 + 4`$.
7. Find every zero of $`x^4 - x^3 - 5x^2 - x - 6`$.
8. Find every zero of $`x^4 - 2x^3 + 2x^2 - 2x + 1`$.
9. $`x^3 - 6x^2 + 13x - 20`$ has the zero $`1 - 2i`$. What are the other two?
10. Find every zero of $`x^4 - 81`$.

:::solution Answers
1. $`3`$, $`2i`$ and $`-2i`$
2. $`2`$, $`-1 + i\sqrt{3}`$ and $`-1 - i\sqrt{3}`$
3. $`-3`$, $`2 + i`$ and $`2 - i`$
4. $`1`$, $`2 + 3i`$ and $`2 - 3i`$
5. $`\frac{3}{2}`$, $`2i`$ and $`-2i`$
6. $`i`$, $`-i`$, $`2i`$ and $`-2i`$
7. $`3`$, $`-2`$, $`i`$ and $`-i`$
8. $`1`$, $`i`$ and $`-i`$. The 1 counts twice.
9. $`1 + 2i`$ and $`4`$
10. $`3`$, $`-3`$, $`3i`$ and $`-3i`$
:::

## Self-check

> [!CHECK]
> - When do you stop trying numbers?
> - Why do you go on with the quotient?
> - What do you do with $`x^4 - 10x^2 + 9`$?

## Checkpoint

From a polynomial to its zeros: done. Now turn it around. You know what you want, and build the polynomial: [AT26](/tracks/algebra-2/at26-made-to-order).
