---
title: "RA40: Open and closed"
group: "Unit 3: Continuity"
summary: Sets in which every point has room, and sets that no sequence can leave.
---
## What you'll learn

- what open and closed mean, and why most sets are neither
- why closed sets are the ones that limits can't leave
- how continuity looks with open sets

## Room around every point

The end points of an interval seem like a small detail. In analysis, they decide everything. So give the difference a name.

> [!NOTE]
> A set $`U`$ is **open** if around each of its points, there's an interval $`(x - r, x + r)`$ that's completely in $`U`$.
>
> A set is **closed** if everything outside of it is open.

$`(0, 1)`$ is open: for each $`x`$ in it, take the distance to the closer end as $`r`$. $`[0, 1]`$ isn't open, because every interval around 1 sticks out. But it's closed: around each point outside, there's room.

What about $`[0, 1)`$? At 0, there's no room, so it isn't open. The point 1 is outside, but every interval around it reaches into the set. So it isn't closed either. Sets aren't doors: most of them are neither open nor closed. And two of them are both: the empty set and all real numbers.

## No way out

> [!NOTE]
> A set $`A`$ is closed exactly if the limit of each convergent sequence in $`A`$ is in $`A`$, too.

> **Why?** Let $`A`$ be closed, and $`x_n \to x`$ with all $`x_n`$ in $`A`$. If $`x`$ were outside, there'd be an interval around $`x`$ without points of $`A`$. But from some place on, all $`x_n`$ are in this interval. Contradiction.
>
> Now let $`A`$ not be closed. Then there's a point $`x`$ outside for which every interval reaches into $`A`$. For each $`n`$, take a point $`x_n`$ of $`A`$ with $`|x_n - x| < \frac{1}{n}`$. So $`x_n \to x`$, and the limit isn't in $`A`$. ∎

That's why closed sets are good for proofs: if you build a sequence in one, its limit can't escape. In $`(0, 1)`$, the sequence $`\frac{1}{n}`$ does escape.

## Put sets together

Any number of open sets, even endlessly many, make an open set together: a point has the room that it had in its own set. For what they have in common, take only **finitely** many: then the smallest $`r`$ works. With endlessly many, it can go wrong. The intervals $`(-\frac{1}{n}, \frac{1}{n})`$ only have 0 in common, and $`\{0\}`$ isn't open.

For closed sets, it's the other way round, because you look at what's outside: what they have in common is always closed.

*An example:* the Cantor set ([RA31](/tracks/real-analysis/ra31-dust)) is what all the steps have in common, and each step is made of finitely many closed intervals. So **the Cantor set is closed**.

## Continuity without epsilon

> [!NOTE]
> $`f`$ is continuous on all real numbers exactly if for each open set $`U`$, the set of all $`x`$ with $`f(x)`$ in $`U`$ is open.

> **Why?** Let $`f`$ be continuous, $`U`$ open and $`f(a)`$ in $`U`$. There's room $`\varepsilon`$ around $`f(a)`$ in $`U`$. The $`\delta`$ for it gives room around $`a`$. The other way round, take $`U = (f(a) - \varepsilon, f(a) + \varepsilon)`$. The set of all $`x`$ with $`f(x)`$ in $`U`$ is open and has $`a`$ in it, so there's room around $`a`$. This room is your $`\delta`$. ∎

So $`\{x : f(x) > 0\}`$ is open, and $`\{x : f(x) = 0\}`$ is closed, for each continuous $`f`$. No calculation needed.

> [!PITFALL]
> "Not open" doesn't mean "closed". Check both on their own.

> [!TIP]
> `openclosed(0 < x and x <= 1)` ([try it](/math#openclosed%280%20%3C%20x%20and%20x%20%3C%3D%201%29)) looks at each end. Try $`x^2 \ge 4`$ and $`x \ne 2`$, too.

## Practice

Open, closed, both or neither?

1. $`(2, 5)`$
2. $`(2, 5]`$
3. $`\{1, 2, 3\}`$
4. all $`x`$ with $`x^2 \ge 4`$
5. all $`x`$ with $`x \ne 0`$
6. the fractions

And now:

7. What's the largest $`r`$ so that $`(x - r, x + r)`$ stays in $`(0, 1)`$, for $`x = 0.8`$?
8. Which single number do all the intervals $`[0, \frac{1}{n}]`$ have in common?
9. $`f`$ is continuous everywhere. Is the set of all $`x`$ with $`f(x) \le 3`$ closed?

:::solution Answers
1. Open.
2. Neither. At 5 there's no room, and 2 is missing.
3. Closed. Around each number outside, there's room.
4. Closed. It's $`x \le -2`$ or $`x \ge 2`$.
5. Open. What's outside is the single point 0.
6. Neither. Every interval has fractions and irrational numbers in it.
7. $`0.2`$. That's the distance to the closer end.
8. $`0`$.
9. Yes. What's outside is $`f(x) > 3`$, and that's open.
:::
