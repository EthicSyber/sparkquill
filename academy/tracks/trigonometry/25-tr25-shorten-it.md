---
title: "TR25: Shorten it"
group: "Unit 3: Identities"
summary: A long expression with sines and cosines often hides a very short one.
---
## What you'll learn

- three ways to write Pythagoras
- a plan for making expressions shorter

## Pythagoras in three dresses

You know $`\sin^2 x + \cos^2 x = 1`$. Divide every term by $`\cos^2 x`$, and then once more by $`\sin^2 x`$:

```math
\begin{aligned}
\sin^2 x + \cos^2 x &= 1 && \text{on the circle} \\
\tan^2 x + 1 &= \sec^2 x && \text{divided by } \cos^2 x \\
1 + \cot^2 x &= \csc^2 x && \text{divided by } \sin^2 x
\end{aligned}
```

Each of them can be turned around, and that's how you'll meet them most of the time:

```math
1 - \cos^2 x = \sin^2 x \qquad \sec^2 x - 1 = \tan^2 x
```

> [!TIP]
> When you see a **square next to a 1**, think of Pythagoras.

## The plan

1. Is there a square next to a 1? Use Pythagoras.
2. Are there $`\tan`$, $`\cot`$, $`\sec`$ or $`\csc`$? Write them with $`\sin`$ and $`\cos`$.
3. Are there fractions? Bring them to one denominator ([AT28](/tracks/algebra-2/at28-a-common-denominator)).
4. Can you factor something out and cancel it ([AL57](/tracks/algebra/al57-shorten-fractions))?

*Shorten $`\frac{1 - \cos^2 x}{\sin x}`$.*

```math
\frac{1 - \cos^2 x}{\sin x} = \frac{\sin^2 x}{\sin x} = \sin x
```

*Shorten $`\cos x + \sin x \tan x`$.*

```math
\begin{aligned}
\cos x + \sin x \tan x &= \cos x + \frac{\sin^2 x}{\cos x} && \text{the tangent is a fraction} \\
&= \frac{\cos^2 x + \sin^2 x}{\cos x} && \text{one denominator} \\
&= \frac{1}{\cos x} = \sec x && \text{Pythagoras}
\end{aligned}
```

## Treat them like letters

In algebra, $`s^2 - 1`$ is $`(s - 1)(s + 1)`$. It makes no difference if $`s`$ is a sine. *Shorten $`\frac{1 - \sin^2 x}{1 - \sin x}`$.*

```math
\frac{1 - \sin^2 x}{1 - \sin x} = \frac{(1 - \sin x)(1 + \sin x)}{1 - \sin x} = 1 + \sin x
```

> [!PITFALL]
> You can only cancel **factors**. In $`\frac{\sin x + 1}{\sin x}`$, nothing cancels. And the $`x`$ in $`\frac{\sin x}{x}`$ belongs to the sine, so there's nothing to cancel either.

> [!NOTE]
> The short form can be defined in places where the long one isn't. $`\frac{1 - \cos^2 x}{\sin x}`$ has no value at $`x = 0`$, but $`\sin x`$ does. Strictly speaking, the two are equal wherever both have a value.

## Practice

Simplify each expression to a single term, or to a number.

1. Simplify $`\tan x \cos x`$.
2. Simplify $`1 - \sin^2 x`$.
3. Simplify $`\sec^2 x - \tan^2 x`$.
4. Simplify $`\sin x \csc x`$.
5. Simplify $`\frac{\sin^2 x}{1 - \cos^2 x}`$.
6. Simplify $`\frac{\cos x}{\sin x} \cdot \tan x`$.
7. Simplify $`\frac{\tan x}{\sec x}`$.
8. Simplify $`(1 - \sin x)(1 + \sin x)`$.
9. Simplify $`\sin^3 x + \sin x \cos^2 x`$.
10. Simplify $`\frac{\csc x}{\cot x}`$ to one function.

:::solution Answers
1. $`\sin x`$
2. $`\cos^2 x`$
3. $`1`$. That's the second dress, turned around.
4. $`1`$
5. $`1`$
6. $`1`$, because the first factor is one over the second.
7. $`\sin x`$, from $`\frac{\sin x}{\cos x} \cdot \cos x`$.
8. $`\cos^2 x`$, from $`1 - \sin^2 x`$.
9. $`\sin x`$. Factor out $`\sin x`$, and Pythagoras is left.
10. $`\sec x`$, from $`\frac{1}{\sin x} \cdot \frac{\sin x}{\cos x}`$.
:::

## Self-check

> [!CHECK]
> - How do you get the version with the tangent from the one with sine and cosine?
> - What do you think of when you see $`1 - \cos^2 x`$?
> - What may you cancel, and what not?

## Checkpoint

Sometimes you know the short form already, and have to show that it's right: [TR26](/tracks/trigonometry/tr26-prove-it).
