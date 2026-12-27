---
title: "AT30: Equations with x below the line"
group: "Unit 3: Polynomials, fractions and roots"
summary: Multiply by the common denominator, and the fractions are gone. But look out for a solution that was never allowed.
---
## What you'll learn

- how to solve an equation with $`x`$ in a denominator
- why some results don't count

## Three steps and a check

*Solve $`\dfrac{1}{x} + \dfrac{1}{x + 1} = \dfrac{5}{6}`$.*

1. **What can't $`x`$ be?** A denominator can't be 0. So $`x`$ can't be 0 or -1.
2. **Multiply both sides by the common denominator**, $`6x(x + 1)`$. All the fractions disappear:

```math
\begin{aligned}
6(x + 1) + 6x &= 5x(x + 1) \\
12x + 6 &= 5x^2 + 5x \\
0 &= 5x^2 - 7x - 6 \\
0 &= (x - 2)(5x + 3) \\
x &= 2 \text{ or } x = -\frac{3}{5}
\end{aligned}
```

3. **Compare with step 1.** Neither 2 nor $`-\frac{3}{5}`$ is forbidden, so both are solutions.

> [!TIP]
> When there's one fraction on each side, multiplying by both denominators means multiplying crosswise. $`\frac{3}{x - 1} = \frac{2}{x}`$ becomes $`3x = 2(x - 1)`$, so $`x = -2`$.

## The solution that isn't one

*Solve $`\dfrac{x}{x - 3} + 1 = \dfrac{3}{x - 3}`$.* Here $`x`$ can't be 3. Multiply by $`x - 3`$:

```math
\begin{aligned}
x + (x - 3) &= 3 \\
2x &= 6 \\
x &= 3
\end{aligned}
```

But 3 is forbidden. Put it in, and you divide by 0. So there's **no solution**.

**Where did the 3 come from?** You multiplied both sides by $`x - 3`$. For $`x = 3`$, that's multiplying by 0, and afterward both sides are 0, whatever they were before. So the new equation is true for 3, and the old one isn't.

> **Multiplying by something with $`x`$ in it can add solutions. So compare the results with the numbers that $`x`$ can't be.**

> [!PITFALL]
> Multiply **every** term, also the ones without a fraction. The 1 above became $`x - 3`$.

> [!NOTE]
> An equation isn't a sum. In $`\frac{1}{x} + \frac{1}{2}`$ there's no other side, so you can't multiply the denominators away. You need a common denominator there, and it stays.

## Practice

1. Solve $`\frac{6}{x} = 2`$.
2. Solve $`\frac{4}{x + 1} = \frac{2}{x}`$.
3. Solve $`\frac{1}{x} + \frac{1}{4} = \frac{1}{2}`$.
4. Solve $`\frac{5}{x - 2} = x + 2`$.
5. Solve $`\frac{x}{x - 1} = \frac{1}{x - 1}`$.
6. Solve $`x + \frac{2}{x} = 3`$.
7. Solve $`\frac{x}{x + 4} = \frac{2}{x}`$.
8. Solve $`\frac{1}{x - 1} + \frac{1}{x + 1} = \frac{2}{x^2 - 1}`$.
9. Solve $`\frac{x^2 - 9}{x - 3} = 5`$.
10. Solve $`\frac{x^2 - 9}{x - 3} = 6`$.

:::solution Answers
1. $`x = 3`$
2. $`x = 1`$
3. $`x = 4`$
4. $`x = 3 \text{ or } x = -3`$
5. No solution. The only candidate is 1, and that's forbidden.
6. $`x = 1 \text{ or } x = 2`$
7. $`x = 4 \text{ or } x = -2`$
8. No solution. You get 1, and that's forbidden.
9. $`x = 2`$
10. No solution. $`x + 3 = 6`$ gives 3, and that's forbidden.
:::

## Self-check

> [!CHECK]
> - What do you write down before you multiply?
> - Where do false solutions come from?
> - Which term is forgotten most often?

## Checkpoint

You can solve them. What are they good for? Work, travel, and everything else that's shared: [AT31](/tracks/algebra-2/at31-work-together).
