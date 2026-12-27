---
title: "AT29: Fractions in fractions"
group: "Unit 3: Polynomials, fractions and roots"
summary: One multiplication clears all the small fractions at once.
---
## What you'll learn

- how to simplify a fraction that has fractions inside
- where such fractions come from

## Clear them all at once

A fraction stays the same when you multiply above and below by the same number. So choose one that gets rid of every small denominator: **their common denominator**.

*Simplify $`\dfrac{1 + \frac{1}{x}}{1 - \frac{1}{x}}`$.* The small denominators are both $`x`$. Multiply every term by $`x`$, above and below:

```math
\frac{1 + \frac{1}{x}}{1 - \frac{1}{x}} = \frac{x + 1}{x - 1}
```

> [!PITFALL]
> **Every** term gets multiplied, also the ones without a fraction. The 1 becomes $`x`$.

*Simplify $`\dfrac{\frac{1}{2} + \frac{1}{x}}{\frac{1}{4} - \frac{1}{x^2}}`$.* The small denominators are 2, $`x`$, 4 and $`x^2`$. All of them divide $`4x^2`$:

```math
\frac{\frac{1}{2} + \frac{1}{x}}{\frac{1}{4} - \frac{1}{x^2}} = \frac{2x^2 + 4x}{x^2 - 4} = \frac{2x(x + 2)}{(x - 2)(x + 2)} = \frac{2x}{x - 2}
```

## Where they come from

**Two at the same time.** Two resistors next to each other in a circuit, with $`a`$ and $`b`$ ohms, act like a single one with

```math
\frac{1}{\frac{1}{a} + \frac{1}{b}} = \frac{ab}{a + b}
```

For 6 and 3 ohms, that's $`\frac{18}{9} = 2`$. The same formula tells you how long two people need together. That's coming in [AT31](/tracks/algebra-2/at31-work-together).

**How fast something changes.** The average rate of change ([AT8](/tracks/algebra-2/at08-how-fast-it-changes)) of $`\frac{1}{x}`$ from 3 to $`3 + h`$ is a fraction with fractions on top. Multiply above and below by $`3(3 + h)`$:

```math
\frac{\frac{1}{3 + h} - \frac{1}{3}}{h} = \frac{3 - (3 + h)}{3h(3 + h)} = \frac{-h}{3h(3 + h)} = -\frac{1}{3(3 + h)}
```

The $`h`$ below has canceled. That's the step that calculus is built on: now you can ask what happens when $`h`$ gets close to 0.

> [!TIP]
> A single fraction over a single fraction doesn't need any of this. Turn the lower one over and multiply, as always.

## Practice

Simplify.

1. $`\dfrac{\frac{1}{2}}{\frac{3}{x}}`$
2. $`\dfrac{\frac{x}{3}}{\frac{x}{5}}`$
3. $`\dfrac{2 + \frac{1}{x}}{\frac{1}{x}}`$
4. $`\dfrac{1}{1 + \frac{1}{x}}`$
5. $`\dfrac{1 + \frac{3}{x}}{1 - \frac{9}{x^2}}`$
6. $`\dfrac{x - \frac{4}{x}}{1 - \frac{2}{x}}`$
7. $`\dfrac{\frac{1}{x} + \frac{1}{2}}{x + 2}`$
8. $`\dfrac{\frac{1}{x} - \frac{1}{3}}{x - 3}`$
9. $`\dfrac{\frac{1}{x + 1} - 1}{x}`$
10. Two resistors with 20 and 30 ohms are next to each other. How many ohms do they have together?

:::solution Answers
1. $`\frac{x}{6}`$
2. $`\frac{5}{3}`$
3. $`2x + 1`$
4. $`\frac{x}{x + 1}`$
5. $`\frac{x}{x - 3}`$
6. $`x + 2`$
7. $`\frac{1}{2x}`$
8. $`-\frac{1}{3x}`$
9. $`-\frac{1}{x + 1}`$
10. 12, from $`\frac{20 \cdot 30}{20 + 30}`$.
:::

## Self-check

> [!CHECK]
> - By what do you multiply above and below?
> - What happens to a term that isn't a fraction?
> - Why does the value stay the same?

## Checkpoint

You can calculate with these fractions now. Next, there's one in an equation: [AT30](/tracks/algebra-2/at30-x-below-the-line).
