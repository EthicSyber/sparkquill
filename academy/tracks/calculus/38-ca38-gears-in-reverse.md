---
title: "CA38: Gears in reverse"
group: "Unit 3: Integrals"
summary: Substitution is the chain rule, read backwards.
---
## What you'll learn

- how to spot a chain rule that has already happened
- how to swap in a new letter, $`dx`$ and all
- how to fix a factor that's missing

## Look for the inside and its slope

The chain rule ([CA7](/tracks/calculus/ca07-gears)) multiplies by the slope of the inside. The derivative of $`\sin(x^2)`$ is $`\cos(x^2) \cdot 2x`$. Read it backwards:

```math
\int \cos(x^2) \cdot 2x \, dx = \sin(x^2) + C
```

The sign to look for: there's a function **inside** another one, here $`x^2`$, and **its derivative is there as a factor**, here $`2x`$.

## A new letter

Call the inside $`u`$. This is called **substitution**:

```math
u = x^2 \qquad \frac{du}{dx} = 2x \qquad du = 2x \, dx
```

The last step treats $`du`$ and $`dx`$ like tiny lengths: if $`x`$ moves by $`dx`$, then $`u`$ moves $`2x`$ times as far. Now swap everything. $`x^2`$ becomes $`u`$, and $`2x\,dx`$ becomes $`du`$:

```math
\int \cos(x^2) \cdot 2x \, dx = \int \cos u \, du = \sin u + C = \sin(x^2) + C
```

The hard integral turned into one from the table. Don't forget to put $`x`$ back at the end.

## A missing factor

*What's $`\int x (x^2 + 1)^4 \, dx`$?* The inside is $`u = x^2 + 1`$ with $`du = 2x \, dx`$. There's an $`x`$, but the 2 is missing. A missing **number** is no problem: $`x \, dx = \frac{1}{2} \, du`$.

```math
\int x(x^2 + 1)^4 \, dx = \frac{1}{2} \int u^4 \, du = \frac{u^5}{10} + C = \frac{(x^2 + 1)^5}{10} + C
```

A missing $`x`$ can't be fixed like that. $`\int \cos(x^2) \, dx`$ has no $`x`$ in front, and in fact nobody can write down its antiderivative with the functions you know.

## Three common shapes

If the inside is $`ax + b`$, its slope is a number, so it always works. **Divide by that number:**

```math
\int e^{3x} \, dx = \frac{e^{3x}}{3} + C \qquad \int (2x - 1)^5 \, dx = \frac{(2x - 1)^6}{12} + C
```

If the top of a fraction is the derivative of the bottom, the answer is a logarithm:

```math
\int \frac{2x}{x^2 + 1} \, dx = \int \frac{1}{u} \, du = \ln(x^2 + 1) + C
```

And tangent is a fraction like that. With $`u = \cos x`$ and $`du = -\sin x \, dx`$:

```math
\int \tan x \, dx = \int \frac{\sin x}{\cos x} \, dx = -\ln|\cos x| + C
```

> [!PITFALL]
> Every $`x`$ has to go. If you've written $`u`$ and there's still an $`x`$ in the integral, you can't integrate yet. Try another $`u`$, or see [CA39](/tracks/calculus/ca39-new-letter-new-limits).

> [!TIP]
> Good candidates for $`u`$: what's in brackets, what's under a root, what's in an exponent, the bottom of a fraction. [`usub(2x*cos(x^2), x^2)`](/math#usub%282x%2Acos%28x%5E2%29%2C%20x%5E2%29) shows every step.

## Practice

1. $`\int 3x^2 (x^3 + 2)^4 \, dx`$
2. $`\int \cos(5x) \, dx`$
3. $`\int x e^{x^2} \, dx`$
4. $`\int \dfrac{x^2}{x^3 + 1} \, dx`$
5. $`\int \sin^3 x \cos x \, dx`$
6. $`\int \dfrac{\ln x}{x} \, dx`$
7. $`\int \sqrt{2x + 1} \, dx`$
8. $`\int \dfrac{e^x}{e^x + 1} \, dx`$
9. $`\int \dfrac{1}{4x - 3} \, dx`$

:::solution Answers
1. $`\dfrac{(x^3 + 2)^5}{5} + C`$
2. $`\dfrac{\sin(5x)}{5} + C`$
3. $`\dfrac{e^{x^2}}{2} + C`$
4. $`\dfrac{\ln|x^3 + 1|}{3} + C`$
5. $`\dfrac{\sin^4 x}{4} + C`$
6. $`\dfrac{(\ln x)^2}{2} + C`$
7. $`\dfrac{(2x + 1)^{3/2}}{3} + C`$
8. $`\ln(e^x + 1) + C`$
9. $`\dfrac{\ln|4x - 3|}{4} + C`$
:::

## Self-check

> [!CHECK]
> - Which two things do you look for before you substitute?
> - What becomes of $`dx`$?
> - Why can you fix a missing 2, but not a missing $`x`$?

## Checkpoint

With limits, substitution gets even shorter: [CA39](/tracks/calculus/ca39-new-letter-new-limits).
