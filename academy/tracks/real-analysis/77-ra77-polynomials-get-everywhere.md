---
title: "RA77: Polynomials get everywhere"
group: "Unit 5: Sequences of functions"
summary: Every continuous curve can be copied by a polynomial, as closely as you like. The proof tosses coins.
---
## What you'll learn

- the approximation theorem of Weierstrass
- Bernstein's polynomials, which you can write down at once
- how chance proves a theorem about curves

## A bold claim

> [!NOTE]
> **Weierstrass's theorem.** Let $`f`$ be continuous on $`[a, b]`$. For every $`\varepsilon > 0`$, there's a polynomial $`p`$ with $`|f(x) - p(x)| < \varepsilon`$ for all $`x`$ in $`[a, b]`$.

So polynomials come close to **every** continuous function. Even $`|x|`$ with its corner. Even the pudding from [RA76](/tracks/real-analysis/ra76-no-slope-anywhere), that has no slope anywhere.

Taylor polynomials can't do it: they need derivatives. And a polynomial through many points of the curve can swing wildly between them, as you may have seen in [NM37](/tracks/numerical-methods/nm37-more-points-more-trouble). So where does $`p`$ come from?

## Toss a coin

Let $`f`$ be continuous on $`[0, 1]`$, and let $`x`$ be a place there. Take a coin that shows heads with the chance $`x`$. Toss it $`n`$ times. The share of heads, $`\frac{k}{n}`$, will be close to $`x`$. So $`f(\frac{k}{n})`$ will be close to $`f(x)`$. Take the average over everything that can happen:

```math
B_n(x) = \sum_{k = 0}^{n} f\left(\frac{k}{n}\right) \binom{n}{k} x^k (1 - x)^{n - k}
```

For a fixed $`n`$, that's a **polynomial** in $`x`$. It only uses $`n + 1`$ values of $`f`$. It's called Bernstein's polynomial.

*For $`f(x) = x^2`$ and $`n = 2`$*, the heights at $`0, \frac{1}{2}, 1`$ are $`0, \frac{1}{4}, 1`$. So $`B_2(x) = \frac{1}{4} \cdot 2x(1 - x) + x^2 = \frac{x}{2} + \frac{x^2}{2}`$. In general, $`B_n(x) = x^2 + \frac{x(1 - x)}{n}`$.

```graph
alt: The corner of |x - 1/2| from 0 to 1, and Bernstein's polynomials of degree 2, 6 and 20. They're rounder than the corner, and come closer to it.
title: A corner, copied with coins of n = 2, 6 and 20 tosses
x: 0..1
y: 0..0.6
xstep: 0.5
ystep: 0.5
y = abs(x - 1/2)
y = 1/2*1*x^0*(1 - x)^2 + 1/2*1*x^2*(1 - x)^0
y = 1/2*1*x^0*(1 - x)^6 + 1/3*6*x^1*(1 - x)^5 + 1/6*15*x^2*(1 - x)^4 + 1/6*15*x^4*(1 - x)^2 + 1/3*6*x^5*(1 - x)^1 + 1/2*1*x^6*(1 - x)^0
y = 1/2*1*x^0*(1 - x)^20 + 9/20*20*x^1*(1 - x)^19 + 2/5*190*x^2*(1 - x)^18 + 7/20*1140*x^3*(1 - x)^17 + 3/10*4845*x^4*(1 - x)^16 + 1/4*15504*x^5*(1 - x)^15 + 1/5*38760*x^6*(1 - x)^14 + 3/20*77520*x^7*(1 - x)^13 + 1/10*125970*x^8*(1 - x)^12 + 1/20*167960*x^9*(1 - x)^11 + 1/20*167960*x^11*(1 - x)^9 + 1/10*125970*x^12*(1 - x)^8 + 3/20*77520*x^13*(1 - x)^7 + 1/5*38760*x^14*(1 - x)^6 + 1/4*15504*x^15*(1 - x)^5 + 3/10*4845*x^16*(1 - x)^4 + 7/20*1140*x^17*(1 - x)^3 + 2/5*190*x^18*(1 - x)^2 + 9/20*20*x^19*(1 - x)^1 + 1/2*1*x^20*(1 - x)^0
```

## Why it works

> [!NOTE]
> If $`f`$ is continuous on $`[0, 1]`$, then $`B_n \to f`$ uniformly.

