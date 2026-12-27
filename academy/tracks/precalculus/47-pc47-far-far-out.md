---
title: "PC47: Far, far out"
group: "Unit 4: Limits and rates of change"
summary: What's left of a function when x is a billion? Usually very little.
---
## What you'll learn

- limits as $`x`$ goes to $`\infty`$ and $`-\infty`$
- how to divide by the highest power, also with roots
- who wins the race: powers, exponentials or logarithms

## Divide by the highest power

You know the method from [AT33](/tracks/algebra-2/at33-far-out). Now it has a notation. $`\frac{1}{x}`$, $`\frac{1}{x^2}`$ and all the others go to 0 far out, so make them appear:

```math
\begin{aligned}
\lim_{x \to \infty} \frac{3x^2 - 5x}{6x^2 + 7} &= \lim_{x \to \infty} \frac{3 - \frac{5}{x}}{6 + \frac{7}{x^2}} \\
&= \frac{3 - 0}{6 + 0} \\
&= \frac{1}{2}
\end{aligned}
```

So the line $`y = \frac{1}{2}`$ is a horizontal asymptote. Now you can say what that is: a line $`y = L`$ where $`L`$ is the limit as $`x`$ goes to $`\infty`$ or to $`-\infty`$.

> **Divide every term by the highest power below. All fractions with $`x`$ at the bottom go to 0.**

## Watch the sign with roots

*What does $`\frac{\sqrt{4x^2 + 1}}{x}`$ do far out?* Under the root, only $`4x^2`$ counts, and its root is $`2|x|`$, not $`2x`$.

- For $`x \to \infty`$, it's $`\frac{2x}{x}`$, so the limit is 2.
- For $`x \to -\infty`$, it's $`\frac{-2x}{x}`$, so the limit is $`-2`$.

```graph
alt: A curve that comes from the height -2 far on the left, falls close to the middle, comes down from above on the right side and settles at the height 2. Both heights are dashed level lines.
title: Two different ends
x: -6..6
y: -6..6
xstep: 1
ystep: 1
y = sqrt(4x^2 + 1)/x for -6..-0.05
y = sqrt(4x^2 + 1)/x for 0.05..6
dashed line (0, 2) (1, 2)
dashed line (0, -2) (1, -2)
```

A graph can have two horizontal asymptotes, one on each side, but never three.

## Endless minus endless

*What's $`\lim_{x \to \infty} \left(\sqrt{x^2 + 6x} - x\right)`$?* Both parts grow without end, and that decides nothing, just like $`\frac{0}{0}`$. The conjugate helps again:

```math
\begin{aligned}
\sqrt{x^2 + 6x} - x &= \frac{(x^2 + 6x) - x^2}{\sqrt{x^2 + 6x} + x} \\
&= \frac{6x}{\sqrt{x^2 + 6x} + x}
\end{aligned}
```

Divide by $`x`$, and it goes to $`\frac{6}{1 + 1} = 3`$. At $`x = 1000`$ it's 2.9955 already.

## The great race

All of these grow without end, but not equally fast:

| $`x`$ | 10 | 20 | 50 | 100 |
|---|---|---|---|---|
| $`\ln x`$ | 2.3 | 3.0 | 3.9 | 4.6 |
| $`x^3`$ | 1000 | 8000 | 125000 | 1000000 |
| $`2^x`$ | 1024 | 1048576 | about $`10^{15}`$ | about $`10^{30}`$ |

> **Logarithms lose against every power, and powers lose against every exponential.**

```math
\lim_{x \to \infty} \frac{\ln x}{x} = 0 \qquad \lim_{x \to \infty} \frac{x^{100}}{2^x} = 0
```

It may take a while: $`x^{100}`$ is ahead until about $`x = 996`$. But in the end the exponential always wins. That's why a program with $`2^n`$ steps is hopeless for large $`n`$, and one with $`n^3`$ steps is only slow.

> [!PITFALL]
> $`\infty - \infty`$, $`\frac{\infty}{\infty}`$ and $`0 \cdot \infty`$ aren't 0 or 1. They are like $`\frac{0}{0}`$: do some algebra first.

> [!NOTE]
> A wave has no limit far out, because it never settles. $`\frac{\sin x}{x}`$ does have one. Why, you'll see in the next lesson.

## Practice

1. $`\lim_{x \to \infty} \dfrac{8x + 3}{2x - 1}`$
2. $`\lim_{x \to -\infty} \dfrac{x^2 + 1}{4x^2 - x}`$
3. $`\lim_{x \to \infty} \dfrac{7x}{x^2 + 1}`$
4. $`\lim_{x \to \infty} \dfrac{x^3}{x^2 + 9}`$
5. $`\lim_{x \to -\infty} \dfrac{\sqrt{9x^2 + 2}}{x}`$
6. $`\lim_{x \to \infty} \left(\sqrt{x^2 + 10x} - x\right)`$
7. $`\lim_{x \to \infty} \dfrac{x^5}{e^x}`$
8. $`\lim_{x \to \infty} \dfrac{20}{1 + 3e^{-x}}`$
9. $`\lim_{x \to \infty} (x - x^2)`$

:::solution Answers
1. $`4`$
2. $`\dfrac{1}{4}`$
3. $`0`$
4. $`\infty`$
5. $`-3`$
6. $`5`$
7. $`0`$
8. $`20`$
9. $`-\infty`$
:::

## Self-check

> [!CHECK]
> - By what do you divide a fraction far out?
> - Why does a root need care on the left side?
> - Who wins: a power or an exponential?

## Checkpoint

One famous limit is still missing, and no algebra helps with it: [PC48](/tracks/precalculus/pc48-squeezed).
