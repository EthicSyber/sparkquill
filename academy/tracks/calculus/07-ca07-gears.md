---
title: "CA7: Gears"
group: "Unit 1: Derivatives"
summary: One function inside another: their speeds multiply, like gears that turn each other.
---
## What you'll learn

- the chain rule
- how to find the outer and the inner function
- what you must not forget

## Three gears

Three gears turn each other. The first one makes the second one turn 3 times as fast. The second one makes the third one turn 2 times as fast. So the third one turns $`3 \cdot 2 = 6`$ times as fast as the first one. **Speeds multiply.**

It's the same with functions. If $`u`$ changes 3 times as fast as $`x`$, and $`y`$ changes 2 times as fast as $`u`$, then $`y`$ changes 6 times as fast as $`x`$.

## The chain rule

Look at $`y = (x^2 + 1)^5`$. That's a function inside a function ([AT9](/tracks/algebra-2/at09-one-after-another)). The inner one is $`u = x^2 + 1`$, and the outer one is $`u^5`$.

```math
\frac{dy}{dx} = \frac{dy}{du} \cdot \frac{du}{dx}
```

The outer gear turns with $`5u^4`$, and the inner one with $`2x`$. So:

```math
\frac{d}{dx} (x^2 + 1)^5 = 5(x^2 + 1)^4 \cdot 2x = 10x(x^2 + 1)^4
```

With $`f`$ and $`g`$, the same rule looks like this:

```math
f(g(x))' = f'(g(x)) \cdot g'(x)
```

> **Take the derivative of the outer function and leave the inside alone. Then multiply by the derivative of the inside.**

## More examples

| Function | Inside | Derivative |
|---|---|---|
| $`\sin 3x`$ | $`3x`$ | $`3\cos 3x`$ |
| $`\sqrt{x^2 + 9}`$ | $`x^2 + 9`$ | $`\frac{x}{\sqrt{x^2 + 9}}`$ |
| $`\cos(x^2)`$ | $`x^2`$ | $`-2x\sin(x^2)`$ |
| $`(2x - 7)^3`$ | $`2x - 7`$ | $`6(2x - 7)^2`$ |
| $`\sin^2 x`$ | $`\sin x`$ | $`2\sin x\cos x`$ |

The second one in slow motion: the outer function is a root, with the derivative $`\frac{1}{2\sqrt{u}}`$. The inside gives $`2x`$. Multiply, and the 2 cancels.

> [!PITFALL]
> The factor from the inside is the most forgotten thing in all of calculus. $`\sin 3x`$ goes up and down 3 times as fast as $`\sin x`$, so it has to be 3 times as steep. $`\cos 3x`$ alone can't be right.

## Why it's true

In a tiny step, $`x`$ changes by $`h`$, and the inside by about $`g'(x) \cdot h`$. The outer function doesn't see $`x`$ at all. It sees only a tiny step of its input, and answers with $`f'(g(x))`$ times this step. So all in all, the change is $`f'(g(x)) \cdot g'(x) \cdot h`$.

> [!TIP]
> [`diff((x^2 + 1)^5)`](/math#diff%28%28x%5E2%20%2B%201%29%5E5%29) shows the inside and the outside.

## Practice

Find the derivative in problems 1 to 6.

1. $`(3x + 1)^4`$
2. $`\sin 5x`$
3. $`\sqrt{2x + 1}`$
4. $`\cos(x^3)`$
5. $`(x^2 - 4x)^3`$
6. $`\cos^2 x`$
7. How steep is $`y = (2x - 3)^5`$ at $`x = 2`$?
8. A balloon's radius grows by 2 cm per minute. For each cm of radius, the volume grows by 400 cm³ at this moment. How fast does the volume grow, in cm³ per minute?

:::solution Answers
1. $`12(3x + 1)^3`$
2. $`5\cos 5x`$
3. $`\dfrac{1}{\sqrt{2x + 1}}`$
4. $`-3x^2\sin(x^3)`$
5. $`3(x^2 - 4x)^2(2x - 4)`$
6. $`-2\sin x\cos x`$
7. $`10`$
8. $`800`$
:::

## Self-check

> [!CHECK]
> - What do gears have to do with it?
> - What happens to the inside while you take the derivative of the outside?
> - Which factor do people forget?

## Checkpoint

Now you have all the big rules. Time to use several at once: [CA8](/tracks/calculus/ca08-rules-inside-rules).
