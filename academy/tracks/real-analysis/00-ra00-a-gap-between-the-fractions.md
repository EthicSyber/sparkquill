---
title: "RA0: A gap between the fractions"
group: "Unit 1: Numbers and limits"
summary: Fractions are everywhere on the number line, and still they leave holes. This track starts with one of them.
---
## What you'll learn

- why calculus needs more than fractions
- why no fraction is closest to $`\sqrt{2}`$
- what this track is about

## Calculus on thin ice

In calculus, you say things like "the graph goes from below 0 to above 0, so it's 0 somewhere in between". That sounds obvious. Is it true?

Take $`f(x) = x^2 - 2`$. It's $`-1`$ at $`x = 1`$, and it's 2 at $`x = 2`$. Now suppose that you only know fractions. Then $`f`$ is never 0, because no fraction squares to 2. You proved that in [DM11](/tracks/discrete-math/dm11-suppose-its-false). The graph jumps from below to above, and slips through a hole.

> [!NOTE]
> With fractions alone, calculus breaks. It needs a number line without holes.

**Real analysis** builds this number line, and then proves everything that calculus told you, from the ground up.

## How the hole looks from below

Collect all positive fractions with $`x^2 < 2`$: 1, 1.4, 1.41, 1.414 and so on. Is there a largest one? Take any of them, and try this new number:

```math
y = \frac{2x + 2}{x + 2}
```

Start with $`x = 1`$. You get $`\frac{4}{3}`$, then $`\frac{7}{5}`$, then $`\frac{24}{17}`$. All of them stay below $`\sqrt{2}`$, and each one is larger than the one before.

> **Why?** Subtract: $`y - x = \frac{2x + 2 - x^2 - 2x}{x + 2} = \frac{2 - x^2}{x + 2}`$. That's above 0, because $`x^2 < 2`$. And
>
> ```math
> 2 - y^2 = \frac{2(x + 2)^2 - (2x + 2)^2}{(x + 2)^2} = \frac{2(2 - x^2)}{(x + 2)^2}
> ```
>
> is above 0, too. So $`y`$ is larger than $`x`$, and its square is still below 2. ∎

So no fraction is the largest one with $`x^2 < 2`$. The same formula works from above: if $`x^2 > 2`$, then $`y`$ is smaller than $`x`$, and $`y^2`$ is still above 2. So there's no smallest one on the other side, either. Between the two sides is a hole, and it has no edge.

```graph
alt: A number line from 1.3 to 1.55. Points at 4/3 and 7/5 come closer from the left, and points at 3/2 and 10/7 come closer from the right. An empty circle at the square root of 2 is between them.
title: A hole between two sides
grid: none
x: 0..10
y: -1..1
segment (0.4, 0) (9.6, 0)
point (1.333, 0) "4/3"
point (4.000, 0) "7/5"
point (8.000, 0) "3/2"
point (5.143, 0) "10/7"
hollow point (4.568, 0) "?"
```

## What comes in this track

- **Unit 1** fills the holes, and says exactly what a limit is.
- **Unit 2** adds infinitely many numbers.
- **Unit 3** says what "without a gap" means for a graph.
- **Unit 4** proves the rules for derivatives and integrals.
- **Unit 5** makes new functions as limits of others.

There are proofs in every lesson. Read them slowly, with a pencil. A proof isn't there to test you. It shows why something can't be otherwise.

> [!PITFALL]
> "I can't imagine how it could be wrong" is no proof. In this track, you'll meet sums that change when you change the order, and a graph without gaps that has no slope anywhere.

> [!TIP]
> `fractionin(1.4142, sqrt(2))` ([try it](/math#fractionin%281.4142%2C%20sqrt%282%29%29)) finds a fraction that's even closer to $`\sqrt{2}`$.

## Practice

Use $`y = \frac{2x + 2}{x + 2}`$.

1. What's $`y`$ for $`x = \frac{7}{5}`$?
2. What's $`y`$ for $`x = 2`$?
3. Which positive number stays as it is, so that $`y = x`$?

Is it a fraction?

4. $`\sqrt{49}`$
5. $`\sqrt{5}`$
6. $`\sqrt{2} \cdot \sqrt{8}`$
7. $`0.125`$

And now:

8. $`f(x) = x^2 - 3`$ is below 0 at $`x = 1`$ and above 0 at $`x = 2`$. Is there a fraction in between with $`f(x) = 0`$?
9. $`x = \frac{17}{12}`$. Is $`x^2`$ below 2?

:::solution Answers
1. $`\frac{24}{17}`$. $`\frac{2.8 + 2}{1.4 + 2} = \frac{4.8}{3.4}`$.
2. $`\frac{3}{2}`$. $`\frac{6}{4}`$, and that's still above $`\sqrt{2}`$.
3. $`\sqrt{2}`$. $`x(x + 2) = 2x + 2`$ leaves $`x^2 = 2`$.
4. Yes. It's 7.
5. No. The proof for 2 works for 5, too.
6. Yes. $`\sqrt{16} = 4`$.
7. Yes. $`\frac{1}{8}`$.
8. No. $`x^2 = 3`$ has no solution among the fractions.
9. No. $`\frac{289}{144}`$, and $`2 = \frac{288}{144}`$.
:::

## Self-check

> [!CHECK]
> - Why can a graph slip past 0 if there are only fractions?
> - Why is there no largest fraction with $`x^2 < 2`$?
> - What's real analysis about?
