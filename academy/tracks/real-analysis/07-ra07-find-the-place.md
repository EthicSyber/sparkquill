---
title: "RA7: Find the place"
group: "Unit 1: Numbers and limits"
summary: How to find an N for every epsilon: work backwards, be generous, and write it forwards.
---
## What you'll learn

- how to find $`N`$ for a given $`\varepsilon`$
- why you may be generous
- how to write the proof

## Work backwards

Show that $`\frac{2n + 1}{n + 3} \to 2`$. Start with a draft. How large is the distance?

```math
\left|\frac{2n + 1}{n + 3} - 2\right| = \left|\frac{2n + 1 - 2n - 6}{n + 3}\right| = \frac{5}{n + 3}
```

You want this below $`\varepsilon`$. Solve for $`n`$: $`n + 3 > \frac{5}{\varepsilon}`$, so $`n > \frac{5}{\varepsilon} - 3`$. For $`\varepsilon = \frac{1}{100}`$, that's $`n > 497`$, so $`N = 498`$ is the first place that works.

## Be generous

Nobody asked for the smallest $`N`$. Any one will do! So make your life easier, and replace the distance by something larger and simpler:

```math
\frac{5}{n + 3} < \frac{5}{n}
```

If $`\frac{5}{n} < \varepsilon`$, then the distance is below $`\varepsilon`$, too. So any $`N > \frac{5}{\varepsilon}`$ works. It's a bit larger than necessary, and that's fine.

Now write the proof forwards. The draft stays on the scratch paper:

> **The proof.** Let $`\varepsilon > 0`$. Choose a whole number $`N > \frac{5}{\varepsilon}`$. Then for all $`n \ge N`$: $`\left|\frac{2n + 1}{n + 3} - 2\right| = \frac{5}{n + 3} < \frac{5}{n} \le \frac{5}{N} < \varepsilon`$. ∎

Being generous becomes important when the formula is ugly:

**An example.** Show that $`\frac{4n + 7}{n^2 + n + 1} \to 0`$. To make a fraction larger, make the top larger or the bottom smaller. On top, $`7 \le 7n`$, so $`4n + 7 \le 11n`$. Below, $`n^2 + n + 1 > n^2`$. So:

```math
\frac{4n + 7}{n^2 + n + 1} < \frac{11n}{n^2} = \frac{11}{n}
```

Take $`N > \frac{11}{\varepsilon}`$. Done, without solving any quadratic inequality.

> [!NOTE]
> To prove $`a_n \to L`$, it's enough to find a number $`C`$ with $`|a_n - L| \le \frac{C}{n}`$. Then $`N > \frac{C}{\varepsilon}`$ works.

## Powers

> [!NOTE]
> If $`|q| < 1`$, then $`q^n \to 0`$.

> **Why?** For $`q = 0`$, it's clear. Otherwise $`\frac{1}{|q|} = 1 + h`$ with $`h > 0`$. By Bernoulli's inequality from [RA3](/tracks/real-analysis/ra03-no-number-is-too-large), $`(1 + h)^n \ge 1 + nh > nh`$. So $`|q^n| < \frac{1}{nh}`$. That's $`\frac{C}{n}`$ with $`C = \frac{1}{h}`$. ∎

> [!PITFALL]
> Generous means larger, never smaller. If you replace $`\frac{5}{n - 3}`$ by $`\frac{5}{n}`$, you've made it smaller, and your proof is broken. For $`n \ge 6`$, $`n - 3 \ge \frac{n}{2}`$, so $`\frac{5}{n - 3} \le \frac{10}{n}`$ is a correct way.

> [!TIP]
> `fromwhere((2n + 1)/(n + 3), 1/100)` ([try it](/math#fromwhere%28%282n%20%2B%201%29%2F%28n%20%2B%203%29%2C%201%2F100%29)) finds the smallest $`N`$, shows the distance, and checks the place before it.

## Practice

What's the distance $`|a_n - L|`$ as one fraction?

1. $`a_n = \frac{3n + 2}{n + 1}`$ and $`L = 3`$
2. $`a_n = \frac{n}{2n + 1}`$ and $`L = \frac{1}{2}`$

What's the smallest $`N`$ that works?

3. $`a_n = \frac{3n + 2}{n + 1}`$, $`L = 3`$, $`\varepsilon = \frac{1}{10}`$
4. $`a_n = \frac{n}{2n + 1}`$, $`L = \frac{1}{2}`$, $`\varepsilon = \frac{1}{100}`$
5. $`a_n = \frac{1}{2^n}`$, $`L = 0`$, $`\varepsilon = \frac{1}{1000}`$
6. $`a_n = \frac{1}{n^2}`$, $`L = 0`$, $`\varepsilon = \frac{1}{10000}`$

What's the smallest whole number $`C`$ with $`a_n \le \frac{C}{n}`$ for all $`n = 1, 2, 3, \dots`$?

7. $`a_n = \frac{2n + 3}{n^2}`$
8. $`a_n = \frac{6}{n + 5}`$

And now:

9. A proof uses $`N = 5000`$. Your friend finds that $`N = 73`$ is enough. Is the proof wrong?

:::solution Answers
1. $`\frac{1}{n + 1}`$. $`3n + 2 - 3n - 3 = -1`$.
2. $`\frac{1}{4n + 2}`$. $`\frac{2n - 2n - 1}{2(2n + 1)}`$, without the sign.
3. $`10`$. $`\frac{1}{11} < \frac{1}{10}`$, and $`\frac{1}{10}`$ isn't enough.
4. $`25`$. $`4n + 2 > 100`$.
5. $`10`$. $`2^{10} = 1024`$.
6. $`101`$. $`\frac{1}{100^2}`$ is equal, not smaller.
7. $`5`$. $`2n + 3 \le 5n`$, and $`n = 1`$ needs it.
8. $`6`$. $`\frac{6n}{n + 5}`$ gets as close to 6 as you like.
9. No. Any place that works is fine.
:::

## Self-check

> [!CHECK]
> - Why do you work backwards first?
> - What may you replace the distance by?
> - Why does $`q^n`$ go to 0 for $`|q| < 1`$?
