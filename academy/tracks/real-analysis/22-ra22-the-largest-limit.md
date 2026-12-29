---
title: "RA22: The largest limit"
group: "Unit 2: Infinite sums"
summary: The root test looks at the size of the n-th root, and it even works when the terms jump.
---
## What you'll learn

- the root test, in its strongest form
- why the largest limit is the one that counts
- why the root test sees more than the ratio test

## A series that limps

Look at these terms: $`\frac{1}{2}, \frac{1}{4}, \frac{1}{32}, \frac{1}{64}, \frac{1}{512}, \frac{1}{1024}`$ and so on. The rule is

```math
a_n = \frac{3 + (-1)^n}{4^n}
```

The quotients are $`\frac{1}{2}, \frac{1}{8}, \frac{1}{2}, \frac{1}{8}`$, and so on. They have no limit. Here, both of them are below 1, so the proof from [RA21](/tracks/real-analysis/ra21-each-one-a-share) still works with $`q = \frac{1}{2}`$. But change the numbers a bit: for $`a_n = \frac{2 + (-1)^n}{2^n}`$, the quotients jump between $`\frac{3}{2}`$ and $`\frac{1}{6}`$. Now some terms are larger than the one before, again and again. Does it converge?

Of course: the terms are at most $`\frac{3}{2^n}`$. The ratio test is blind here, because it only looks at neighbors.

## Roots look at the whole way

If a term is like $`q^n`$, then $`\sqrt[n]{|a_n|}`$ is like $`q`$. So take the $`n`$-th root. It needn't have a limit either, but it has a **largest limit point**, the limit superior from [RA14](/tracks/real-analysis/ra14-pick-and-choose).

> [!NOTE]
> **Root test.** Let $`L`$ be the largest limit point of $`\sqrt[n]{|a_n|}`$.
>
> - If $`L < 1`$, the series converges, even without its signs.
> - If $`L > 1`$, or if the roots aren't bounded, it diverges.
> - If $`L = 1`$, the test doesn't know.

> **Why?** Let $`L < 1`$, and choose $`q`$ between $`L`$ and 1. Only finitely many roots are above $`q`$. Otherwise, those would have a limit point of their own (Bolzano and Weierstrass, [RA14](/tracks/real-analysis/ra14-pick-and-choose)), and it would be larger than $`L`$. So from some place on, $`\sqrt[n]{|a_n|} \le q`$, which means $`|a_n| \le q^n`$. Compare.
>
> If $`L > 1`$, then $`|a_n| > 1`$ again and again. So the terms don't go to 0. ∎

Every sequence of roots has such an $`L`$, or passes every number. So this test never fails for lack of a limit. It's only silent at exactly 1.

## A root that you need all the time

Powers of $`n`$ disappear under the root: $`\sqrt[n]{n} \to 1`$.

> **Why?** Write $`\sqrt[n]{n} = 1 + d_n`$ with $`d_n \ge 0`$. Then $`n = (1 + d_n)^n \ge \frac{n(n - 1)}{2} d_n^2`$, because that's one of the terms when you multiply it out. So $`d_n^2 \le \frac{2}{n - 1}`$, and $`d_n \to 0`$. ∎

And $`\sqrt[n]{c} \to 1`$ for each number $`c > 0`$. So for $`\frac{2 + (-1)^n}{2^n}`$, the root goes to $`\frac{1}{2}`$, and it's $`L = \frac{1}{2}`$. Converges.

## Who sees more?

If the quotients $`\left|\frac{a_{n + 1}}{a_n}\right|`$ go to $`L`$, the roots do so, too. So whenever the ratio test knows something, the root test knows it as well, and sometimes it knows more. But quotients are often much easier to work out, above all with factorials. Try the ratio first.

> [!PITFALL]
> It's the **largest** limit point that counts. If the terms are $`\frac{1}{3^n}`$ at the odd places and $`2^n`$ at the even ones, one half of the series is harmless. The other half ruins everything.

> [!TIP]
> `rootratio((2 + (-1)^n)/2^n)` ([try it](/math#rootratio%28%282%20%2B%20%28-1%29%5En%29%2F2%5En%29)) finds all limit points of the quotients, and the largest one of the roots.

## Practice

What's $`L`$ for the roots? What follows?

1. $`\sum \left(\frac{n}{3n + 1}\right)^n`$
2. $`\sum \frac{n^7}{5^n}`$
3. $`\sum \left(1 + \frac{1}{n}\right)^{n^2}`$
4. $`\sum \frac{1}{n^4}`$
5. $`a_n = \frac{1}{2^n}`$ at the odd places, and $`\frac{1}{3^n}`$ at the even ones
6. $`a_n = 0`$ at the odd places, and $`1.1^n`$ at the even ones

And now:

7. The roots jump between numbers close to 0.4 and numbers close to 0.9. Does the series converge?
8. The quotients jump between 3 and $`\frac{1}{12}`$. What's the limit of the roots?
9. What's the limit of $`\sqrt[n]{n^3}`$?

:::solution Answers
1. $`\frac{1}{3}`$. It converges.
2. $`\frac{1}{5}`$. It converges.
3. $`e`$, because the root is $`\left(1 + \frac{1}{n}\right)^n`$. It diverges.
4. $`1`$. The test doesn't know. (It converges.)
5. $`\frac{1}{2}`$, the larger one. It converges.
6. $`1.1`$. It diverges.
7. Yes. The largest limit point is $`0.9`$.
8. $`\frac{1}{2}`$. Two steps together multiply by $`3 \cdot \frac{1}{12} = \frac{1}{4}`$, so one step is like $`\sqrt{\frac{1}{4}}`$.
9. $`1`$. It's $`\left(\sqrt[n]{n}\right)^3`$.
:::
