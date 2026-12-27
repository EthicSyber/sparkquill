---
title: "AT21: Zeros in pairs"
group: "Unit 2: Complex numbers"
summary: When all the coefficients are real, a complex solution never comes alone. That lets you write the equation from one zero.
---
## What you'll learn

- why complex zeros come in pairs
- how to find an equation when you know a solution
- how to factor $`x^2 + 9`$

## Never alone

So far, whenever a complex number that isn't real solved a quadratic equation, its conjugate solved it, too. That's no accident:

> **If $`z`$ is a solution of an equation with real coefficients, then so is $`\overline{z}`$.**

**Why?** Take $`z^2 + bz + c = 0`$, and conjugate both sides. By [AT17](/tracks/algebra-2/at17-divide-with-the-conjugate), the conjugate goes into every sum and every product, and the real numbers $`b`$, $`c`$ and 0 stay as they are. So you get $`\overline{z}^2 + b\overline{z} + c = 0`$, and that says that $`\overline{z}`$ is a solution, too. It works in the same way for longer equations, with $`x^3`$ or $`x^{10}`$.

> [!PITFALL]
> The coefficients have to be **real**. The equation $`x - i = 0`$ has only the solution $`i`$, and that's fine, because there's an $`i`$ in the equation.

## From the solutions to the equation

*Which equation has the solution $`3 + 2i`$, and only real coefficients?* Then $`3 - 2i`$ is the other solution. Write each one as a factor, as in [AL56](/tracks/algebra/al56-solve-by-factoring):

```math
(x - (3 + 2i))(x - (3 - 2i)) = 0
```

You could multiply that out. It's shorter with the **sum** and the **product** of the two:

> **The equation with the solutions $`r`$ and $`s`$ is $`x^2 - (r + s)x + rs = 0`$.**

The sum is $`2 \cdot 3 = 6`$, and the product is $`3^2 + 2^2 = 13`$. So:

```math
x^2 - 6x + 13 = 0
```

> [!TIP]
> For $`a \pm bi`$, the sum is always $`2a`$, and the product is $`a^2 + b^2`$. So the equation is $`x^2 - 2ax + a^2 + b^2 = 0`$.

## Now everything can be factored

You learned that $`x^2 - 9 = (x - 3)(x + 3)`$, and that $`x^2 + 9`$ can't be factored. With real numbers, that's still true. With complex numbers, it can:

```math
x^2 + 9 = (x - 3i)(x + 3i)
```

Check it: $`(x - 3i)(x + 3i) = x^2 - 9i^2 = x^2 + 9`$.

In the same way, $`x^2 - 6x + 13 = (x - 3 - 2i)(x - 3 + 2i)`$.

## How far does it go?

You invented **one** number, for **one** equation, $`x^2 = -1`$. What about $`x^4 = -5`$, or $`x^7 + x + 1 = 0`$? Do you need another new number for those?

No. That's one of the great results of mathematics:

> **The fundamental theorem of algebra: every polynomial that isn't just a number has a zero in the complex numbers.**

Its proof needs more than algebra, so this is one of the few things here that you have to take on trust for now. In the next unit, it tells you how many zeros a polynomial has.

*Solve $`x^4 = 16`$.* That's a difference of squares, twice:

```math
x^4 - 16 = (x^2 - 4)(x^2 + 4) = (x - 2)(x + 2)(x - 2i)(x + 2i)
```

So there are four solutions: 2, -2, $`2i`$ and $`-2i`$. On the number line, you'd only find two of them.

## Practice

1. An equation with real coefficients has the solution $`7 - 4i`$. Which other solution does it have?
2. What's the sum of $`5 + 3i`$ and its conjugate?
3. What's the product of $`5 + 3i`$ and its conjugate?
4. Which equation $`x^2 + bx + c = 0`$ with real coefficients has the solution $`2 + i`$?
5. Which equation $`x^2 + bx + c = 0`$ with real coefficients has the solution $`-1 + 4i`$?
6. Which equation $`x^2 + bx + c = 0`$ with real coefficients has the solution $`5i`$?
7. Factor $`x^2 + 49`$ with complex numbers.
8. Factor $`x^2 - 2x + 2`$ with complex numbers.
9. What are all four solutions of $`x^4 = 1`$?
10. An equation $`x^3 + \ldots = 0`$ with real coefficients has three solutions. Two of them are 4 and $`1 - i`$. What's the third one?

:::solution Answers
1. $`7 + 4i`$
2. $`10`$
3. $`34`$, from $`25 + 9`$.
4. $`x^2 - 4x + 5 = 0`$
5. $`x^2 + 2x + 17 = 0`$. The sum is -2, so the middle term gets a plus.
6. $`x^2 + 25 = 0`$
7. $`(x - 7i)(x + 7i)`$
8. $`(x - 1 - i)(x - 1 + i)`$, from the solutions $`1 \pm i`$.
9. $`1`$, $`-1`$, $`i`$ and $`-i`$. They're the powers of $`i`$.
10. $`1 + i`$, the conjugate of $`1 - i`$.
:::

## The whole unit on one page

| You want | Do this | Lesson |
|---|---|---|
| the root of a negative number | take out the $`i`$ first | AT13 |
| a sum or a difference | part by part | AT14 |
| a product | multiply out, and $`i^2`$ becomes -1 | AT15 |
| a power of $`i`$ | take the remainder after dividing by 4 | AT16 |
| a quotient | multiply above and below by the conjugate of the bottom | AT17 |
| the solutions of any quadratic equation | the quadratic formula, all the way | AT18 |
| the absolute value | $`\sqrt{a^2 + b^2}`$ | AT19 |
| a turn by 90° | multiply by $`i`$ | AT20 |
| an equation for a solution | $`x^2 - 2ax + a^2 + b^2 = 0`$ | AT21 |

## Self-check

> [!CHECK]
> - Which condition do you need for "complex zeros come in pairs"?
> - How do you get the equation from the sum and the product of its solutions?
> - What does the fundamental theorem of algebra promise?

## Checkpoint

That's unit 2. Play the [Complex numbers](/decks/complex-numbers) deck, where you type the answers, and [Endless complex numbers](/decks/generate:complex), which has new numbers on every run.

Every polynomial has a zero. The next unit is about finding them, and about fractions made of polynomials.
