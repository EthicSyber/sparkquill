---
title: "RA59: What has an area"
group: "Unit 4: Derivatives and integrals"
summary: A function is integrable exactly if its gaps fit under a blanket as thin as you like.
---
## What you'll learn

- why single points don't matter for an integral
- the exact answer to the question which functions are integrable
- the integral of Thomae's function

## One bad point

Take $`f(x) = 0`$ on $`[0, 2]`$, but $`f(1) = 1000`$. Is there an integral? Put the bad point into a very narrow piece, of the width $`w`$. Every lower sum is 0. The upper sum is $`1000w`$, and you can choose $`w`$ as small as you like. So the integral is 0.

> [!NOTE]
> If you change an integrable function at finitely many points, it stays integrable, and the integral stays the same.

The same trick works for a function with finitely many **jumps**: put each one into a narrow piece, and use continuity for the rest.

## How many gaps are allowed?

In [RA29](/tracks/real-analysis/ra29-a-blanket-for-all-fractions), you laid blankets over sets. A set has the **length zero** if for each $`\varepsilon > 0`$, you can cover it with a list of open intervals whose lengths add up to less than $`\varepsilon`$. Finite sets have it, and all countable sets, and even the Cantor set ([RA31](/tracks/real-analysis/ra31-dust)). There, it was a curious game. Here's what it's good for.

> [!NOTE]
> **Lebesgue's test.** A bounded function on $`[a, b]`$ is integrable exactly if the set of its gaps has the length zero.

> **Why?** Here's the idea for one direction. Let the size of $`f`$ be at most $`M`$, and let its gaps have the length zero. Cover them with open intervals of a total length below $`\varepsilon`$. At every other place, $`f`$ is continuous, so there's an open interval around it in which the swing is below $`\varepsilon`$. Now all these intervals together cover $`[a, b]`$. By Heine and Borel ([RA41](/tracks/real-analysis/ra41-finitely-many-are-enough)), **finitely many** are enough! Use their ends as cuts. Each piece is of one of two kinds:
>
> - It's in the blanket. The swing is at most $`2M`$, but the widths add up to less than $`\varepsilon`$.
> - It isn't. The swing is below $`\varepsilon`$, and the widths add up to at most $`b - a`$.
>
> So $`U - L < 2M\varepsilon + \varepsilon(b - a)`$, and that's as small as you like. ∎

(One detail is missing: close to the ends of a piece, the swing needs a slightly larger interval. And the other direction takes a page more.)

## Now look at the strange ones

| Function on $`[0, 1]`$ | Its gaps | Length zero? | Integrable? |
|---|---|---|---|
| a polynomial | none | yes | yes |
| a rising function | countably many jumps ([RA38](/tracks/real-analysis/ra38-kinds-of-gaps)) | yes | yes |
| Thomae's | the fractions | yes | yes |
| Dirichlet's | every place | no | no |

**Thomae's function** has a gap at each fraction. That's a dense set. And still it's integrable! Every lower sum is 0, so the integral is 0. You can see it without Lebesgue, too: above the height $`\frac{\varepsilon}{2}`$, there are only finitely many points. Put them into narrow pieces. The others stay below $`\frac{\varepsilon}{2}`$.

**A chain can fail.** Let $`g(0) = 0`$ and $`g(y) = 1`$ for all other $`y`$. It has a single gap, so it's integrable. Thomae's function $`t(x)`$ is integrable, too. But $`g(t(x))`$ is 1 at the fractions and 0 elsewhere. That's Dirichlet's function. So a chain of two integrable functions doesn't have to be integrable. (If the outer one is continuous, all is well.)

> [!PITFALL]
> Changing countably many points isn't harmless. Take the constant 0 and make it 1 at each fraction: that's Dirichlet's function again. Finitely many points are fine, but endlessly many can ruin the integral.

> [!TIP]
> `popcornsum(100)` ([try it](/math#popcornsum%28100%29)) works out the upper sum of Thomae's function with 100 pieces. Try 1000, too.

## Practice

What's the integral?

1. 0 on $`[0, 5]`$, but 10 at the place 3
2. 2 on $`[0, 5]`$, but 100 at 1, 2 and 3
3. Thomae's function on $`[0, 7]`$
4. The function that's 1 on the Cantor set, and 0 elsewhere on $`[0, 1]`$
5. $`x`$ rounded down, on $`[0, 4]`$

And now:

6. $`f`$ is 0 on $`[0, 1]`$, with one point at the height 50. How wide may its piece be at most for an upper sum of $`\frac{1}{10}`$?
7. How many points of Thomae's function on $`[0, 1]`$, with both ends, are at the height $`\frac{1}{3}`$ or above?
8. Is a bounded function with gaps exactly at $`1, \frac{1}{2}, \frac{1}{3}, \dots`$ and 0 integrable on $`[0, 1]`$?
9. Is there an integrable function on $`[0, 1]`$ with a gap at every place?

:::solution Answers
1. $`0`$. One point doesn't count.
2. $`10`$. $`2 \cdot 5`$
3. $`0`$. On each unit, it's the same.
4. $`0`$. In step $`n`$, the pieces that are left have the length $`(\frac{2}{3})^n`$.
5. $`6`$. $`0 + 1 + 2 + 3`$
6. $`\frac{1}{500}`$. $`\frac{1}{10} : 50`$
7. $`5`$. $`0, 1, \frac{1}{2}, \frac{1}{3}, \frac{2}{3}`$
8. Yes. The set is countable.
9. No. $`[0, 1]`$ doesn't have the length zero.
:::
