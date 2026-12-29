---
title: "RA3: No number is too large"
group: "Unit 1: Numbers and limits"
summary: The whole numbers pass every real number. It sounds obvious, but it needs completeness.
---
## What you'll learn

- the property of Archimedes
- why $`\frac{1}{n}`$ gets below every positive number
- how to use both in a proof

## Is there anything above all whole numbers?

Could there be a real number that's larger than 1, 2, 3 and all other whole numbers? You'd say no. But the rules for plus and times don't forbid it. There are number systems where such giants exist. In $`\mathbb{R}`$, completeness keeps them out.

> [!NOTE]
> **The property of Archimedes.** For each real number $`x`$, there's a whole number $`n > x`$.

> **Why?** Suppose that some $`x`$ is above all whole numbers, or equal to one that's the last. Then the whole numbers are bounded above. By completeness, they have a supremum $`s`$. Now $`s - 1`$ is smaller than $`s`$, so it isn't an upper bound. So some whole number $`n`$ is above $`s - 1`$. But then $`n + 1 > s`$, and $`n + 1`$ is a whole number, too. So $`s`$ wasn't an upper bound. That's a contradiction. ∎

Archimedes said it about lengths: however short your ruler is and however long the way, if you lay it down often enough, you'll pass the end.

## The small version

Turn it upside down. Somebody gives you a tiny $`\varepsilon > 0`$. Take a whole number $`n > \frac{1}{\varepsilon}`$. Then:

> [!NOTE]
> For each $`\varepsilon > 0`$, there's a whole number $`n`$ with $`\frac{1}{n} < \varepsilon`$.

So no positive number is below all of $`1, \frac{1}{2}, \frac{1}{3}, \dots`$ In other words, $`\inf \frac{1}{n} = 0`$. There are no "infinitely small" positive numbers in $`\mathbb{R}`$.

That gives you a tool for many proofs:

> [!NOTE]
> If $`a \ge 0`$ and $`a < \varepsilon`$ for every $`\varepsilon > 0`$, then $`a = 0`$.

> **Why?** If $`a`$ were above 0, you could choose $`\varepsilon = a`$ itself. Then $`a < a`$, and that's wrong. ∎

To show that two numbers are equal, you can show that their distance is below every $`\varepsilon`$. You'll do that all the time.

## Powers get large, too

> [!NOTE]
> **Bernoulli's inequality.** For $`h \ge -1`$ and $`n = 1, 2, 3, \dots`$, we have $`(1 + h)^n \ge 1 + nh`$.

> **Why?** For $`n = 1`$, both sides are the same. If it's true for $`n`$, multiply by $`1 + h \ge 0`$:
>
> ```math
> (1 + h)^{n + 1} \ge (1 + nh)(1 + h) = 1 + (n + 1)h + nh^2
> ```
>
> The last part isn't negative, so the right side is at least $`1 + (n + 1)h`$. ∎

With $`h > 0`$, the right side passes every number, by Archimedes. So $`1.001^n`$ passes every number, too, if you wait long enough. And a power like $`0.999^n`$ gets below every $`\varepsilon`$, because it's 1 divided by such a giant.

> [!PITFALL]
> $`n`$ depends on $`\varepsilon`$. For a smaller $`\varepsilon`$, you need a larger $`n`$. No single $`n`$ works for all of them.

> [!TIP]
> `fromwhere(1/n, 1/1000)` ([try it](/math#fromwhere%281%2Fn%2C%201%2F1000%29)) finds the first whole number that's enough.

## Practice

What's the smallest whole number $`n`$ with

1. $`n > \sqrt{50}`$?
2. $`\frac{1}{n} < 0.01`$?
3. $`\frac{1}{n} < \frac{3}{100}`$?
4. $`\frac{5}{n} < 0.1`$?

And now:

5. What does Bernoulli's inequality give for $`1.01^{200}`$? It's at least...
6. From which $`n`$ on does the inequality promise that $`1.1^n`$ is at least 1000? Give the smallest one.
7. What's the infimum of all numbers $`\frac{1}{n^2}`$?
8. $`0 \le a < \frac{1}{n}`$ for every $`n = 1, 2, 3, \dots`$ What's $`a`$?
9. Is there a real number above 0 that's smaller than $`\frac{1}{n}`$ for every $`n`$?

:::solution Answers
1. $`8`$. $`7^2 = 49`$ isn't enough.
2. $`101`$. $`\frac{1}{100}`$ is equal, not smaller.
3. $`34`$. $`\frac{100}{3}`$ is a bit more than 33.
4. $`51`$. $`\frac{5}{50}`$ is exactly 0.1.
5. $`3`$. $`1 + 200 \cdot 0.01`$. In truth, it's more than 7.
6. $`9990`$. $`1 + 0.1n \ge 1000`$. In truth, 73 is enough, but the proof is short.
7. $`0`$. It's smaller than $`\frac{1}{n}`$, and never below 0.
8. $`0`$. It's below every $`\varepsilon`$.
9. No. That's the small version of Archimedes.
:::

## Self-check

> [!CHECK]
> - Where does the proof of Archimedes use completeness?
> - How do you show that two numbers are equal with $`\varepsilon`$?
> - What does Bernoulli's inequality say?
