---
title: "AL30: Multiply and divide powers"
group: "Unit 4: Powers and roots"
summary: Count the factors, and the rules write themselves. Multiplying adds the exponents, dividing subtracts them.
---
## What you'll learn

- why exponents are added when you multiply
- why they're subtracted when you divide
- when neither rule applies

## Multiplying: count them all

```math
\begin{aligned}
x^3 \cdot x^4 &= (x \cdot x \cdot x) \cdot (x \cdot x \cdot x \cdot x) \\
&= x^7
\end{aligned}
```

Three factors and four factors are seven factors. That's the whole rule:

```math
x^a \cdot x^b = x^{a + b}
```

It works for any base, as long as both are the **same**: $`2^3 \cdot 2^4 = 2^7`$. And a letter without an exponent is one factor: $`x \cdot x^5 = x^6`$.

> [!PITFALL]
> $`2^3 \cdot 2^4`$ isn't $`4^7`$. The base says what is multiplied, and that's still 2. Only the count changes.

With numbers and several letters, sort first. The order of factors doesn't matter:

```math
\begin{aligned}
3x^2 y \cdot 5x^4 y^3 &= 3 \cdot 5 \cdot x^2 \cdot x^4 \cdot y \cdot y^3 \\
&= 15x^6 y^4
\end{aligned}
```

The numbers in front are **multiplied**, the exponents are **added**.

## Dividing: cancel in pairs

Every factor below the line cancels one above it, as in any fraction:

```math
\begin{aligned}
\frac{x^5}{x^2} &= \frac{x \cdot x \cdot x \cdot x \cdot x}{x \cdot x} \\
&= x^3
\end{aligned}
```

Two pairs are gone, three factors are left:

```math
\frac{x^a}{x^b} = x^{a - b}
```

```math
\begin{aligned}
\frac{12x^7 y^2}{8x^3 y} &= \frac{12}{8} \cdot \frac{x^7}{x^3} \cdot \frac{y^2}{y} \\
&= \frac{3x^4 y}{2}
\end{aligned}
```

The numbers are reduced, the exponents are **subtracted**.

If there are more factors below, the rest stays below: $`\frac{x^2}{x^5} = \frac{1}{x^3}`$. In [AL32](/tracks/algebra/al32-zero-and-negative-exponents) you'll see a second way to write that.

> [!NOTE]
> You can't divide by zero, so everything here is for values of $`x`$ and $`y`$ that aren't 0.

## When there's no rule

- **Different bases:** $`x^3 \cdot y^2`$ stays as it is. There are two kinds of factors.
- **Adding:** $`x^3 + x^4`$ stays as it is. Three factors **plus** four factors isn't seven factors. For $`x = 2`$ it's $`8 + 16 = 24`$, and $`2^7`$ is 128.

> [!TIP]
> When you forget a rule, write out the factors with small exponents. It takes ten seconds, and you can't get it wrong.

## Practice

Write each one as short as possible.

1. $`x^2 \cdot x^6`$
2. $`a \cdot a^4 \cdot a^3`$
3. $`4x^3 \cdot 2x^5`$
4. $`-3x^2 \cdot 7x`$
5. $`\frac{x^9}{x^4}`$
6. $`\frac{10x^6}{5x^2}`$
7. $`2x^3 y^2 \cdot 6x y^5`$
8. $`\frac{x^3}{x^8}`$
9. $`\frac{9x^5 y^3}{6x^2 y^7}`$
10. $`x^2 \cdot x^3 + x \cdot x^4`$

:::solution Answers
1. $`x^8`$
2. $`a^8`$, from $`1 + 4 + 3`$.
3. $`8x^8`$
4. $`-21x^3`$
5. $`x^5`$
6. $`2x^4`$
7. $`12x^4 y^7`$
8. $`\frac{1}{x^5}`$. Three pairs cancel, and five factors are left below.
9. $`\frac{3x^3}{2y^4}`$. More $`x`$ above, more $`y`$ below.
10. $`2x^5`$. Both products are $`x^5`$, and then they're like terms.
:::

## Self-check

> [!CHECK]
> - Why are exponents added, although you multiply?
> - What happens to the numbers in front?
> - What is $`x^5 + x^5`$? And $`x^5 \cdot x^5`$?

## Checkpoint

You can multiply and divide powers of the same base. Next: [AL31](/tracks/algebra/al31-powers-of-powers), where a power gets an exponent of its own.
