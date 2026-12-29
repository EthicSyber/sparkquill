---
title: "RA57: From above and from below"
group: "Unit 4: Derivatives and integrals"
summary: Lock the area between two sums that you can work out, one too small and one too large.
---
## What you'll learn

- lower and upper sums
- why any lower sum is at most any upper sum
- how to work out an integral with nothing but two sums

## Two honest sums

In [CA33](/tracks/calculus/ca33-thin-rectangles), you added up thin rectangles and let their number grow. It worked well for nice functions. But what **is** the area, if you don't know a formula yet? Here's an idea with the spirit of analysis: don't guess it, trap it.

Let $`f`$ be bounded on $`[a, b]`$. Cut the interval at $`a = x_0 < x_1 < \dots < x_n = b`$. This is a **partition** $`P`$. In each piece, take

- $`m_k`$, the infimum of the values: no value is below it, and
- $`M_k`$, the supremum of the values: no value is above it.

The **lower sum** $`L(P)`$ adds up the widths times $`m_k`$, and the **upper sum** $`U(P)`$ adds up the widths times $`M_k`$:

```math
L(P) = m_1(x_1 - x_0) + \dots + m_n(x_n - x_{n - 1})
```

Why infimum and supremum, and not the lowest and the highest value? Because $`f`$ may have gaps, and then those may not exist ([RA43](/tracks/real-analysis/ra43-highest-and-lowest)). A bounded function always has an infimum and a supremum.

```graph
alt: The curve y = x^2 from 0 to 2 with four pieces of the width 1/2. In each piece, one rectangle stays below the curve, and a taller dashed one goes above it.
title: Lower sum and upper sum
x: 0..2.2
y: 0..4.4
xstep: 0.5
ystep: 1
y = x^2 for 0..2
polygon (0.5, 0) (1, 0) (1, 0.25) (0.5, 0.25)
polygon (1, 0) (1.5, 0) (1.5, 1) (1, 1)
polygon (1.5, 0) (2, 0) (2, 2.25) (1.5, 2.25)
dashed segment (0, 0.25) (0.5, 0.25)
dashed segment (0, 0) (0, 0.25)
dashed segment (0.5, 1) (1, 1)
dashed segment (0.5, 0.25) (0.5, 1)
dashed segment (1, 2.25) (1.5, 2.25)
dashed segment (1, 1) (1, 2.25)
dashed segment (1.5, 4) (2, 4)
dashed segment (1.5, 2.25) (1.5, 4)
dashed segment (2, 0) (2, 4)
```

## More cuts, less doubt

> [!NOTE]
> If you add more cuts, the lower sum can't fall, and the upper sum can't rise.

> **Why?** Add one cut in a piece of the width $`w`$. The piece becomes two pieces with the widths $`u + v = w`$. In each of them, there are fewer values than before, so the infimum is at least $`m_k`$. Then the two new terms are at least $`u \cdot m_k + v \cdot m_k = w \cdot m_k`$, the old one. For the supremum, everything is reversed. For more cuts, add them one after the other. ∎

> [!NOTE]
> **Each** lower sum is at most **each** upper sum, also with different cuts: $`L(P) \le U(Q)`$.

> **Why?** Use the cuts of $`P`$ and of $`Q`$ together, and call this $`R`$. Then $`L(P) \le L(R) \le U(R) \le U(Q)`$. ∎

So all lower sums are on the left, and all upper sums on the right. By completeness ([RA2](/tracks/real-analysis/ra02-no-holes-left)), the lower sums have a supremum, and the upper sums have an infimum, and the first one is at most the second one.

> [!NOTE]
> If the two are the same number, then $`f`$ is **integrable** on $`[a, b]`$, and this number is the integral of $`f`$ from $`a`$ to $`b`$.

This is Darboux's way to define Riemann's integral. There's no limit in it, just suprema.

## Work one out

$`f(x) = x^2`$ on $`[0, 1]`$ with $`n`$ equal pieces. The function climbs, so the lowest value is at the left end of each piece, and the highest one at the right end. With the sum of squares from [PC52](/tracks/precalculus/pc52-area-under-a-curve):

```math
U = \frac{1^2 + 2^2 + \dots + n^2}{n^3} = \frac{(n + 1)(2n + 1)}{6n^2}, \qquad L = \frac{(n - 1)(2n - 1)}{6n^2}
```

Both go to $`\frac{1}{3}`$, one from above, one from below. The integral is trapped between them for each $`n`$, so it's $`\frac{1}{3}`$. ∎

> [!PITFALL]
> The function has to be bounded. For $`\frac{1}{\sqrt{x}}`$ on $`(0, 1]`$, the first piece has no supremum, so there's no upper sum at all. In [CA52](/tracks/calculus/ca52-walls-and-gaps), such areas got a limit of their own.

> [!TIP]
> `darboux(x^2, 0, 1, 4)` ([try it](/math#darboux%28x%5E2%2C%200%2C%201%2C%204%29)) works out both sums. `darboux(x^2, [0, 1/2, 1])` ([try it](/math#darboux%28x%5E2%2C%20%5B0%2C%201%2F2%2C%201%5D%29)) takes your own cuts.

## Practice

What are the two sums? Give the lower one, then the upper one.

1. $`x`$ on $`[0, 1]`$ with the cuts $`0, \frac{1}{2}, 1`$
2. $`x^2`$ on $`[0, 3]`$ with the cuts $`0, 1, 3`$
3. $`\frac{1}{x}`$ on $`[1, 4]`$ with the cuts $`1, 2, 4`$
4. $`x^2`$ on $`[-1, 1]`$ with just the cuts $`-1`$ and 1
5. The constant 7 on $`[0, 5]`$ with any cuts

And now:

6. $`x`$ on $`[0, 1]`$ with $`n`$ equal pieces. How far are the two sums apart?
7. One lower sum of $`f`$ is 4, and one upper sum is 4.1. At most how far is 4.05 from the integral?
8. A lower sum is 3. You add a cut. Can the new lower sum be 2.9?
9. For $`x^2`$ on $`[0, 1]`$ and $`n = 10`$, what's the upper sum?

:::solution Answers
1. $`\frac{1}{4}`$ and $`\frac{3}{4}`$. The second one is $`\frac{1}{4} + \frac{1}{2}`$.
2. $`2`$ and $`19`$. $`0 + 2 \cdot 1`$, and $`1 + 2 \cdot 9`$
3. $`1`$ and $`2`$. $`\frac{1}{2} + \frac{2}{4}`$, and $`1 + \frac{2}{2}`$
4. $`0`$ and $`2`$. The infimum is in the middle.
5. $`35`$ and $`35`$. There's nothing to choose.
6. $`\frac{1}{n}`$. The differences pile up to one column.
7. $`\frac{1}{20}`$. The integral is between the two sums.
8. No. More cuts never make a lower sum smaller.
9. $`\frac{77}{200}`$. $`\frac{11 \cdot 21}{600}`$
:::
