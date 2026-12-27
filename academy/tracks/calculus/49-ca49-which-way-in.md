---
title: "CA49: Which way in?"
group: "Unit 4: More ways to integrate"
summary: A few questions, in the right order, find the method.
---
## What you'll learn

- how to choose a method without guessing
- how two methods work together
- how to tell that no formula exists

## Integrals look alike

Derivatives are a craft: follow the rules, and you arrive. Integrals are more like chess. Tiny changes make a completely different problem:

| Integral of | Method |
|---|---|
| $`x\sqrt{1 - x^2}`$ | substitution |
| $`\sqrt{1 - x^2}`$ | triangle |
| $`\frac{1}{\sqrt{1 - x^2}}`$ | from the table |
| $`x e^x`$ | by parts |
| $`x e^{x^2}`$ | substitution |
| $`e^{x^2}`$ | no formula |

## Five questions

1. **Can you make it simpler?** Multiply out, split a fraction, cancel, use an identity. $`\frac{(x + 1)^2}{x}`$ is $`x + 2 + \frac{1}{x}`$, and that's no problem at all.
2. **Is it in the table?** Maybe with $`ax + b`$ instead of $`x`$ ([CA31](/tracks/calculus/ca31-rules-in-reverse)).
3. **Is there an inside with its slope next to it?** Substitute ([CA38](/tracks/calculus/ca38-gears-in-reverse)).
4. **What kind is it?**
   - a product of two different kinds, or a lonely logarithm: by parts ([CA44](/tracks/calculus/ca44-the-product-rule-backwards))
   - a fraction of polynomials: take it apart ([CA48](/tracks/calculus/ca48-taken-apart))
   - powers of sine and cosine: odd or even ([CA46](/tracks/calculus/ca46-powers-of-waves))
   - a root of a square plus or minus a square: a triangle ([CA47](/tracks/calculus/ca47-a-triangle-under-the-root))
5. **Still stuck?** Substitute the ugliest part, even if its slope isn't there, and look at what you get.

## Two in a row

*What's $`\int e^{\sqrt{x}} \, dx`$?* Nothing fits, so question 5: $`u = \sqrt{x}`$. Then $`x = u^2`$ and $`dx = 2u \, du`$. Suddenly it's a job for integration by parts:

```math
\int e^{\sqrt{x}} \, dx = \int 2u e^u \, du = 2(u - 1) e^u + C = 2(\sqrt{x} - 1) e^{\sqrt{x}} + C
```

*What's $`\int \frac{e^x}{e^{2x} - 1} \, dx`$?* With $`u = e^x`$ it's $`\int \frac{1}{u^2 - 1} \, du`$, and that's a fraction to take apart:

```math
\int \frac{e^x}{e^{2x} - 1} \, dx = \int \frac{1}{u^2 - 1} \, du = \frac{1}{2} \ln\left|\frac{e^x - 1}{e^x + 1}\right| + C
```

## The ones without a formula

Some harmless looking functions have no antiderivative that you could write down with powers, waves, exponentials and logarithms. The best known are:

```math
e^{-x^2} \qquad \frac{\sin x}{x} \qquad \frac{1}{\ln x} \qquad \sqrt{1 + x^3}
```

It's not that nobody was clever enough. In the 1830s, Joseph Liouville found a way to **prove** that it can't be done. The area is there, you can see it in the graph. It just doesn't have a name made of the old functions. What you do then is the next lesson.

> [!PITFALL]
> Different methods can give answers that look different: $`\sin^2 x`$ and $`-\cos^2 x`$ are both antiderivatives of $`2\sin x \cos x`$. They differ only by a constant, so both are right. If in doubt, take the derivative.

> [!TIP]
> [`integrate(e^(sqrt(x)))`](/math#integrate%28e%5E%28sqrt%28x%29%29%29) tells you its way in, step by step. Say yours out loud first, and then compare.

## Practice

Decide on the method before you calculate.

1. $`\int x e^{-x} \, dx`$
2. $`\int x e^{x^2} \, dx`$
3. $`\int \dfrac{1}{x^2 + 5x + 6} \, dx`$
4. $`\int \sin^3 x \cos x \, dx`$
5. $`\int \dfrac{\ln x}{x} \, dx`$
6. $`\int \dfrac{1}{x^2 + 9} \, dx`$
7. $`\int \cos\sqrt{x} \, dx`$
8. $`\int \dfrac{x}{\sqrt{x + 1}} \, dx`$
9. $`\int \dfrac{(x + 1)^2}{x} \, dx`$
10. Which of the two has no formula, $`\int \cos(x^2) \, dx`$ or $`\int x\cos(x^2) \, dx`$?

:::solution Answers
1. $`-(x + 1) e^{-x} + C`$, by parts.
2. $`\dfrac{e^{x^2}}{2} + C`$, by substitution.
3. $`\ln\left|\dfrac{x + 2}{x + 3}\right| + C`$, taken apart.
4. $`\dfrac{\sin^4 x}{4} + C`$, by substitution.
5. $`\dfrac{(\ln x)^2}{2} + C`$, by substitution.
6. $`\dfrac{1}{3} \arctan\dfrac{x}{3} + C`$, from the table.
7. $`2\sqrt{x} \sin\sqrt{x} + 2\cos\sqrt{x} + C`$, by substitution, then by parts.
8. $`\dfrac{2(x + 1)^{3/2}}{3} - 2\sqrt{x + 1} + C`$, with $`u = x + 1`$.
9. $`\dfrac{x^2}{2} + 2x + \ln|x| + C`$, multiplied out and split.
10. The first one. In the second one, the slope of the inside is there.
:::

## Self-check

> [!CHECK]
> - What do you try before any method at all?
> - What's the sign that integration by parts will help?
> - What does it mean that a function has no formula for its antiderivative?

## Checkpoint

No formula? No problem: [CA50](/tracks/calculus/ca50-when-no-formula-helps).
