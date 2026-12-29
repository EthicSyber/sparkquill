---
title: "RA60: Cut, add and compare"
group: "Unit 4: Derivatives and integrals"
summary: The rules for integrals come from sums, and one inequality does most of the work.
---
## What you'll learn

- why you may split integrals and add them
- the most useful inequality about integrals
- a mean value theorem for areas

## The rules

> [!NOTE]
> Let $`f`$ and $`g`$ be integrable on $`[a, b]`$, and $`c`$ be a number.
> - $`c \cdot f`$ and $`f + g`$ are integrable, and their integrals are $`c`$ times the one of $`f`$, and the sum of both.
> - For $`a < m < b`$, the integrals from $`a`$ to $`m`$ and from $`m`$ to $`b`$ add up to the one from $`a`$ to $`b`$.
> - If $`f \le g`$ everywhere, then the integral of $`f`$ is at most the one of $`g`$.

> **Why?** For the sum: in each piece, no value of $`f + g`$ is above $`M_f + M_g`$, or below $`m_f + m_g`$. So
>
> ```math
> L_f(P) + L_g(P) \le L_{f + g}(P) \le U_{f + g}(P) \le U_f(P) + U_g(P)
> ```
>
> Choose $`P`$ so that $`U_f - L_f`$ and $`U_g - L_g`$ are both below $`\frac{\varepsilon}{2}`$. Then both ends of this line are less than $`\varepsilon`$ apart, and the sum of the two integrals is between them, too. So $`f + g`$ is integrable, with that number.
>
> For the second rule, make $`m`$ a cut. More cuts don't hurt, and then each sum falls into two parts.
>
> For the third one, each lower sum of $`f`$ is at most the lower sum of $`g`$ with the same cuts. ∎

Do you see why $`L_f + L_g`$ can really be smaller than $`L_{f + g}`$? $`f`$ and $`g`$ may have their lowest values at different places.

## The size of an integral

> [!NOTE]
> If $`f`$ is integrable, so is $`|f|`$, and

```math
|\int_a^b f(x)\,dx| \le \int_a^b |f(x)|\,dx
```

> **Why?** The swing of $`|f|`$ in a piece is at most the swing of $`f`$, because $`||u| - |v|| \le |u - v|`$. So Riemann's test works for $`|f|`$, too. And $`-|f| \le f \le |f|`$, so the integral of $`f`$ is between minus and plus the integral of $`|f|`$. ∎

It's the triangle inequality for endlessly many terms. Together with the third rule: if $`|f| \le M`$ on $`[a, b]`$, then the size of the integral is at most $`M(b - a)`$. You'll use that again and again.

**An example.** How large can $`\int_0^2 \frac{\sin(x^3)}{x^2 + 4}\,dx`$ be? No formula helps. But the size of the function is at most $`\frac{1}{4}`$. So the integral is between $`-\frac{1}{2}`$ and $`\frac{1}{2}`$.

## An average that's reached

> [!NOTE]
> If $`f`$ is **continuous** on $`[a, b]`$, then there's a $`c`$ in $`[a, b]`$ with

```math
\int_a^b f(x)\,dx = f(c) \cdot (b - a)
```

> **Why?** Let $`m`$ and $`M`$ be the lowest and the highest value. Then the integral is between $`m(b - a)`$ and $`M(b - a)`$. Divide by $`b - a`$: the average is between $`m`$ and $`M`$. Continuous functions skip nothing ([RA42](/tracks/real-analysis/ra42-nothing-is-skipped)), so it's a value of $`f`$. ∎

For a function with a jump, it can fail: 0 on $`[0, 1]`$ and 1 after that, up to 2, has the average $`\frac{1}{2}`$, and that's never a value.

## Sums with your own places

A **Riemann sum** takes any place $`t_k`$ in each piece, and adds up $`f(t_k)`$ times the width. It's always between $`L(P)`$ and $`U(P)`$. For an integrable function, all these sums go to the integral if the widest piece goes to 0, whichever places you take.

> [!PITFALL]
> $`|f|`$ integrable doesn't mean that $`f`$ is. Take 1 at the fractions, and $`-1`$ elsewhere. Its size is 1 everywhere, but the function itself has no integral.

> [!TIP]
> `cutsum(x^2, [0, 1, 3], [1/2, 2])` ([try it](/math#cutsum%28x%5E2%2C%20%5B0%2C%201%2C%203%5D%2C%20%5B1%2F2%2C%202%5D%29)) adds up with your own cuts and places.

## Practice

The integral of $`f`$ on $`[0, 2]`$ is 5, and on $`[2, 6]`$ it's $`-3`$. The integral of $`g`$ on $`[0, 2]`$ is 4.

1. What's the integral of $`f`$ on $`[0, 6]`$?
2. What's the integral of $`2f - g`$ on $`[0, 2]`$?
3. At least how large is the integral of $`|f|`$ on $`[0, 6]`$?

And now:

4. $`|f(x)| \le 3`$ on $`[1, 5]`$. How large can the integral of $`f`$ be at most?
5. What's the average of $`x^2`$ on $`[0, 3]`$?
6. At which place of $`[0, 3]`$ is this average reached?
7. What's the Riemann sum of $`x^2`$ with the cuts $`0, 2, 3`$ and the places $`1, 3`$?
8. The function is 1 at the fractions and $`-1`$ elsewhere. What's the integral of its size on $`[0, 4]`$?
9. $`f \ge 0`$ is continuous, and its integral on $`[0, 1]`$ is 0. Can $`f(\frac{1}{2})`$ be $`\frac{1}{10}`$?

:::solution Answers
1. $`2`$. $`5 - 3`$
2. $`6`$. $`2 \cdot 5 - 4`$
3. $`8`$. $`5 + 3`$
4. $`12`$. $`3 \cdot 4`$
5. $`3`$. $`\frac{9}{3}`$
6. $`\sqrt{3}`$. $`c^2 = 3`$
7. $`11`$. $`2 \cdot 1 + 1 \cdot 9`$
8. $`4`$. The size is 1 everywhere.
9. No. It would stay above $`\frac{1}{20}`$ in a whole strip, and that has an area.
:::
