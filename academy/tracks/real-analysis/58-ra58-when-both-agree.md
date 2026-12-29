---
title: "RA58: When both agree"
group: "Unit 4: Derivatives and integrals"
summary: If you can push the two sums as close together as anyone asks, there's an integral. For continuous functions, you always can.
---
## What you'll learn

- a test that needs only one partition per $`\varepsilon`$
- why rising functions and continuous functions have an integral
- a function that has none

## One partition is enough

The definition speaks about all lower and all upper sums. In practice, you want something handier.

> [!NOTE]
> **Riemann's test.** A bounded function $`f`$ is integrable on $`[a, b]`$ exactly if for every $`\varepsilon > 0`$, there's a partition $`P`$ with $`U(P) - L(P) < \varepsilon`$.

> **Why?** Let $`s`$ be the supremum of all lower sums, and $`S`$ the infimum of all upper sums. Always, $`L(P) \le s \le S \le U(P)`$. If there's such a $`P`$ for every $`\varepsilon`$, then $`0 \le S - s < \varepsilon`$ for every $`\varepsilon`$, so $`s = S`$.
>
> Now the other direction. Let $`s = S`$. There's a $`P`$ with $`L(P) > s - \frac{\varepsilon}{2}`$, and a $`Q`$ with $`U(Q) < s + \frac{\varepsilon}{2}`$. Take all the cuts together. For this partition $`R`$, both hold, because more cuts only help. So $`U(R) - L(R) < \varepsilon`$. ∎

And $`U(P) - L(P)`$ is easy to picture: it's the sum of the widths times the **swing** $`M_k - m_k`$ in each piece.

## Functions that only climb

> [!NOTE]
> Every rising function on $`[a, b]`$ is integrable, even if it has endlessly many jumps.

> **Why?** Cut into $`n`$ equal pieces of the width $`\frac{b - a}{n}`$. In each piece, the lowest value is at the left end, and the highest at the right end. So the swings add up like a telescope:
>
> ```math
> U - L = \frac{b - a}{n} \cdot (f(b) - f(a))
> ```
>
> That's below $`\varepsilon`$ if $`n`$ is large. ∎

So you can say **beforehand** how many pieces you need. For $`x^2`$ on $`[0, 1]`$ and $`\varepsilon = \frac{1}{100}`$: $`\frac{1}{n} < \frac{1}{100}`$, so 101 pieces.

## Continuous functions

> [!NOTE]
> Every continuous function on $`[a, b]`$ is integrable.

> **Why?** Let $`\varepsilon > 0`$. On a closed, bounded interval, $`f`$ is **uniformly** continuous ([RA44](/tracks/real-analysis/ra44-one-delta-for-all)). So there's one $`\delta`$ for all places with $`|f(x) - f(y)| < \frac{\varepsilon}{b - a}`$ whenever $`|x - y| < \delta`$. Cut into pieces narrower than $`\delta`$. In each piece, the lowest and the highest value are reached ([RA43](/tracks/real-analysis/ra43-highest-and-lowest)), at places closer than $`\delta`$. So each swing is below $`\frac{\varepsilon}{b - a}`$. All together:
>
> ```math
> U - L < \frac{\varepsilon}{b - a} \cdot (b - a) = \varepsilon
> ```
>
> ∎

That's the promise from [RA44](/tracks/real-analysis/ra44-one-delta-for-all). Ordinary continuity wouldn't do: a different $`\delta`$ at each place doesn't tell you how to cut.

## A function without an integral

Dirichlet's function from [RA39](/tracks/real-analysis/ra39-strange-functions) is 1 at the fractions, and 0 elsewhere. In each piece of any partition, there are fractions and irrational numbers ([RA4](/tracks/real-analysis/ra04-fractions-everywhere)). So each $`m_k`$ is 0, and each $`M_k`$ is 1. On $`[0, 1]`$, every lower sum is 0, and every upper sum is 1. They never meet. So it isn't integrable.

(Later, Lebesgue found an integral that can handle it. It says 0, because there are only countably many fractions.)

> [!PITFALL]
> If you only add up rectangles with the height at the right end of $`n`$ equal pieces, Dirichlet's function gives 1 for every $`n`$: all the ends are fractions. You'd think that the area is 1. That's why the definition looks at **all** heights.

> [!TIP]
> `enoughpieces(x^2, 0, 1, 1/100)` ([try it](/math#enoughpieces%28x%5E2%2C%200%2C%201%2C%201%2F100%29)) says how many pieces are enough for an $`\varepsilon`$.

## Practice

The function climbs or falls. How many equal pieces do you need at least for $`U - L < \varepsilon`$?

1. $`x`$ on $`[0, 1]`$, $`\varepsilon = \frac{1}{10}`$
2. $`x^2`$ on $`[0, 3]`$, $`\varepsilon = 1`$
3. $`\frac{1}{x}`$ on $`[1, 2]`$, $`\varepsilon = \frac{1}{100}`$
4. $`\sqrt{x}`$ on $`[0, 4]`$, $`\varepsilon = \frac{1}{2}`$

And now:

5. $`f`$ has the swing $`\frac{1}{50}`$ at most in each piece of $`[0, 4]`$. How far are the two sums apart at most?
6. You want $`U - L < \frac{1}{10}`$ on $`[0, 5]`$. Below which number should every swing stay?
7. What's the upper sum of Dirichlet's function on $`[2, 5]`$?
8. And its lower sum?
9. Is $`\sin(x^2)`$ integrable on $`[0, 100]`$?

:::solution Answers
1. $`11`$. $`\frac{1}{n} < \frac{1}{10}`$, and 10 isn't enough.
2. $`28`$. $`\frac{3 \cdot 9}{n} < 1`$
3. $`51`$. $`\frac{1}{2n} < \frac{1}{100}`$
4. $`17`$. $`\frac{4 \cdot 2}{n} < \frac{1}{2}`$
5. $`\frac{2}{25}`$. $`4 \cdot \frac{1}{50}`$
6. $`\frac{1}{50}`$. $`\frac{1}{10} : 5`$
7. $`3`$. Every piece has the height 1.
8. $`0`$. Every piece has irrational numbers in it.
9. Yes. It's continuous.
:::
