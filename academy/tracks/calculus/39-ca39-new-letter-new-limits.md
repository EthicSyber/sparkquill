---
title: "CA39: New letter, new limits"
group: "Unit 3: Integrals"
summary: How substitution works between two limits, and when an x is left over.
---
## What you'll learn

- how to change the limits together with the letter
- why you never have to go back to $`x`$ then
- what to do with an $`x`$ that's left

## The limits belong to the letter

In $`\int_0^2`$, the 0 and the 2 are values of $`x`$. If you swap $`x`$ for $`u`$, the limits have to be values of $`u`$. So put the old limits into the formula for $`u`$.

*What's $`\int_0^2 2x\sqrt{x^2 + 5} \, dx`$?* Take $`u = x^2 + 5`$ and $`du = 2x \, dx`$.

| Limit for $`x`$ | Limit for $`u`$ |
|---|---|
| $`0`$ | $`0^2 + 5 = 5`$ |
| $`2`$ | $`2^2 + 5 = 9`$ |

```math
\int_0^2 2x\sqrt{x^2 + 5} \, dx = \int_5^9 \sqrt{u} \, du = \left[\frac{2}{3}u^{3/2}\right]_5^9 = 18 - \frac{10\sqrt{5}}{3}
```

You're done. There's no way back to $`x`$, because an integral with limits is just a number.

```graph
alt: Two curves with equal areas. On the left the curve y = 2x times e to the minus x squared from 0 to 1, on the right, moved over by 3, the curve y = e to the minus u from u = 0 to 1. Both filled areas are 1 minus 1 over e, about 0.632.
title: Before and after: another shape, the same area
x: -0.5..5
y: -0.2..1.4
xstep: 1
ystep: 0.5
y = 2x*e^(-x^2) for 0..2.4
area 2x*e^(-x^2) for 0..1
curve (t, e^(3 - t)) for t in 3..5
area e^(3 - x) for 3..4
text (0.95, 1.1) "0.632"
text (3.7, 1.1) "0.632"
```

## An x that's left over

*What's $`\int x\sqrt{x + 1} \, dx`$?* With $`u = x + 1`$ and $`du = dx`$, an $`x`$ is left. But now you can solve for it: $`x = u - 1`$.

```math
\begin{aligned}
\int x\sqrt{x + 1} \, dx &= \int (u - 1)\sqrt{u} \, du = \int \left(u^{3/2} - u^{1/2}\right) du \\
&= \frac{2}{5}(x + 1)^{5/2} - \frac{2}{3}(x + 1)^{3/2} + C
\end{aligned}
```

The substitution moved the sum out from under the root, and after that you could multiply out. That's often the point of it.

It works with squares, too. In $`\int x^3 \sqrt{x^2 + 1} \, dx`$, one $`x`$ goes into $`du`$, and the $`x^2`$ that's left is $`u - 1`$.

> [!PITFALL]
> Don't mix the two ways. **Either** change the limits and stay with $`u`$, **or** go back to $`x`$ and use the old limits. Old limits in the new letter give a wrong number.

> [!NOTE]
> The new limits may be the wrong way around. For $`\int_0^1 e^{-x} \, dx`$ with $`u = -x`$, you get $`-\int_0^{-1} e^u \, du`$. That's fine. Flipping it takes care of the minus sign: $`\int_{-1}^0 e^u \, du`$.

## Practice

1. $`\int_0^1 2x(x^2 + 1)^3 \, dx`$. What are the new limits for $`u = x^2 + 1`$?
2. What's the value of the integral in problem 1?
3. $`\int_0^{\pi/2} \sin^2 x \cos x \, dx`$
4. $`\int_1^e \dfrac{\ln x}{x} \, dx`$
5. $`\int_0^1 x e^{x^2} \, dx`$
6. $`\int_0^4 \dfrac{1}{\sqrt{2x + 1}} \, dx`$
7. $`\int_0^3 \dfrac{2x}{x^2 + 1} \, dx`$
8. $`\int x(x - 2)^5 \, dx`$

:::solution Answers
1. From $`1`$ to $`2`$.
2. $`\dfrac{15}{4}`$
3. $`\dfrac{1}{3}`$
4. $`\dfrac{1}{2}`$
5. $`\dfrac{e - 1}{2}`$
6. $`2`$
7. $`\ln 10`$
8. $`\dfrac{(x - 2)^7}{7} + \dfrac{(x - 2)^6}{3} + C`$
:::

## Self-check

> [!CHECK]
> - Where do the new limits come from?
> - Why don't you need to go back to $`x`$?
> - What do you do when an $`x`$ is left over?

## Checkpoint

You have the tools. Now for what they can do: [CA40](/tracks/calculus/ca40-between-two-curves).
