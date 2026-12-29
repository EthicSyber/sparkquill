---
title: "RA10: Caught in between"
group: "Unit 1: Numbers and limits"
summary: If two sequences close in on the same number, everything between them has to follow.
---
## What you'll learn

- how to prove the squeeze theorem
- how to catch a limit without calculating it
- why $`\sqrt[n]{n}`$ goes to 1

## Two walls

You know the squeeze from [PC48](/tracks/precalculus/pc48-squeezed). With the exact definition, the proof has two lines.

> [!NOTE]
> **The squeeze theorem.** If $`a_n \le c_n \le b_n`$ for all $`n`$, and $`a_n \to L`$ and $`b_n \to L`$, then $`c_n \to L`$.

> **Why?** Let $`\varepsilon > 0`$. Far enough out, $`L - \varepsilon < a_n`$ and $`b_n < L + \varepsilon`$. So $`L - \varepsilon < a_n \le c_n \le b_n < L + \varepsilon`$, and that means $`|c_n - L| < \varepsilon`$. ∎

You don't even have to know that $`c_n`$ has a limit. That comes for free.

**An example.** $`\frac{\sin(n)}{n}`$ jumps around without any pattern. But $`-1 \le \sin(n) \le 1`$, so it's between $`-\frac{1}{n}`$ and $`\frac{1}{n}`$. Both go to 0, so the limit is 0.

> [!NOTE]
> If $`b_n`$ is bounded and $`a_n \to 0`$, then $`a_nb_n \to 0`$.

$`b_n`$ doesn't need a limit for this. It only has to stay bounded.

## Roots of n

What's the limit of $`\sqrt[n]{n}`$? The number under the root grows, and the root gets stronger. Who wins? Try it: $`\sqrt[10]{10} \approx 1.26`$, and $`\sqrt[1000]{1000} \approx 1.007`$.

> **Why?** Write $`\sqrt[n]{n} = 1 + h_n`$ with $`h_n \ge 0`$. Then $`n = (1 + h_n)^n`$. Multiply it out as in [DM37](/tracks/discrete-math/dm37-the-sum-of-two). All parts are at least 0, so keep only the one with $`h_n^2`$:
>
> ```math
> n \ge \frac{n(n - 1)}{2}h_n^2
> ```
>
> So $`h_n^2 \le \frac{2}{n - 1}`$ for $`n \ge 2`$. That means $`0 \le h_n \le \sqrt{\frac{2}{n - 1}}`$, and the right side goes to 0. So $`h_n \to 0`$, and $`\sqrt[n]{n} \to 1`$. ∎

(The root of something that goes to 0 goes to 0: to get $`\sqrt{x} < \varepsilon`$, get $`x < \varepsilon^2`$.)

## Who grows faster?

The same trick shows that powers $`q^n`$ with $`q > 1`$ beat $`n`$. With $`q = 1 + h`$, you get $`q^n \ge \frac{n(n - 1)}{2}h^2`$, so

```math
0 \le \frac{n}{q^n} \le \frac{2}{(n - 1)h^2} \to 0
```

So $`\frac{n}{1.001^n} \to 0`$, although it first grows for a very long time.

> [!PITFALL]
> Both walls need the **same** limit. $`-1 \le \sin(n) \le 1`$ alone says nothing about a limit.

> [!TIP]
> `fromwhere(n/2^n, 1/1000)` ([try it](/math#fromwhere%28n%2F2%5En%2C%201%2F1000%29)) finds out when the power has won clearly enough.

## Practice

What's the limit?

1. $`\frac{\cos(n)}{n}`$
2. $`3 + \frac{(-1)^n}{n^2}`$
3. $`\sqrt[n]{5n}`$, if you know that $`\sqrt[n]{5} \to 1`$
4. $`\frac{n}{3^n}`$
5. $`\frac{n + \sin(n)}{n}`$

And now:

6. $`2 - \frac{1}{n} \le c_n \le 2 + \frac{5}{n}`$ for all $`n`$. What's the limit of $`c_n`$?
7. $`1 \le c_n \le 2`$ for all $`n`$. Must $`c_n`$ converge?
8. $`0 \le c_n \le \frac{7}{n}`$. What's the smallest $`N`$ that this promises for $`\varepsilon = 0.1`$?
9. Divide the last digit of $`n`$ by $`n`$. What's the limit?

:::solution Answers
1. $`0`$. It's between $`-\frac{1}{n}`$ and $`\frac{1}{n}`$.
2. $`3`$. It's between $`3 - \frac{1}{n^2}`$ and $`3 + \frac{1}{n^2}`$.
3. $`1`$. $`\sqrt[n]{5} \cdot \sqrt[n]{n} \to 1 \cdot 1`$.
4. $`0`$. Powers beat $`n`$.
5. $`1`$. $`1 + \frac{\sin(n)}{n}`$.
6. $`2`$. Both walls go to 2.
7. No. It could jump between 1 and 2.
8. $`71`$. $`\frac{7}{70}`$ is exactly 0.1.
9. $`0`$. The digit is between 0 and 9, so it's bounded.
:::

## Self-check

> [!CHECK]
> - What do you need for a squeeze?
> - Why does bounded times "goes to 0" go to 0?
> - Why does $`\sqrt[n]{n}`$ go to 1?
