---
title: "AT17: Divide with the conjugate"
group: "Unit 2: Complex numbers"
summary: Change the sign of the imaginary part, and you get a partner that makes any denominator real.
---
## What you'll learn

- what the conjugate is
- why a number times its conjugate is real
- how to divide complex numbers

## The partner

> **The conjugate of $`a + bi`$ is $`a - bi`$.** You write it with a bar: $`\overline{a + bi} = a - bi`$.

Only the sign of the **imaginary** part changes. The conjugate of $`3 + 4i`$ is $`3 - 4i`$, the one of $`-2 - i`$ is $`-2 + i`$, and the one of 5 is 5.

Multiply a number by its conjugate. It's the formula for a sum times a difference, from [AL43](/tracks/algebra/al43-sum-times-difference):

```math
(3 + 4i)(3 - 4i) = 9 - 16i^2 = 9 + 16 = 25
```

The $`i`$ is gone. That happens every time:

> $`(a + bi)(a - bi) = a^2 + b^2`$

> [!PITFALL]
> It's $`a^2 + b^2`$, with a **plus**, and there's no $`i`$ in it. For $`5 - 2i`$, it's $`25 + 4`$ and not $`25 - 4`$.

The sum is real as well: $`(a + bi) + (a - bi) = 2a`$.

## Divide

*What is $`\dfrac{5 + 10i}{3 + 4i}`$?* You'd know what to do with a real number below the line. So make it real. Multiply above and below by the conjugate of the **bottom**. That's like multiplying by 1, so the value doesn't change:

```math
\frac{5 + 10i}{3 + 4i} = \frac{(5 + 10i)(3 - 4i)}{(3 + 4i)(3 - 4i)} = \frac{15 - 20i + 30i + 40}{25} = \frac{55 + 10i}{25}
```

Now divide each part by 25:

```math
\frac{55 + 10i}{25} = \frac{11}{5} + \frac{2i}{5}
```

> **To divide, multiply above and below by the conjugate of the denominator.**

You've met this trick before: in [AL35](/tracks/algebra/al35-simplify-roots), a root had to leave the denominator.

> [!TIP]
> Test a division by multiplying back. $`\frac{4 + 2i}{1 + i} = 3 - i`$, because $`(3 - i)(1 + i) = 3 + 3i - i + 1 = 4 + 2i`$.

## When there's only an i below the line

For $`\dfrac{6 + 5i}{2i}`$, you don't need the whole conjugate. Multiply above and below by $`i`$:

```math
\frac{6 + 5i}{2i} = \frac{6i + 5i^2}{2i^2} = \frac{-5 + 6i}{-2} = \frac{5}{2} - 3i
```

## The conjugate keeps up with everything

Conjugate two numbers and add them, or add them first and then conjugate: the result is the same. It's the same with multiplying:

> $`\overline{z + w} = \overline{z} + \overline{w}`$ and $`\overline{z \cdot w} = \overline{z} \cdot \overline{w}`$

**Why?** The number $`-i`$ has the square -1, too. So $`i`$ and $`-i`$ can change places, and no calculation notices it. You'll need that at the end of this unit. ($`z`$ and $`w`$ are the usual letters for complex numbers.)

## Practice

1. What's the conjugate of $`6 - 5i`$?
2. Calculate $`(2 + 7i)(2 - 7i)`$.
3. Calculate $`\frac{10}{1 + 3i}`$.
4. Calculate $`\frac{4 + 2i}{1 - i}`$.
5. Calculate $`\frac{7 + i}{2 + i}`$.
6. Calculate $`\frac{3 - 2i}{i}`$.
7. Calculate $`\frac{1}{3 - 4i}`$.
8. Calculate $`\frac{1 + i}{1 - i}`$.
9. Calculate $`\frac{8 - 4i}{2}`$.
10. Solve $`(2 - i)x = 5`$.

:::solution Answers
1. $`6 + 5i`$
2. $`53`$, from $`4 + 49`$.
3. $`1 - 3i`$, from $`\frac{10(1 - 3i)}{10}`$.
4. $`1 + 3i`$, from $`\frac{2 + 6i}{2}`$.
5. $`3 - i`$, from $`\frac{15 - 5i}{5}`$.
6. $`-2 - 3i`$
7. $`\frac{3}{25} + \frac{4i}{25}`$
8. $`i`$, from $`\frac{2i}{2}`$.
9. $`4 - 2i`$. The bottom is real already.
10. $`x = 2 + i`$, from $`\frac{5}{2 - i} = \frac{5(2 + i)}{5}`$.
:::

## Self-check

> [!CHECK]
> - What's the conjugate of $`-3 + i`$? And of $`4i`$?
> - Why is a number times its conjugate never negative?
> - By what do you multiply to divide by $`1 - 6i`$?

## Checkpoint

Now you can calculate with complex numbers. Time to use them on the equations they were made for: [AT18](/tracks/algebra-2/at18-every-quadratic-has-a-solution).
