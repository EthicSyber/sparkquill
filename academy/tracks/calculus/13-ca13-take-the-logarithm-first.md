---
title: "CA13: Take the logarithm first"
group: "Unit 1: Derivatives"
summary: Long products and x to the x look hopeless. A logarithm on both sides makes them easy.
---
## What you'll learn

- how to find the derivative through the logarithm
- how to handle a letter in the base and in the exponent
- why the power rule is true for every exponent

## x to the x

For $`x^3`$ there's the power rule, and for $`3^x`$ the rule for exponentials. For $`x^x`$ neither of them works, because the letter is in both places. Take the logarithm of both sides:

```math
\ln y = x \ln x
```

Now take the derivative. On the left, $`y`$ hides inside a logarithm, and on the right there's a product:

```math
\frac{y'}{y} = \ln x + 1
```

Multiply by $`y`$, and write $`x^x`$ for it:

```math
\frac{d}{dx} x^x = x^x(\ln x + 1)
```

## Four steps

1. Take the logarithm of both sides.
2. Take the right side apart, with the rules for logarithms.
3. Take the derivative. The left side is always $`\frac{y'}{y}`$.
4. Multiply by $`y`$.

## A long product

*What's the derivative of $`y = \frac{x^2\sqrt{x + 1}}{(x + 3)^4}`$?* With the product rule and the quotient rule it takes half a page. With the logarithm:

```math
\ln y = 2\ln x + \frac{1}{2}\ln(x + 1) - 4\ln(x + 3)
```

```math
\frac{y'}{y} = \frac{2}{x} + \frac{1}{2(x + 1)} - \frac{4}{x + 3}
```

At $`x = 1`$, the right side is $`2 + \frac{1}{4} - 1 = \frac{5}{4}`$. So at this place, $`y`$ grows by 125 percent of its height for each step.

That's a meaning worth remembering: $`\frac{y'}{y}`$ is the growth **in proportion** to what's there.

## A promise kept

In [CA3](/tracks/calculus/ca03-any-exponent-will-do) you had to trust that the power rule works for every exponent. Here's the proof. For $`y = x^n`$ with any number $`n`$ at all:

```math
\ln y = n \ln x \qquad \frac{y'}{y} = \frac{n}{x} \qquad y' = x^n \cdot \frac{n}{x} = n x^{n - 1}
```

It doesn't matter whether $`n`$ is 5, $`-2`$, $`\frac{1}{2}`$ or even $`\pi`$.

> [!PITFALL]
> Don't forget the last step. $`\ln x + 1`$ is not the derivative of $`x^x`$. It still has to be multiplied by $`y`$.

> [!TIP]
> [`logdiff(x^x)`](/math#logdiff%28x%5Ex%29) goes through the four steps.

## Practice

1. $`y = x^{\pi}`$. What's $`y'`$?
2. Find the derivative of $`x^{2x}`$.
3. Find the derivative of $`x^{\sin x}`$.
4. $`\ln y = 5x`$. What's $`\dfrac{y'}{y}`$?
5. $`y = x^3(x + 1)^2`$. What's $`\dfrac{y'}{y}`$ at $`x = 1`$?
6. How steep is $`y = x^x`$ at $`x = 1`$?
7. $`y = 80`$ and $`y' = 4`$. By how many percent does $`y`$ grow per step?
8. Where is $`y = x^x`$ level? Answer with the place.

:::solution Answers
1. $`\pi x^{\pi - 1}`$
2. $`x^{2x}(2\ln x + 2)`$
3. $`x^{\sin x}\left(\cos x\ln x + \dfrac{\sin x}{x}\right)`$
4. $`5`$
5. $`4`$
6. $`1`$
7. $`5`$ percent
8. $`\dfrac{1}{e}`$, because there the logarithm is $`-1`$.
:::

## Self-check

> [!CHECK]
> - What's always on the left side after the derivative?
> - Why is a sum easier than a product here?
> - What does y'/y tell you?

## Checkpoint

The derivative is a function. So what's the derivative of the derivative? [CA14](/tracks/calculus/ca14-slopes-of-slopes).
