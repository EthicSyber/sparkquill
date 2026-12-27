---
title: "CA8: Rules inside rules"
group: "Unit 1: Derivatives"
summary: A long function looks scary. Ask one question at a time, from the outside in.
---
## What you'll learn

- how to decide which rule comes first
- how to combine the rules
- how to tidy up at the end

## What would you do last?

Imagine you put in a number and calculate the value. **The last thing you'd do tells you the first rule.**

| The last step is | Start with |
|---|---|
| adding or subtracting | term by term |
| multiplying | the product rule |
| dividing | the quotient rule |
| a power, a root, a sine | the chain rule |

*Example:* $`x^2 \sin 3x`$. For $`x = 2`$, you'd calculate $`2^2`$, then $`\sin 6`$, and at last you'd multiply. So start with the product rule. The chain rule comes in on the way, for $`\sin 3x`$.

## A product with a chain in it

| $`u = x^2`$ | $`v = \sin 3x`$ |
|---|---|
| $`u' = 2x`$ | $`v' = 3\cos 3x`$ |

```math
\frac{d}{dx} (x^2 \sin 3x) = 2x\sin 3x + 3x^2 \cos 3x
```

## An onion

$`\sin^3(2x)`$ has three layers: a cube, inside it a sine, and inside that $`2x`$. Peel them off one by one, and multiply:

```math
\frac{d}{dx} (\sin 2x)^3 = 3(\sin 2x)^2 \cdot \cos 2x \cdot 2 = 6\sin^2(2x)\cos 2x
```

## A fraction with a chain in it

```math
\begin{aligned}
\frac{d}{dx} \frac{x}{\sqrt{x^2 + 1}} &= \frac{\sqrt{x^2 + 1} - x \cdot \frac{x}{\sqrt{x^2 + 1}}}{x^2 + 1} \\
&= \frac{(x^2 + 1) - x^2}{(x^2 + 1)\sqrt{x^2 + 1}} \\
&= \frac{1}{(x^2 + 1)\sqrt{x^2 + 1}}
\end{aligned}
```

In the second line, everything was multiplied by the root, above and below. That's how you get rid of a small fraction in a large one ([AT29](/tracks/algebra-2/at29-fractions-in-fractions)).

## Tidy up with a common factor

```math
\begin{aligned}
\frac{d}{dx} (x^2(x + 1)^3) &= 2x(x + 1)^3 + 3x^2(x + 1)^2 \\
&= x(x + 1)^2(2(x + 1) + 3x) \\
&= x(x + 1)^2(5x + 2)
\end{aligned}
```

Factored like this, you see at once where the curve is level: at $`0`$, at $`-1`$ and at $`-\frac{2}{5}`$.

> [!TIP]
> Not sure? Check your result with a number. [`diffquotient(x^2*(x + 1)^3, 1)`](/math#diffquotient%28x%5E2%2A%28x%20%2B%201%29%5E3%2C%201%29) must give the same as your derivative at 1.

## Practice

Find the derivative in problems 1 to 6.

1. $`x\sin 2x`$
2. $`x^2(x - 1)^4`$
3. $`\sin(\cos x)`$
4. $`\sqrt{1 + \sin x}`$
5. $`\dfrac{\sin 2x}{x}`$
6. $`(x + \cos 3x)^2`$
7. How steep is $`y = x\sqrt{x + 5}`$ at $`x = 4`$?
8. Which rule comes first for $`\sqrt{x}\cos x`$: the product rule or the chain rule?

:::solution Answers
1. $`\sin 2x + 2x\cos 2x`$
2. $`2x(x - 1)^4 + 4x^2(x - 1)^3`$
3. $`-\sin x\cos(\cos x)`$
4. $`\dfrac{\cos x}{2\sqrt{1 + \sin x}}`$
5. $`\dfrac{2x\cos 2x - \sin 2x}{x^2}`$
6. $`2(x + \cos 3x)(1 - 3\sin 3x)`$
7. $`\dfrac{11}{3}`$
8. The product rule. Multiplying is the last step.
:::

## Self-check

> [!CHECK]
> - Which question tells you the first rule?
> - How do you go through several layers?
> - Why is a factored result useful?

## Checkpoint

There's a function that is its own derivative: [CA9](/tracks/calculus/ca09-its-own-slope).
