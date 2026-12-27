---
title: "TR26: Prove it"
group: "Unit 3: Identities"
summary: A proof is a path from one side to the other. Here's how to find one.
---
## What you'll learn

- how to write down a proof of an identity
- four ideas that help when you're stuck

## One side at a time

To prove an identity, take **one side**, change it step by step, and end at the other side. *Prove $`\tan x + \cot x = \sec x \csc x`$.*

Start with the left side, because there's more to do:

```math
\begin{aligned}
\tan x + \cot x &= \frac{\sin x}{\cos x} + \frac{\cos x}{\sin x} && \text{only sines and cosines} \\
&= \frac{\sin^2 x + \cos^2 x}{\sin x \cos x} && \text{one denominator} \\
&= \frac{1}{\sin x \cos x} && \text{Pythagoras} \\
&= \sec x \csc x && \text{and that's the right side}
\end{aligned}
```

> [!PITFALL]
> Don't start with the equation you want to prove and do the same to both sides until something true comes out. You'd be using what you still have to show. From the false $`-1 = 1`$, you get the true $`1 = 1`$ by squaring. That doesn't make it right.

## Four ideas

**1. Start with the longer side.** It's easier to make something shorter than to guess how to make it longer.

**2. Turn everything into sines and cosines.** It isn't always the shortest way, but it's almost always one.

**3. Keep an eye on the goal.** If the other side has only cosines, get rid of the sines.

**4. Multiply by the partner.** For $`1 - \cos x`$, that's $`1 + \cos x`$, because the product is $`1 - \cos^2 x = \sin^2 x`$. It's the trick with the conjugate from [AT17](/tracks/algebra-2/at17-divide-with-the-conjugate).

*Prove $`\frac{\sin x}{1 - \cos x} = \frac{1 + \cos x}{\sin x}`$.*

```math
\begin{aligned}
\frac{\sin x}{1 - \cos x} &= \frac{\sin x (1 + \cos x)}{(1 - \cos x)(1 + \cos x)} && \text{top and bottom times the partner} \\
&= \frac{\sin x (1 + \cos x)}{\sin^2 x} && \text{Pythagoras below} \\
&= \frac{1 + \cos x}{\sin x} && \text{cancel } \sin x
\end{aligned}
```

## Meeting in the middle

You may also change **both** sides, each one on its own, until they meet. *Prove $`(\sin x + \cos x)^2 - 1 = 2\sin^2 x \cot x`$.*

```math
\begin{aligned}
(\sin x + \cos x)^2 - 1 &= \sin^2 x + 2\sin x \cos x + \cos^2 x - 1 && \text{the left side} \\
&= 2\sin x \cos x && \text{Pythagoras} \\
2\sin^2 x \cot x &= 2\sin^2 x \cdot \frac{\cos x}{\sin x} && \text{the right side} \\
&= 2\sin x \cos x && \text{cancel } \sin x
\end{aligned}
```

Both are equal to the same thing, so they're equal to each other.

> [!TIP]
> When you're stuck, put in a number first. If the two sides are different at 1 or at 30°, you can stop looking, because there is no proof.

## Practice

Prove each identity. There's more than one right path. The answers show a short one.

1. Prove $`\cos x \tan x = \sin x`$.
2. Prove $`\sin x \cot x = \cos x`$.
3. Prove $`(1 - \cos x)(1 + \cos x) = \sin^2 x`$.
4. Prove $`\sec x - \cos x = \sin x \tan x`$.
5. Prove $`\frac{\sin x}{\csc x} + \frac{\cos x}{\sec x} = 1`$.
6. Prove $`\sin^4 x - \cos^4 x = \sin^2 x - \cos^2 x`$.
7. Prove $`\frac{1}{1 - \sin x} + \frac{1}{1 + \sin x} = 2\sec^2 x`$.
8. Prove $`\frac{\cos x}{1 + \sin x} = \sec x - \tan x`$.

:::solution Answers
1. $`\cos x \tan x = \cos x \cdot \frac{\sin x}{\cos x} = \sin x`$
2. $`\sin x \cot x = \sin x \cdot \frac{\cos x}{\sin x} = \cos x`$
3. $`(1 - \cos x)(1 + \cos x) = 1 - \cos^2 x = \sin^2 x`$
4. $`\sec x - \cos x = \frac{1 - \cos^2 x}{\cos x} = \frac{\sin^2 x}{\cos x} = \sin x \tan x`$
5. $`\frac{\sin x}{\csc x} + \frac{\cos x}{\sec x} = \sin^2 x + \cos^2 x = 1`$
6. $`\sin^4 x - \cos^4 x = (\sin^2 x - \cos^2 x)(\sin^2 x + \cos^2 x) = \sin^2 x - \cos^2 x`$, a difference of squares.
7. $`\frac{1}{1 - \sin x} + \frac{1}{1 + \sin x} = \frac{1 + \sin x + 1 - \sin x}{1 - \sin^2 x} = \frac{2}{\cos^2 x} = 2\sec^2 x`$
8. $`\frac{\cos x}{1 + \sin x} = \frac{\cos x(1 - \sin x)}{1 - \sin^2 x} = \frac{1 - \sin x}{\cos x} = \sec x - \tan x`$, with the partner.
:::

## Self-check

> [!CHECK]
> - Why isn't it enough to change both sides of the equation until something true comes out?
> - With which side do you start?
> - When does the partner of a denominator help?

## Checkpoint

So far, every angle was the same. What if two different ones meet? [TR27](/tracks/trigonometry/tr27-the-cosine-of-a-difference).