> **Why?** Write $`p_k`$ for the chance $`\binom{n}{k}x^k(1 - x)^{n - k}`$ of exactly $`k`$ heads. You need two facts from [ST35](/tracks/statistics/st35-the-usual-number-of-hits). The chances add up to 1. And the average of $`(\frac{k}{n} - x)^2`$ is $`\frac{x(1 - x)}{n}`$, which is at most $`\frac{1}{4n}`$.
>
> Because the $`p_k`$ add up to 1, $`f(x) = \sum f(x) p_k`$. So
>
> ```math
> |B_n(x) - f(x)| \le \sum_{k = 0}^{n} \left|f\left(\frac{k}{n}\right) - f(x)\right| p_k
> ```
>
> Let $`\varepsilon > 0`$. $`f`$ is **uniformly** continuous ([RA44](/tracks/real-analysis/ra44-one-delta-for-all)), so there's one $`\delta`$ for all places: if $`|\frac{k}{n} - x| < \delta`$, the difference is below $`\frac{\varepsilon}{2}`$. Split the sum.
>
> **The close ones.** Each difference is below $`\frac{\varepsilon}{2}`$, and the chances add up to at most 1. Together: below $`\frac{\varepsilon}{2}`$.
>
> **The far ones.** Let $`M`$ be the largest size of $`f`$. Each difference is at most $`2M`$. But the far ones are rare: for them, $`1 \le \frac{(k/n - x)^2}{\delta^2}`$, so their chances add up to at most $`\frac{1}{4n\delta^2}`$. Together: at most $`\frac{M}{2n\delta^2}`$. For a large $`n`$, that's below $`\frac{\varepsilon}{2}`$.
>
> The number $`n`$ depends on $`M`$, $`\delta`$ and $`\varepsilon`$, but not on $`x`$. So it's uniform. ∎

For any other interval $`[a, b]`$, stretch it to $`[0, 1]`$ first. A stretched polynomial is still a polynomial.

It's the law of large numbers, used on a curve. The coin isn't real, and the theorem has nothing to do with luck. But it knows how to spread the weight.

## Slow but safe

For $`x^2`$, the largest distance is $`\frac{1}{4n}`$. So for an error of $`\frac{1}{1000}`$, you need degree 250, for a function that **is** a polynomial of degree 2! Nobody computes with Bernstein's polynomials when speed counts. But they never swing, they stay between the lowest and the highest value, and they always arrive. Designers love them: the curves of [NM47](/tracks/numerical-methods/nm47-which-curve) are made of the same pieces.

And the theorem itself is a strong tool. To prove something for all continuous functions, prove it for polynomials, and then use that they come as close as you like.

> [!PITFALL]
> The interval has to be closed and bounded. No polynomial stays close to $`\sin(x)`$ on the whole line, because every polynomial that isn't constant runs away.

> [!TIP]
> `bernstein(x^2, 4)` ([try it](/math#bernstein%28x%5E2%2C%204%29)) writes out the polynomial. `supnorm(x^2, x^2 + x*(1 - x)/4, 0, 1)` ([try it](/math#supnorm%28x%5E2%2C%20x%5E2%20%2B%20x%2A%281%20-%20x%29%2F4%2C%200%2C%201%29)) measures how far off it is.

## Practice

1. What's $`B_1(x)`$ for $`f(x) = x^2`$, at $`x = \frac{1}{2}`$?
2. What's $`B_2(x)`$ for $`f(x) = x^2`$, at $`x = \frac{1}{2}`$?
3. How far is $`B_{10}`$ from $`x^2`$ at most on $`[0, 1]`$?
4. How large does $`n`$ have to be so that $`B_n`$ is at most $`\frac{1}{100}`$ away from $`x^2`$?
5. $`f(x) = |x - \frac{1}{2}|`$. What's $`B_2(\frac{1}{2})`$?

And now:

6. What's $`B_7(0)`$ for $`f(x) = 3 + x^5`$?
7. $`f`$ has values between 2 and 5. Can $`B_n(x)`$ be 6 for some $`x`$ in $`[0, 1]`$?
8. $`f(x) = 4x + 1`$. What's $`B_{20}(\frac{1}{2})`$?
9. Is there a polynomial that's less than $`\frac{1}{100}`$ away from $`\frac{1}{x}`$ on all of $`(0, 1]`$?

:::solution Answers
1. $`\frac{1}{2}`$. With $`n = 1`$, it's just the line from $`(0, 0)`$ to $`(1, 1)`$.
2. $`\frac{3}{8}`$. $`\frac{1}{4} + \frac{1}{8}`$
3. $`\frac{1}{40}`$. At $`x = \frac{1}{2}`$.
4. $`25`$. $`\frac{1}{4n} \le \frac{1}{100}`$
5. $`\frac{1}{4}`$. $`\frac{1}{2} \cdot \frac{1}{4} + 0 \cdot \frac{1}{2} + \frac{1}{2} \cdot \frac{1}{4}`$
6. $`3`$. At 0, the coin never shows heads, so only $`f(0)`$ counts.
7. No. It's an average of values of $`f`$.
8. $`3`$. For a line, each $`B_n`$ is the line itself.
9. No. $`\frac{1}{x}`$ isn't bounded there, but every polynomial is.
:::
