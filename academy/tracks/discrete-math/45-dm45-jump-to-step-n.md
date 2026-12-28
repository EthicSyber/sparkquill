---
title: "DM45: Jump to step n"
group: "Unit 3: Counting"
summary: Try a power, solve a quadratic equation, and the rule turns into a formula.
---
## What you'll learn

- how to turn a rule into a formula
- what to do if a root comes twice
- where the golden ratio hides in the stairs

## Try a power

Take the rule $`a_n = 5a_{n-1} - 6a_{n-2}`$ with $`a_0 = 2`$ and $`a_1 = 5`$. The numbers are 2, 5, 13, 35, 97. They grow by a factor that's nearly the same each time. So **try** a power: could $`a_n = x^n`$ fit the rule?

```math
x^n = 5x^{n-1} - 6x^{n-2}
```

Divide by $`x^{n-2}`$, and all the $`n`$ are gone:

```math
x^2 = 5x - 6
```

This is called the **characteristic equation**. Its solutions are $`x = 3`$ and $`x = 2`$. So $`3^n`$ fits the rule, and $`2^n`$ does, too.

## Mix them

Neither of them has the right start. But if two rows of numbers fit the rule, then so does every mix $`A \cdot 3^n + B \cdot 2^n`$, because the rule only multiplies and adds. Use the start to find $`A`$ and $`B`$:

- $`n = 0`$: $`A + B = 2`$
- $`n = 1`$: $`3A + 2B = 5`$

So $`A = 1`$ and $`B = 1`$, and the formula is

```math
a_n = 3^n + 2^n
```

Check it: $`a_4 = 81 + 16 = 97`$. The start fits, and the rule fits, so by induction **all** the numbers fit.

> [!NOTE]
> 1. Turn the rule into an equation for $`x`$, and solve it.
> 2. Write a mix of the powers.
> 3. Find the letters from the start.

## A root that comes twice

$`a_n = 4a_{n-1} - 4a_{n-2}`$ gives $`x^2 = 4x - 4`$, so $`(x - 2)^2 = 0`$. There's only one root, 2, and one power isn't enough for two starting numbers. In this case, $`n \cdot 2^n`$ fits the rule as well:

```math
a_n = A \cdot 2^n + B \cdot n \cdot 2^n
```

With $`a_0 = 1`$ and $`a_1 = 6`$, you get $`A = 1`$ and $`2A + 2B = 6`$, so $`B = 2`$. The formula is $`a_n = (2n + 1) \cdot 2^n`$.

## The Fibonacci numbers

$`F_n = F_{n-1} + F_{n-2}`$ with $`F_0 = 0`$ and $`F_1 = 1`$ gives $`x^2 = x + 1`$. The roots are

```math
\varphi = \frac{1 + \sqrt{5}}{2} \approx 1.618 \quad \text{and} \quad \psi = \frac{1 - \sqrt{5}}{2} \approx -0.618
```

The first one is the **golden ratio**. From the start, you get $`A = \frac{1}{\sqrt{5}}`$ and $`B = -\frac{1}{\sqrt{5}}`$:

```math
F_n = \frac{\varphi^n - \psi^n}{\sqrt{5}}
```

It's full of roots, and it still gives a whole number every time. The second power gets tiny very fast, so $`F_n`$ is simply $`\frac{\varphi^n}{\sqrt{5}}`$, rounded to a whole number. For $`n = 10`$, that's $`55.0036\ldots`$, and $`F_{10} = 55`$.

If you've done [LA68](/tracks/linear-algebra/la68-rabbits-and-the-golden-ratio), you've seen these numbers as eigenvalues. It's the same equation.

## With a number at the end

$`h_n = 2h_{n-1} + 1`$ has an extra $`+1`$, so a power alone doesn't fit. First look for a **constant** row that fits: $`c = 2c + 1`$ gives $`c = -1`$. Then add the powers: $`h_n = A \cdot 2^n - 1`$. With $`h_0 = 0`$, it's $`A = 1`$, and there's the $`2^n - 1`$ for the towers of Hanoi again.

## Who wins in the end?

In $`3^n + 2^n`$, the $`3^n`$ takes over. For $`n = 20`$, the other part is less than a thousandth of it. So the **largest root** tells you how fast the numbers grow, no matter how they start (unless its letter happens to be 0). For the stairs, each number is about 1.618 times the last one.

> [!PITFALL]
> $`A \cdot 3^n`$ isn't $`(3A)^n`$. The power comes first, then the factor.

> [!TIP]
> `recur([5, -6], [2, 5])` ([try it](/math#recur%28%5B5%2C%20-6%5D%2C%20%5B2%2C%205%5D%29)) does all the steps: first the numbers in front of $`a_{n-1}`$ and $`a_{n-2}`$, then the start. The towers are `recur([2], [0], 1)` ([try it](/math#recur%28%5B2%5D%2C%20%5B0%5D%2C%201%29)).

## Practice

1. What's the characteristic equation of $`a_n = 7a_{n-1} - 10a_{n-2}`$?
2. What are its roots?

Find a formula:

3. $`a_n = 4a_{n-1}`$ with $`a_0 = 3`$
4. $`a_n = 7a_{n-1} - 10a_{n-2}`$ with $`a_0 = 2`$ and $`a_1 = 7`$
5. $`a_n = a_{n-1} + 6a_{n-2}`$ with $`a_0 = 0`$ and $`a_1 = 5`$
6. $`a_n = 6a_{n-1} - 9a_{n-2}`$ with $`a_0 = 1`$ and $`a_1 = 6`$
7. $`a_n = 3a_{n-1} - 4`$ with $`a_0 = 5`$

Think:

8. $`a_n = 2a_{n-1} + 2a_{n-2}`$ counts the words without two a in a row. About which factor does it grow by at each step? Round to two decimals.
9. $`a_n = a_{n-1} + 3`$ with $`a_0 = 1`$. Which formula is that, without any powers?

:::solution Answers
1. $`x^2 = 7x - 10`$
2. $`5`$ and $`2`$, because $`(x - 5)(x - 2) = x^2 - 7x + 10`$.
3. $`3 \cdot 4^n`$
4. $`5^n + 2^n`$
5. $`3^n - (-2)^n`$, because the roots are 3 and $`-2`$.
6. $`(n + 1) \cdot 3^n`$. The root 3 comes twice.
7. $`3 \cdot 3^n + 2`$. The constant row is 2, because $`2 = 3 \cdot 2 - 4`$.
8. $`2.73`$. The roots are $`1 + \sqrt{3}`$ and $`1 - \sqrt{3}`$, and the first one wins.
9. $`3n + 1`$
:::

## Self-check

> [!CHECK]
> - Why can you divide by $`x^{n-2}`$?
> - What do you do if a root comes twice?
> - Which root decides how fast the numbers grow?

## Checkpoint

There's one more way to catch a whole row of numbers at once: hang them on the powers of $`x`$, like coats on hooks. That's [DM46](/tracks/discrete-math/dm46-powers-that-count).
