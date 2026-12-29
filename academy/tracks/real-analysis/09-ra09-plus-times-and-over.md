---
title: "RA9: Plus, times and over"
group: "Unit 1: Numbers and limits"
summary: The rules for calculating with limits, proven with a detour and half an epsilon.
---
## What you'll learn

- why the limit of a sum is the sum of the limits
- the same for products and fractions
- the trick with $`\frac{\varepsilon}{2}`$

## The sum

You've used it for a long time: if $`a_n \to A`$ and $`b_n \to B`$, then $`a_n + b_n \to A + B`$. Now prove it.

> **Why?** Let $`\varepsilon > 0`$. By the triangle inequality,
>
> ```math
> |(a_n + b_n) - (A + B)| \le |a_n - A| + |b_n - B|
> ```
>
> You want the sum below $`\varepsilon`$, so make each part smaller than $`\frac{\varepsilon}{2}`$. You're allowed to do that, because $`a_n \to A`$ works for **every** positive number, and $`\frac{\varepsilon}{2}`$ is one. So there's a place $`N_1`$ for $`a_n`$, and a place $`N_2`$ for $`b_n`$. Take the larger one as $`N`$. From there on, both parts are small, and the sum is below $`\frac{\varepsilon}{2} + \frac{\varepsilon}{2} = \varepsilon`$. ∎

Remember two tricks: **split $`\varepsilon`$**, and **take the larger place**.

## The product

Here you add and take away the same thing, as in [RA5](/tracks/real-analysis/ra05-the-detour):

```math
a_nb_n - AB = a_n(b_n - B) + B(a_n - A)
```

> **Why?** $`a_n`$ converges, so it's bounded: $`|a_n| \le K`$ with some $`K > 0`$. So $`|a_nb_n - AB| \le K|b_n - B| + |B| \cdot |a_n - A|`$. Far enough out, $`|b_n - B|`$ is below $`\frac{\varepsilon}{2K}`$, and $`|a_n - A|`$ is below $`\frac{\varepsilon}{2|B| + 1}`$. Then both parts are below $`\frac{\varepsilon}{2}`$. ∎

The $`+1`$ is only there so that nobody divides by 0 when $`B = 0`$.

## The fraction

If $`B \ne 0`$, then $`b_n`$ stays away from 0 from some place on: $`|b_n| > \frac{|B|}{2}`$, by [RA8](/tracks/real-analysis/ra08-only-one-limit). So:

```math
\left|\frac{1}{b_n} - \frac{1}{B}\right| = \frac{|B - b_n|}{|b_n| \cdot |B|} \le \frac{2}{B^2}|b_n - B|
```

The right side goes to 0. For $`\frac{a_n}{b_n}`$, use the product rule with $`\frac{1}{b_n}`$.

> [!NOTE]
> If $`a_n \to A`$ and $`b_n \to B`$, then $`a_n + b_n \to A + B`$, $`a_nb_n \to AB`$, and $`\frac{a_n}{b_n} \to \frac{A}{B}`$ if $`B \ne 0`$.

## From one limit to all fractions

You've only proven $`\frac{1}{n} \to 0`$ with an $`\varepsilon`$. Together with these rules, that's enough for every fraction of polynomials:

```math
\frac{3n^2 + 5n}{2n^2 - 1} = \frac{3 + 5 \cdot \frac{1}{n}}{2 - \frac{1}{n} \cdot \frac{1}{n}} \to \frac{3 + 5 \cdot 0}{2 - 0 \cdot 0} = \frac{3}{2}
```

> [!PITFALL]
> The rules need two limits that exist. $`(-1)^n + (-1)^{n + 1}`$ is always 0, so it has a limit, but its two parts don't. And $`n \cdot \frac{1}{n}`$ is always 1, but you can't calculate "endless times 0".

> [!TIP]
> `limit((3n^2 + 5n)/(2n^2 - 1), n, inf)` ([try it](/math#limit%28%283n%5E2%20%2B%205n%29%2F%282n%5E2%20-%201%29%2C%20n%2C%20inf%29)) shows the same steps.

## Practice

$`a_n \to 6`$ and $`b_n \to -2`$. What's the limit?

1. $`a_n + 3b_n`$
2. $`a_nb_n`$
3. $`\frac{a_n}{b_n}`$
4. $`a_n^2 - b_n^2`$

What's the limit?

5. $`\frac{4n + 1}{2n - 3}`$
6. $`\frac{n^2 + 7}{3n^2 + n}`$
7. $`\frac{5n}{n^2 + 1}`$

And now:

8. $`|a_n - A| < 0.01`$ from $`n = 40`$ on, and $`|b_n - B| < 0.01`$ from $`n = 90`$ on. From where on is $`|(a_n + b_n) - (A + B)| < 0.02`$ for sure?
9. $`a_n + b_n`$ converges. Must $`a_n`$ converge?

:::solution Answers
1. $`0`$. $`6 - 6`$.
2. $`-12`$. $`6 \cdot (-2)`$.
3. $`-3`$. $`-2`$ isn't 0, so you may divide.
4. $`32`$. $`36 - 4`$.
5. $`2`$. Divide above and below by $`n`$.
6. $`\frac{1}{3}`$. Divide by $`n^2`$.
7. $`0`$. $`\frac{5 \cdot 0}{1 + 0}`$.
8. $`90`$. Take the larger place.
9. No. $`n`$ and $`-n`$ have the sum 0.
:::

## Self-check

> [!CHECK]
> - Why may you use $`\frac{\varepsilon}{2}`$ instead of $`\varepsilon`$?
> - Why do you take the larger one of two places?
> - What goes wrong if one of the two limits doesn't exist?
