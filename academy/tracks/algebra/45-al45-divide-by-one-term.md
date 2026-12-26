---
title: "AL45: Divide by one term"
group: "Unit 5: Polynomials"
summary: A sum over one term splits into small fractions, one for each term. And a warning about canceling.
---
## What you'll learn

- how to divide every term
- which parts of a fraction may be canceled
- what to do when it doesn't come out even

## Share out every term

12 apples and 8 pears for 4 people are 3 apples and 2 pears each. Everything gets shared, not only the apples:

```math
\begin{aligned}
\frac{12x^3 + 8x}{4x} &= \frac{12x^3}{4x} + \frac{8x}{4x} \\
&= 3x^2 + 2
\end{aligned}
```

That's allowed because dividing by $`4x`$ is multiplying by $`\frac{1}{4x}`$, and a factor goes to every term. Then each small fraction is work for [AL30](/tracks/algebra/al30-multiply-and-divide-powers): divide the numbers, subtract the exponents.

Signs go along as usual:

```math
\begin{aligned}
\frac{6x^4 - 9x^3 + 3x^2}{-3x^2} &= -2x^2 + 3x - 1
\end{aligned}
```

The last term isn't gone. $`3x^2`$ divided by $`-3x^2`$ is $`-1`$, not 0.

## Multiply to check

Division undoes multiplication, so multiply the result by the divisor. For the first example:

```math
4x (3x^2 + 2) = 12x^3 + 8x
```

That's what was above the line, so it's right.

## What you may cancel

Only **factors** can be canceled, never single terms of a sum.

```math
\frac{x (x + 5)}{x} = x + 5
```

Here $`x`$ is a factor of everything above the line. In $`\frac{x + 5}{x}`$ it's only a part of the sum, and it can't simply go:

```math
\begin{aligned}
\frac{x + 5}{x} &= \frac{x}{x} + \frac{5}{x} \\
&= 1 + \frac{5}{x}
\end{aligned}
```

> [!PITFALL]
> $`\frac{x + 5}{x}`$ isn't 5, and $`\frac{x^2 + 6}{2}`$ isn't $`x^2 + 3`$. Test the second with $`x = 2`$: $`\frac{4 + 6}{2} = 5`$, but $`4 + 3 = 7`$. Both terms have to be divided: $`\frac{x^2}{2} + 3`$.

> [!NOTE]
> You can't divide by zero. So all of this is true for every $`x`$ except where the denominator is 0. For $`\frac{x (x + 5)}{x}`$ that's $`x = 0`$.

## When it doesn't come out even

$`\frac{10x^2 + 3}{5x}`$ is $`2x + \frac{3}{5x}`$. The 3 has no $`x`$ to cancel with, so a fraction is left. The result isn't a polynomial any more.

It's the same with whole numbers. Add them, subtract them or multiply them, and you always get a whole number. Divide them, and sometimes there's a rest. The next lesson is about that rest.

## Practice

Divide.

1. $`\frac{15x^4}{3x}`$
2. $`\frac{6x + 12}{6}`$
3. $`\frac{8x^3 - 4x^2}{2x}`$
4. $`\frac{x^5 + x^4 - x^3}{x^3}`$
5. $`\frac{10x^2 - 5x}{-5x}`$
6. $`\frac{9x^3 + 6x^2 - 3x}{3x}`$
7. $`\frac{x^2 y + xy^2}{xy}`$
8. $`\frac{x^2 + 4}{x}`$
9. $`\frac{(x + 2)^2 - 4}{x}`$

:::solution Answers
1. $`5x^3`$
2. $`x + 2`$
3. $`4x^2 - 2x`$
4. $`x^2 + x - 1`$
5. $`-2x + 1`$
6. $`3x^2 + 2x - 1`$. The last term is $`-1`$, not nothing.
7. $`x + y`$
8. $`x + \frac{4}{x}`$
9. $`x + 4`$, from $`\frac{x^2 + 4x}{x}`$.
:::

## Self-check

> [!CHECK]
> - What's left of a term when it's divided by itself?
> - May you cancel the 3 in $`\frac{3x + 1}{3}`$?
> - How do you check a division?

## Checkpoint

One term below the line is easy. For a sum down there you need [AL46](/tracks/algebra/al46-long-division), and you learned that in elementary school.
