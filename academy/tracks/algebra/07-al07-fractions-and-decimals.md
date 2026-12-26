---
title: "AL7: Clear fractions and decimals"
group: "Unit 1: Solving equations"
summary: Multiply both sides by one well chosen number, and an equation full of fractions becomes one with whole numbers.
---
## What you'll learn

- how to clear every fraction in one step
- why a numerator with two terms needs parentheses
- the same trick for decimals
- how to solve a proportion

## Multiply the fractions away

You could work with the fractions all the way to the end. But you may multiply both sides by any number except 0, so choose one that makes the fractions disappear.

In this equation the bottoms are 3, 2 and 6. All of them go into **6**:

```math
\begin{aligned}
\frac{x}{3} + \frac{1}{2} &= \frac{5}{6} && \text{multiply both sides by 6} \\
2x + 3 &= 5 && \text{subtract 3 from both sides} \\
2x &= 2 && \text{divide both sides by 2} \\
x &= 1
\end{aligned}
```

What happened to each term: $`6 \cdot \frac{x}{3} = 2x`$, then $`6 \cdot \frac{1}{2} = 3`$ and $`6 \cdot \frac{5}{6} = 5`$.

The best number is the **least common multiple** of the bottoms, the smallest number they all go into. A bigger common multiple works too. It only leaves bigger numbers.

> [!PITFALL]
> Multiply **every** term, also the ones without a fraction. From $`\frac{x}{4} + 2 = 5`$ you get $`x + 8 = 20`$, not $`x + 2 = 20`$.

## Two terms on top

A fraction bar works like parentheses ([AL0](/tracks/algebra/al00-numbers-first)). Write them down as soon as the bar goes away:

```math
\begin{aligned}
\frac{x + 1}{2} - \frac{x - 3}{4} &= 3 && \text{multiply both sides by 4} \\
2(x + 1) - (x - 3) &= 12 && \text{multiply out} \\
2x + 2 - x + 3 &= 12 && \text{collect like terms} \\
x + 5 &= 12 && \text{subtract 5 from both sides} \\
x &= 7
\end{aligned}
```

Test: $`\frac{8}{2} - \frac{4}{4} = 4 - 1 = 3`$.

> [!PITFALL]
> Without the parentheses, the second line would end in $`- x - 3`$, and the answer would be wrong. The minus sign belongs to the whole fraction, so it turns around both signs on top.

## Decimals

Decimals are fractions with 10, 100 or 1000 at the bottom. Count the most decimal places anywhere in the equation. For one place multiply by 10, for two by 100:

```math
\begin{aligned}
0.25x + 1.5 &= 4 && \text{multiply both sides by 100} \\
25x + 150 &= 400 && \text{subtract 150 from both sides} \\
25x &= 250 && \text{divide both sides by 25} \\
x &= 10
\end{aligned}
```

You don't have to. With a calculator, $`0.25x = 2.5`$ is quick as well. On paper, whole numbers are easier to get right.

## Proportions

When two fractions are equal, the equation is called a **proportion**. A 20 MB file takes 8 seconds to download. How long does one of 75 MB take at the same speed?

```math
\begin{aligned}
\frac{x}{75} &= \frac{8}{20} && \text{multiply both sides by 75} \\
x &= \frac{8 \cdot 75}{20} \\
x &= 30
\end{aligned}
```

30 seconds. If the letter is at the bottom, multiply by both bottoms:

```math
\begin{aligned}
\frac{6}{x} &= \frac{3}{4} && \text{multiply both sides by } 4x \\
24 &= 3x && \text{divide both sides by 3} \\
8 &= x
\end{aligned}
```

This is **cross multiplying**: each top times the other bottom. It's nothing but clearing the fractions, so it works only when there's exactly one fraction on each side. You multiplied by $`x`$, and that's allowed only if $`x`$ isn't 0. The answer is 8, so all is well.

## Practice

Solve, and test each answer.

1. $`\frac{x}{2} + \frac{x}{3} = 10`$
2. $`\frac{3x}{4} - 1 = \frac{1}{2}`$
3. $`\frac{x}{5} + 3 = \frac{x}{2}`$
4. $`\frac{x + 4}{3} = \frac{x - 1}{2}`$
5. $`\frac{2x - 1}{3} - \frac{x}{6} = \frac{7}{6}`$
6. $`0.4x - 1.2 = 2`$
7. $`0.05x + 0.1 = 0.35`$
8. $`\frac{x}{12} = \frac{5}{8}`$

:::solution Answers
1. $`x = 12`$. Multiply by 6: $`3x + 2x = 60`$
2. $`x = 2`$. Multiply by 4: $`3x - 4 = 2`$
3. $`x = 10`$. Multiply by 10: $`2x + 30 = 5x`$
4. $`x = 11`$. Multiply by 6: $`2(x + 4) = 3(x - 1)`$
5. $`x = 3`$. Multiply by 6: $`2(2x - 1) - x = 7`$
6. $`x = 8`$. Multiply by 10: $`4x - 12 = 20`$
7. $`x = 5`$. Multiply by 100: $`5x + 10 = 35`$
8. $`x = \frac{15}{2}`$, which is 7.5. Multiply by 12: $`x = \frac{60}{8}`$
:::

## Self-check

> [!CHECK]
> - What do you multiply $`\frac{x}{4} + \frac{1}{6} = 2`$ by, and what does every term become?
> - Why does $`\frac{x - 3}{4}`$ need parentheses once the bar is gone?
> - When is cross multiplying allowed?

## Checkpoint

Fractions no longer slow you down. Next: [AL8](/tracks/algebra/al08-none-one-or-all), where the letter vanishes altogether.
