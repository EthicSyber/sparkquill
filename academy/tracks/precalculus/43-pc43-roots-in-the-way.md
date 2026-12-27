---
title: "PC43: Roots in the way"
group: "Unit 4: Limits and rates of change"
summary: When there's nothing to factor, make the fraction longer first.
---
## What you'll learn

- how the conjugate gets rid of a root
- what to do with fractions inside a fraction
- how to choose the right trick

## Make it longer to make it shorter

```math
\lim_{x \to 0} \frac{\sqrt{x + 9} - 3}{x}
```

It's $`\frac{0}{0}`$, and nothing can be factored. But you know a trick with roots ([AT17](/tracks/algebra-2/at17-divide-with-the-conjugate) did it with $`i`$): multiply by the **conjugate**, the same thing with the other sign in the middle. Then $`(a - b)(a + b) = a^2 - b^2`$ makes the root disappear:

```math
\begin{aligned}
\frac{\sqrt{x + 9} - 3}{x} \cdot \frac{\sqrt{x + 9} + 3}{\sqrt{x + 9} + 3} &= \frac{(x + 9) - 9}{x \left(\sqrt{x + 9} + 3\right)} \\
&= \frac{x}{x \left(\sqrt{x + 9} + 3\right)} \\
&= \frac{1}{\sqrt{x + 9} + 3}
\end{aligned}
```

The $`x`$ that caused the trouble is gone. Put in 0, and the limit is $`\frac{1}{3 + 3} = \frac{1}{6}`$.

> **A root minus something, and 0/0? Multiply above and below by the conjugate, and leave the other part in brackets.**

> [!PITFALL]
> Multiply out only the side with the root. If you multiply out the other side, too, you no longer see what cancels.

## The root can be below

*What's $`\lim_{x \to 4} \frac{x - 4}{\sqrt{x} - 2}`$?* The same trick, with $`\sqrt{x} + 2`$:

```math
\frac{(x - 4)\left(\sqrt{x} + 2\right)}{x - 4} = \sqrt{x} + 2
```

So the limit is 4. If you're quick, you see it without the trick: $`x - 4`$ is $`\left(\sqrt{x} - 2\right)\left(\sqrt{x} + 2\right)`$.

## Fractions inside a fraction

```math
\lim_{x \to 0} \frac{\frac{1}{x + 2} - \frac{1}{2}}{x}
```

Put the two small fractions together first ([AT29](/tracks/algebra-2/at29-fractions-in-fractions)):

```math
\frac{1}{x + 2} - \frac{1}{2} = \frac{2 - (x + 2)}{2(x + 2)} = \frac{-x}{2(x + 2)}
```

Divided by $`x`$, that's $`\frac{-1}{2(x + 2)}`$, and the limit is $`-\frac{1}{4}`$.

## Which trick is it?

| You see | Do this |
|---|---|
| polynomials | factor and cancel |
| a root plus or minus something | multiply by the conjugate |
| fractions in the top or in the bottom | write it as one fraction |
| an absolute value | take the two sides one by one |
| a sine or a cosine | [PC48](/tracks/precalculus/pc48-squeezed) |

They all have the same goal: find the factor that makes both parts 0, and cancel it.

## Practice

1. $`\lim_{x \to 0} \dfrac{\sqrt{x + 4} - 2}{x}`$
2. $`\lim_{x \to 9} \dfrac{x - 9}{\sqrt{x} - 3}`$
3. $`\lim_{x \to 1} \dfrac{\sqrt{x + 3} - 2}{x - 1}`$
4. $`\lim_{x \to 0} \dfrac{\frac{1}{x + 3} - \frac{1}{3}}{x}`$
5. $`\lim_{x \to 2} \dfrac{\frac{1}{x} - \frac{1}{2}}{x - 2}`$
6. $`\lim_{x \to 0} \dfrac{x}{\sqrt{x + 1} - 1}`$
7. $`\lim_{x \to 0} \dfrac{\sqrt{1 + x} - \sqrt{1 - x}}{x}`$
8. $`\lim_{x \to 5} \dfrac{\sqrt{x + 4}}{x - 2}`$

:::solution Answers
1. $`\dfrac{1}{4}`$
2. $`6`$
3. $`\dfrac{1}{4}`$
4. $`-\dfrac{1}{9}`$
5. $`-\dfrac{1}{4}`$
6. $`2`$
7. $`1`$
8. $`1`$. It isn't 0/0, so just put it in.
:::

## Self-check

> [!CHECK]
> - What's the conjugate good for?
> - Which side do you multiply out?
> - What do all these tricks have in common?

## Checkpoint

Where you can simply put the number in, a function has a name: [PC44](/tracks/precalculus/pc44-without-lifting-the-pen).
