---
title: "CA1: The exponent comes down"
group: "Unit 1: Derivatives"
summary: One short rule for the slope of every power, and the reason why it's true.
---
## What you'll learn

- the power rule
- why it's true for every whole number
- how to find the slope of a power at a place

## Look for the pattern

You found these with limits:

| $`f(x)`$ | $`x`$ | $`x^2`$ | $`x^3`$ | $`x^4`$ |
|---|---|---|---|---|
| $`f'(x)`$ | $`1`$ | $`2x`$ | $`3x^2`$ | $`4x^3`$ |

The exponent comes to the front, and then it gets 1 smaller. That's the **power rule**:

```math
\frac{d}{dx} x^n = n x^{n - 1}
```

So $`x^7`$ has the derivative $`7x^6`$, and $`x^{100}`$ has $`100x^{99}`$. No limit needed.

## Why it always works

Multiply out $`(x + h)^n`$. That's $`n`$ brackets, and you choose $`x`$ or $`h`$ from each of them ([AT60](/tracks/algebra-2/at60-pascals-triangle)).

- Choose $`x`$ every time: $`x^n`$.
- Choose $`h`$ exactly once. There are $`n`$ brackets it can come from: $`n x^{n-1} h`$.
- Choose $`h`$ twice or more often: all these terms have a factor $`h^2`$.

For $`n = 4`$ it looks like this:

```math
(x + h)^4 = x^4 + 4x^3 h + 6x^2 h^2 + 4x h^3 + h^4
```

Now take away $`x^4`$ and divide by $`h`$:

```math
\frac{(x + h)^4 - x^4}{h} = 4x^3 + 6x^2 h + 4x h^2 + h^3
```

Let $`h`$ go to 0. Everything that still has an $`h`$ disappears, and $`4x^3`$ is left. The terms with $`h^2`$ and more never matter, whatever $`n`$ is. So only $`n x^{n-1}`$ survives.

## A picture for the square

Make a square with the side $`x`$ a tiny bit larger, by $`h`$. Two strips are added, each with the area $`x \cdot h`$, and a tiny corner $`h^2`$. The corner is so small that it doesn't count. That's why the slope is $`2x`$: one $`x`$ for each strip. A cube grows on three sides, each with the area $`x^2`$, and so the slope is $`3x^2`$.

## Slope at a place

*How steep is $`y = x^3`$ at $`x = 2`$?* First the derivative, then the number:

```math
\frac{d}{dx} x^3 = 3x^2 \qquad 3 \cdot 2^2 = 12
```

> [!PITFALL]
> Never put in the number first. $`2^3 = 8`$ is just a number, and the derivative of a number is 0. Take the derivative, and only then put in the place.

## Practice

Find the derivative in problems 1 to 4.

1. $`x^5`$
2. $`x^{12}`$
3. $`x`$
4. $`t^8`$, for the letter $`t`$
5. How steep is $`y = x^4`$ at $`x = -1`$?
6. How steep is $`y = x^3`$ at $`x = 5`$?
7. The side of a cube is 10 cm and grows. How many cm³ does the cube gain for each cm, at this moment?
8. What's the derivative of $`3^2`$?

:::solution Answers
1. $`5x^4`$
2. $`12x^{11}`$
3. $`1`$
4. $`8t^7`$
5. $`-4`$
6. $`75`$
7. $`300`$, because $`3 \cdot 10^2 = 300`$.
8. $`0`$. It's a number, and a number doesn't change.
:::

## Self-check

> [!CHECK]
> - What happens to the exponent?
> - Why do the terms with h² not matter?
> - When do you put in the number?

## Checkpoint

One power is easy. A whole polynomial is just as easy: [CA2](/tracks/calculus/ca02-term-by-term).
