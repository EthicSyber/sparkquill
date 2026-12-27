---
title: "TR24: Always true"
group: "Unit 3: Identities"
summary: Some equations are true for a few angles. Others are true for all of them, and those are tools.
---
## What you'll learn

- what an identity is
- how to show that an equation is none
- which identities you know already

## Two kinds of equations

Look at these two:

- $`\sin x = \frac{1}{2}`$ is true for 30°, for 150° and for a few more. You **solve** it.
- $`\sin(-x) = -\sin x`$ is true whatever you put in. There's nothing to solve.

> **An identity is an equation that's true for every value for which both sides are defined.**

An identity lets you put one side in the place of the other, anywhere, at any time. That's why it's worth collecting them.

## See it

Draw both sides as two graphs. If it's an identity, there's only one curve to see. Here, one curve is $`y = \cos 2x`$. The other one is $`y = 1 - c \sin^2 x`$, and you choose the number $`c`$:

```graph
alt: Two waves. One is the cosine of 2x. The other one is 1 minus c times the square of the sine of x, with a slider for c. When c is 2, the two curves are the same.
title: When do they fall together?
x: -3.5..7
y: -3..2
xstep: pi/2
ystep: 1
slider c = 1 (0..4 step 0.5)
y = cos(2x)
y = 1 - c*sin(x)^2
```

At $`c = 2`$, the second curve disappears behind the first one. That's a strong hint, but a picture is no proof. You'll prove it in [TR30](/tracks/trigonometry/tr30-twice-the-angle).

At every other $`c`$, the curves still **touch**, for example at 0. So the equation has solutions there, but it's no identity.

## One number is enough to say no

*Is $`\sin 2x = 2\sin x`$ an identity?* Try 90°:

```math
\sin 180^\circ = 0 \qquad 2\sin 90^\circ = 2
```

The two sides are different, so it isn't one. A single place like that is called a **counterexample**, and it settles the question.

> [!PITFALL]
> It doesn't work the other way round. At $`x = 0`$, both sides of $`\sin 2x = 2\sin x`$ are 0. A number that fits proves nothing. Don't test with 0 or 90° alone, because too many wrong equations are true there. Take something like 30° or 1.

## What you have already

| Family | Identities |
|---|---|
| Quotients | $`\tan x = \frac{\sin x}{\cos x}`$, $`\cot x = \frac{\cos x}{\sin x}`$ |
| Upside down | $`\sec x = \frac{1}{\cos x}`$, $`\csc x = \frac{1}{\sin x}`$ |
| Pythagoras | $`\sin^2 x + \cos^2 x = 1`$ |
| Mirrors | $`\sin(-x) = -\sin x`$, $`\cos(-x) = \cos x`$, $`\tan(-x) = -\tan x`$ |
| Partners | $`\sin\left(\frac{\pi}{2} - x\right) = \cos x`$, $`\cos\left(\frac{\pi}{2} - x\right) = \sin x`$ |
| Turns | $`\sin(x + \pi) = -\sin x`$, $`\cos(x + \pi) = -\cos x`$ |

They come from [TR9](/tracks/trigonometry/tr09-three-upside-down), [TR10](/tracks/trigonometry/tr10-one-gives-the-others) and [TR11](/tracks/trigonometry/tr11-mirrors-and-turns). Everything in this unit is built from them.

> [!TIP]
> The [math tools](/math#verify%28sin%282x%29%20=%202sin%28x%29%29) can check an equation for you: `verify(sin(2x) = 2sin(x))`. You get a proof, or a place where the two sides are different.

## Practice

Is it an identity? Answer with yes or no.

1. Is $`\cos(-x) = \cos x`$ an identity?
2. Is $`\cos 2x = 2\cos x`$ an identity?
3. Is $`\sin(x + \pi) = \sin x`$ an identity?
4. Is $`\sin(x + 2\pi) = \sin x`$ an identity?
5. Is $`\sin x + \cos x = 1`$ an identity?
6. Is $`\tan x \cdot \cos x = \sin x`$ an identity?
7. Is $`\cos^2 x = 1 - \sin^2 x`$ an identity?
8. Is $`\sqrt{1 - \sin^2 x} = \cos x`$ an identity?

And two with numbers:

9. How large is the difference $`\cos 2x - 2\cos x`$ at $`x = 60^\circ`$?
10. How large is $`\sin^2 x + \cos^2 x`$ at $`x = 17^\circ`$?

:::solution Answers
1. Yes. The mirror image is just as far across.
2. No. At $`x = 0`$, the left side is 1, and the right side is 2.
3. No. Half a turn changes the sign.
4. Yes, a full turn.
5. No. It's true at 0 and at 90°, but not at 45°.
6. Yes, because the cosine cancels.
7. Yes. That's Pythagoras, solved for one of the squares.
8. No. At 180°, the root is 1, but the cosine is -1. The root is never negative.
9. $`-\frac{3}{2}`$, from $`-\frac{1}{2} - 1`$.
10. $`1`$, as for every angle. You don't need a calculator.
:::

## Self-check

> [!CHECK]
> - What's the difference between an equation to solve and an identity?
> - How do you show that an equation is no identity?
> - Why is $`x = 0`$ a bad test?

## Checkpoint

What do you do with identities? The first thing is to make long things short: [TR25](/tracks/trigonometry/tr25-shorten-it).
