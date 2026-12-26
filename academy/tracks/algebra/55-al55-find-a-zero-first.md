---
title: "AL55: Find a zero first"
group: "Unit 6: Factoring"
summary: One zero gives one factor, and the rest is smaller. And there are only a few numbers to try.
---
## What you'll learn

- how to factor a cubic without a pattern
- which numbers can be a zero at all
- how to go on after the first one

## A zero is a factor

You know this from [AL46](/tracks/algebra/al46-long-division): if a polynomial is 0 for $`x = a`$, it can be divided by $`x - a`$, and nothing is left.

Take $`x^3 - 7x + 6`$, and try small numbers. For $`x = 1`$:

```math
1^3 - 7 \cdot 1 + 6 = 0
```

So $`x - 1`$ is a factor. Divide by it, and keep the place of the missing square free:

```text
          x^2 +   x -  6
x - 1 ) x^3 + 0x^2 - 7x + 6
        x^3 -  x^2
               x^2 - 7x
               x^2 -  x
                    -6x + 6
                    -6x + 6
                          0
```

What's left is a quadratic, and you can do those:

```math
\begin{aligned}
x^3 - 7x + 6 &= (x - 1)(x^2 + x - 6) \\
&= (x - 1)(x + 3)(x - 2)
\end{aligned}
```

## Which numbers are worth a try?

Not all of them. Look at the constant. In a product such as $`(x - 1)(x + 3)(x - 2)`$, it's the product of the numbers in the parentheses: $`(-1) \cdot 3 \cdot (-2) = 6`$. So **every whole zero divides the constant**.

For $`x^3 - 7x + 6`$ that leaves 1, 2, 3, 6 and their negatives. Eight numbers, and not one more.

If there's a number in front of the highest power, fractions are possible too:

> [!NOTE]
> **Rational zeros.** If the coefficients are whole numbers, every zero that is a fraction in lowest terms has a numerator that divides the constant and a denominator that divides the leading coefficient.

For $`2x^3 - 3x^2 - 8x - 3`$ the numerators are 1 and 3, the denominators 1 and 2. So try 1, 3, $`\frac{1}{2}`$, $`\frac{3}{2}`$ and their negatives.

## All the way through

For $`2x^3 - 3x^2 - 8x - 3`$, 1 gives -12. Try $`x = -1`$:

```math
2 \cdot (-1)^3 - 3 \cdot (-1)^2 - 8 \cdot (-1) - 3 = 0
```

So $`x + 1`$ is a factor. Dividing leaves $`2x^2 - 5x - 3`$, and there you look for the product -6 and the sum -5:

```math
\begin{aligned}
2x^3 - 3x^2 - 8x - 3 &= (x + 1)(2x^2 - 5x - 3) \\
&= (x + 1)(2x + 1)(x - 3)
\end{aligned}
```

> [!TIP]
> Always begin with 1 and -1. For 1 you only add the coefficients. For -1 you change the sign of every odd power first.

> [!PITFALL]
> The zero 1 gives the factor $`x - 1`$, and the zero -1 gives $`x + 1`$. And after dividing, test the same number once more. It may be a zero twice.

## Look at the graph

A graph shows you where to try. This one crosses at about -3, 1 and 2, so test exactly these:

```graph
alt: The curve y = x^3 - 7x + 6. It comes from below on the left, crosses the x-axis at -3, has a hill, crosses at 1, dips a little below the axis, and crosses again at 2.
title: y = x^3 - 7x + 6
x: -4..4
y: -8..16
xstep: 1
ystep: 4
y = x^3 - 7x + 6
point (-3, 0)
point (1, 0)
point (2, 0)
```

A picture alone isn't proof. A curve that seems to cross at 2 could cross at 2.01. Putting the number in decides it.

## If nothing works

For $`x^3 + x + 1`$, only 1 and -1 are possible, and they give 3 and -1. So it has no rational zero, and a cubic without one can't be factored with whole numbers. There is a zero, since the degree is odd, but it's about -0.68 and not a fraction.

With degree 4 you have to be careful. $`x^4 + 4`$ has no zero at all, and still it's $`(x^2 + 2x + 2)(x^2 - 2x + 2)`$.

## Practice

Factor completely.

1. $`x^3 - 2x^2 - 5x + 6`$
2. $`x^3 + 4x^2 + x - 6`$
3. $`x^3 - 3x + 2`$
4. $`x^3 - 6x^2 + 12x - 8`$
5. $`x^3 - 19x + 30`$
6. $`2x^3 + 3x^2 - 11x - 6`$
7. $`3x^3 - 4x^2 - 5x + 2`$
8. $`x^4 - x^3 - 7x^2 + x + 6`$
9. Which numbers would you have to try for $`x^3 + 2x - 5`$?

:::solution Answers
1. $`(x - 1)(x + 2)(x - 3)`$
2. $`(x - 1)(x + 2)(x + 3)`$
3. $`(x - 1)^2 (x + 2)`$. 1 is a zero twice.
4. $`(x - 2)^3`$
5. $`(x - 2)(x - 3)(x + 5)`$
6. $`(x - 2)(x + 3)(2x + 1)`$
7. $`(x + 1)(x - 2)(3x - 1)`$
8. $`(x - 1)(x + 1)(x + 2)(x - 3)`$
9. Only 1, 5, -1 and -5. None of them is a zero, so it can't be factored.
:::

## Self-check

> [!CHECK]
> - Which whole numbers can be zeros of $`x^3 + 4x^2 - 10`$?
> - What do you do right after you've found a zero?
> - Why does a cubic without a rational zero not split?

## Checkpoint

You can now take apart nearly everything you'll meet. Time to use it: [AL56](/tracks/algebra/al56-solve-by-factoring) solves equations with it.
