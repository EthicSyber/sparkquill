---
title: "AL46: Long division"
group: "Unit 5: Polynomials"
summary: The same steps as with numbers: divide the first part, multiply back, subtract, and go on with what's left.
---
## What you'll learn

- how to divide by a sum such as $`x - 2`$
- what the remainder is
- how to know the remainder before you start

## The way you know

What is 598 divided by 23? 59 has room for 23 twice, that's 460 in all. 138 is left. That has room for 23 six times, and nothing is left. So it's 26.

In every round you do three things: **divide** the first part, **multiply** back, **subtract**. Polynomials take exactly the same rounds.

## Round by round

Divide $`x^2 + 7x + 12`$ by $`x + 3`$. Only the **first terms** decide what comes next.

1. $`x^2`$ divided by $`x`$ is $`x`$. Multiply back: $`x (x + 3) = x^2 + 3x`$. Subtract that, and $`4x + 12`$ is left.
2. $`4x`$ divided by $`x`$ is 4. Multiply back: $`4 (x + 3) = 4x + 12`$. Subtract that, and nothing is left.

So the result, the **quotient**, is $`x + 4`$. You can check it right away: $`(x + 3)(x + 4) = x^2 + 7x + 12`$.

On paper it looks like the division of numbers, with a new line for each subtraction:

```text
          x  +  4
x + 3 ) x^2 + 7x + 12
        x^2 + 3x
              4x + 12
              4x + 12
                    0
```

## With a remainder, and a gap

Divide $`x^3 - 2x + 5`$ by $`x - 1`$. The square is missing, so keep its place free: $`x^3 + 0x^2 - 2x + 5`$.

```text
          x^2 +   x -  1
x - 1 ) x^3 + 0x^2 - 2x + 5
        x^3 -  x^2
               x^2 - 2x
               x^2 -  x
                     -x + 5
                     -x + 1
                          4
```

Now 4 is left, and $`x`$ doesn't fit into 4 any more. You stop as soon as the rest has a **lower degree than the divisor**. That's the **remainder**.

What does it tell you? The same as in 17 = 5 · 3 + 2:

```math
x^3 - 2x + 5 = (x - 1)(x^2 + x - 1) + 4
```

You can also write it as a fraction:

```math
\frac{x^3 - 2x + 5}{x - 1} = x^2 + x - 1 + \frac{4}{x - 1}
```

> [!PITFALL]
> You subtract the **whole** line. In the first round that's $`0x^2 - (-x^2)`$, so $`+x^2`$. If you want to be safe, change the signs of the line and add it.

## The remainder in one step

Look at the line with the product again and put in $`x = 1`$. Then $`x - 1`$ is 0, and the whole product with it. Only the remainder is left:

```math
1^3 - 2 \cdot 1 + 5 = 4
```

This is the **remainder theorem**: if you divide a polynomial by $`x - a`$, the remainder is the value of the polynomial for $`x = a`$.

It gets really useful when that value is 0. Then nothing is left, so $`x - a`$ is a **factor**. For $`x = 2`$, $`x^3 - 8`$ is 0. So it can be divided by $`x - 2`$, without a remainder:

```math
\frac{x^3 - 8}{x - 2} = x^2 + 2x + 4
```

> [!TIP]
> With $`x + 3`$, put in -3, because $`x + 3`$ is $`x - (-3)`$. Ask which number makes the divisor 0.

> [!NOTE]
> The [math tools](/math) do it too, with every round: type `polydiv(x^3 - 2x + 5, x - 1)`.

## Practice

Divide, and give the remainder if there is one.

1. $`(x^2 + 6x + 8) \div (x + 2)`$
2. $`(x^2 - 2x - 15) \div (x - 5)`$
3. $`(x^2 + 3x + 5) \div (x + 1)`$
4. $`(2x^2 + 7x - 4) \div (2x - 1)`$
5. $`(x^3 - 4x^2 + x + 6) \div (x - 3)`$
6. $`(x^3 + 1) \div (x + 1)`$
7. $`(2x^3 - 3x^2 + 4) \div (x - 2)`$
8. $`(x^4 - 1) \div (x^2 + 1)`$
9. Without dividing: what is the remainder of $`(x^3 + 2x^2 - 7) \div (x - 2)`$?
10. Without dividing: what is the remainder of $`(x^{10} + 1) \div (x + 1)`$?

:::solution Answers
1. $`x + 4`$
2. $`x + 3`$
3. $`x + 2`$, remainder $`3`$
4. $`x + 4`$
5. $`x^2 - x - 2`$
6. $`x^2 - x + 1`$. Two places have to be kept free.
7. $`2x^2 + x + 2`$, remainder $`8`$
8. $`x^2 - 1`$
9. $`9`$, from $`8 + 8 - 7`$.
10. $`2`$. Put in -1: an even power of it is 1.
:::

## Self-check

> [!CHECK]
> - Which three things do you do in every round?
> - When do you stop?
> - A polynomial is 0 for $`x = 5`$. What can you divide it by?

## Checkpoint

You can divide, and you know that a value of 0 means a factor. What that looks like in a picture is the last piece: [AL47](/tracks/algebra/al47-graphs-and-zeros).
