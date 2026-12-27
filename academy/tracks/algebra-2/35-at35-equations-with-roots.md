---
title: "AT35: Equations with roots"
group: "Unit 3: Polynomials, fractions and roots"
summary: Squaring gets rid of a root. It can also let in a number that doesn't belong, and now you'll see why.
---
## What you'll learn

- how to solve an equation with a root when $`x`$ is outside the root as well
- how to recognize a false solution

## Alone, squared, tested

*Solve $`\sqrt{x + 7} + 5 = x`$.*

1. **Get the root alone.** $`\sqrt{x + 7} = x - 5`$
2. **Square both sides.** The right side is a binomial, so it gets three terms ([AL42](/tracks/algebra/al42-the-square-of-a-sum)):

```math
\begin{aligned}
x + 7 &= (x - 5)^2 \\
x + 7 &= x^2 - 10x + 25 \\
0 &= x^2 - 11x + 18 \\
0 &= (x - 2)(x - 9)
\end{aligned}
```

3. **Test both** in the first equation. For 9: $`\sqrt{16} + 5 = 9`$. That's right. For 2: $`\sqrt{9} + 5 = 8`$, and not 2. So the only solution is 9.

> [!PITFALL]
> Get the root alone **before** you square. $`(\sqrt{x + 7} + 5)^2`$ still has a root in the middle term.

## Where the 2 comes from

Look at the two sides of $`\sqrt{x + 7} = x - 5`$ as graphs:

```graph
alt: The curve y = sqrt(x + 7) starts at (-7, 0) and rises slowly. The line y = x - 5 meets it at (9, 4). A dashed curve, the lower half y = -sqrt(x + 7), meets the line at (2, -3).
title: y = sqrt(x + 7) and y = x - 5
x: -8..12
y: -6..6
xstep: 2
ystep: 2
y = sqrt(x + 7)
y = x - 5
dashed curve (t, -sqrt(t + 7)) for t in -7..12
point (9, 4)
hollow point (2, -3)
```

They meet only once, at 9. For $`x = 2`$, the two sides are 3 and -3. That's wrong, but the squares are equal: $`3^2 = (-3)^2`$. So squaring also finds the solutions of $`-\sqrt{x + 7} = x - 5`$, the dashed curve.

> **Squaring makes $`a`$ and $`-a`$ the same. So it can add solutions, and it never loses one.**

Which ones are false? A root is never negative. So the other side can't be negative, either. Here that means $`x \ge 5`$, and 2 is out.

> [!TIP]
> With a cube root, nothing goes wrong. Different numbers have different cubes, so $`\sqrt[3]{x + 1} = -2`$ simply becomes $`x + 1 = -8`$.

## Practice

1. Solve $`\sqrt{x - 3} = 4`$.
2. Solve $`\sqrt{2x + 1} + 2 = 5`$.
3. Solve $`\sqrt{x} + 3 = 1`$.
4. Solve $`\sqrt{x + 2} = x`$.
5. Solve $`\sqrt{3x + 4} = x`$.
6. Solve $`x - \sqrt{x} = 6`$.
7. Solve $`\sqrt[3]{x + 1} = -2`$.
8. Solve $`\sqrt{x^2 - 9} = 4`$.
9. Solve $`2\sqrt{x + 5} = x + 2`$.
10. Solve $`\sqrt{x + 6} = -x`$.

:::solution Answers
1. $`x = 19`$
2. $`x = 4`$
3. No solution. The root would have to be -2.
4. $`x = 2`$. The other candidate, -1, is false.
5. $`x = 4`$
6. $`x = 9`$. The other candidate, 4, gives 2.
7. $`x = -9`$
8. $`x = 5 \text{ or } x = -5`$
9. $`x = 4`$
10. $`x = -2`$. Here $`x`$ has to be negative, so 3 is false.
:::

## Self-check

> [!CHECK]
> - Why do you get the root alone first?
> - Where do false solutions come from?
> - Why do you never need a test with a cube root?

## Checkpoint

One root is no problem any more. And two of them? [AT36](/tracks/algebra-2/at36-two-roots).
