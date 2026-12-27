---
title: "PC41: Put the number in"
group: "Unit 4: Limits and rates of change"
summary: For most functions, the limit is simply the value. Here's why, and when it isn't.
---
## What you'll learn

- the rules for sums, products and quotients of limits
- when you can put the number in
- what to do with functions inside functions

## Limits follow the arithmetic

If $`f(x)`$ gets close to 3 and $`g(x)`$ gets close to 5, then $`f(x) + g(x)`$ gets close to 8. What else could it do? The same works for the other operations:

| Limit of | is |
|---|---|
| $`f(x) + g(x)`$ | the sum of the limits |
| $`c \cdot f(x)`$ | $`c`$ times the limit |
| $`f(x) \cdot g(x)`$ | the product of the limits |
| $`\frac{f(x)}{g(x)}`$ | the quotient of the limits, **if the one below isn't 0** |
| $`f(x)^n`$ | the power of the limit |
| $`\sqrt{f(x)}`$ | the root of the limit, if it's above 0 |

And two limits are obvious: $`x`$ goes to $`a`$ as $`x`$ goes to $`a`$, and a plain number stays what it is.

## From the rules to a shortcut

With them, you can take any polynomial apart:

```math
\begin{aligned}
\lim_{x \to 2} (x^3 - 4x + 1) &= 2^3 - 4 \cdot 2 + 1 \\
&= 1
\end{aligned}
```

Every $`x`$ became a 2. So you can skip all the steps in between:

> **For polynomials, and for fractions of them where the bottom isn't 0, put the number in.**

It works for roots, powers, sines, cosines, exponentials and logarithms, too, everywhere inside their domain:

```math
\lim_{x \to 3} \frac{x^2 + 1}{x - 1} = \frac{10}{2} = 5
```

```math
\lim_{x \to 0} \left(e^x + \cos x\right) = 1 + 1 = 2
```

## From the inside out

*What's $`\lim_{x \to 4} \sqrt{x^2 + 9}`$?* The inside goes to 25, and the root of something close to 25 is close to 5. So the limit is 5. A function in a function goes step by step, from the inside out.

## And when it doesn't work?

Put the number in **first**, always. There are three results:

| You get | What it means |
|---|---|
| a number | You're done |
| $`\frac{5}{0}`$, something over 0 | No finite limit. See [PC46](/tracks/precalculus/pc46-up-and-away) |
| $`\frac{0}{0}`$ | Nothing is decided yet. See [PC42](/tracks/precalculus/pc42-zero-over-zero) |

> [!PITFALL]
> The rules need limits that exist. $`\lim_{x \to 0} x \cdot \frac{1}{x}`$ is 1, but you can't get it as a product, because $`\frac{1}{x}`$ has no limit at 0.

## Rules help with unknown functions

You only know $`\lim_{x \to 1} f(x) = 6`$ and $`\lim_{x \to 1} g(x) = -2`$. That's enough for

```math
\lim_{x \to 1} \frac{f(x) + 4}{g(x)} = \frac{6 + 4}{-2} = -5
```

## Practice

In problems 6 to 8, $`f(x)`$ goes to 6 and $`g(x)`$ goes to $`-2`$ as $`x`$ goes to 1.

1. $`\lim_{x \to 3} (x^2 - 2x)`$
2. $`\lim_{x \to -1} (2x^3 + 5)`$
3. $`\lim_{x \to 2} \dfrac{x + 4}{x^2 - 1}`$
4. $`\lim_{x \to 6} \sqrt{3x - 2}`$
5. $`\lim_{x \to 0} \dfrac{\cos x}{e^x + 1}`$
6. What's the limit of $`3f(x) - g(x)`$?
7. What's the limit of $`f(x) \cdot g(x)^2`$?
8. What's the limit of $`\sqrt{f(x) + 5g(x) + 8}`$?
9. $`\lim_{x \to 2} (x^2 + k) = 10`$. What's $`k`$?

:::solution Answers
1. $`3`$
2. $`3`$
3. $`2`$
4. $`4`$
5. $`\dfrac{1}{2}`$
6. $`20`$
7. $`24`$
8. $`2`$
9. $`6`$
:::

## Self-check

> [!CHECK]
> - What do you try first with every limit?
> - Which rule has a condition, and which one?
> - Which result means that nothing is decided yet?

## Checkpoint

The interesting limits start where putting it in fails: [PC42](/tracks/precalculus/pc42-zero-over-zero).
