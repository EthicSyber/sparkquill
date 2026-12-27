---
title: "AT15: Multiply them"
group: "Unit 2: Complex numbers"
summary: Multiply out as always, then turn every i² into -1.
---
## What you'll learn

- how to multiply complex numbers
- how to square one
- why the result is a complex number again

## Every term with every term

Multiply as you did with two binomials in [AL41](/tracks/algebra/al41-multiply-two-binomials), and put -1 in place of $`i^2`$ at the end:

```math
(3 + 2i)(1 - 4i) = 3 - 12i + 2i - 8i^2 = 3 - 10i + 8 = 11 - 10i
```

Look at the last term. $`-8i^2`$ is $`-8 \cdot (-1) = +8`$. It has changed from an imaginary term to a **real** one, and that's why it moves over to the 3.

> [!PITFALL]
> The mistake that nearly everybody makes once: $`-8i^2`$ becomes -8. It becomes **+8**. Write the step with $`(-1)`$ until you never get it wrong.

With letters, it looks like this:

> $`(a + bi)(c + di) = (ac - bd) + (ad + bc)i`$

You don't need to learn that by heart. But it shows something: the result always has the form "real plus real times $`i`$". So however often you multiply, add or subtract, you never need another new number.

## One term in front

```math
2i(5 - 3i) = 10i - 6i^2 = 6 + 10i
```

The real part comes first in the result, even if it turned up last.

## Squares

Use the formula for the square of a sum:

```math
(2 + 5i)^2 = 4 + 20i + 25i^2 = 4 + 20i - 25 = -21 + 20i
```

> [!PITFALL]
> $`(2 + 5i)^2`$ isn't $`4 - 25`$. The middle term, $`2 \cdot 2 \cdot 5i`$, belongs to it as well.

And here's a square that's worth a second look:

```math
(1 + i)^2 = 1 + 2i + i^2 = 2i
```

So $`1 + i`$ is a square root of $`2i`$. You didn't need another new number for the root of an imaginary one, either.

## Check a solution

*Is $`2 + i`$ a solution of $`x^2 - 4x + 5 = 0`$?* Put it in:

```math
(2 + i)^2 - 4(2 + i) + 5 = 4 + 4i - 1 - 8 - 4i + 5 = 0
```

Yes. In [AL62](/tracks/algebra/al62-the-discriminant), this equation would have had "none".

## Practice

1. Calculate $`(2 + i)(3 + 4i)`$.
2. Calculate $`(5 - 2i)(1 - i)`$.
3. Calculate $`(4 + 3i)(4 - 3i)`$.
4. Calculate $`-3i(2 - 7i)`$.
5. Calculate $`(3 + i)^2`$.
6. Calculate $`(1 - i)^2`$.
7. Calculate $`(2 - 3i)^2 + 12i`$.
8. Calculate $`i(1 + i)(1 - i)`$.
9. Is $`1 + 3i`$ a solution of $`x^2 - 2x + 10 = 0`$?
10. Is $`2 - i`$ a solution of $`x^2 - 4x + 3 = 0`$?

:::solution Answers
1. $`2 + 11i`$, from $`6 + 8i + 3i - 4`$.
2. $`3 - 7i`$, from $`5 - 5i - 2i - 2`$.
3. $`25`$, from $`16 + 9`$. The terms with $`i`$ cancel out.
4. $`-21 - 6i`$, from $`-6i + 21i^2`$.
5. $`8 + 6i`$, from $`9 + 6i - 1`$.
6. $`-2i`$, from $`1 - 2i - 1`$.
7. $`-5`$, from $`4 - 12i - 9 + 12i`$.
8. $`2i`$, because $`(1 + i)(1 - i) = 2`$.
9. Yes. $`(1 + 3i)^2 = -8 + 6i`$, and $`-8 + 6i - 2 - 6i + 10 = 0`$.
10. No. It gives -2 and not 0.
:::

## Self-check

> [!CHECK]
> - What does $`-5i^2`$ become?
> - Which part does the product of two imaginary numbers belong to?
> - Why do you never need a third kind of number for a product?

## Checkpoint

$`i^2`$ is -1. What are $`i^3`$, $`i^4`$ and $`i^{100}`$? [AT16](/tracks/algebra-2/at16-powers-of-i).
