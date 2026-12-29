---
title: "RA35: No gap here"
group: "Unit 3: Continuity"
summary: A function is continuous at a place if its limit is its value, and that has surprising consequences nearby.
---
## What you'll learn

- the exact meaning of continuous
- why a function without a gap keeps its sign for a while
- how to close a gap, or make two pieces meet

## Three things in one line

In [PC44](/tracks/precalculus/pc44-without-lifting-the-pen), a function was continuous if you could draw it without lifting the pen. That's a picture, and pictures can't be used in proofs. Here's the sentence that can:

> [!NOTE]
> $`f`$ is **continuous at** $`a`$ if for each $`\varepsilon > 0`$, there's a $`\delta > 0`$ so that $`|f(x) - f(a)| < \varepsilon`$ for all $`x`$ with $`|x - a| < \delta`$ where $`f`$ has a value.

It's the definition of the limit with $`f(a)`$ in place of $`L`$. The place itself doesn't have to be left out any more, because there the distance is 0. In short: $`\lim_{x \to a} f(x) = f(a)`$.

If that's true at each place of a set, $`f`$ is **continuous on** that set. Then "small steps lead to small changes", at every place.

From the last two lessons, you already have: lines, $`x^2`$, $`\frac{1}{x}`$ for $`x \ne 0`$, and $`\sqrt{x}`$ for $`x \ge 0`$. You showed it at single places, but the same proofs work with a letter $`a`$.

*What about $`\frac{1}{x}`$ at 0?* There, it has no value, so the question doesn't even come up. $`\frac{1}{x}`$ is continuous wherever it has a value.

## It keeps its sign

> [!NOTE]
> **The sign stays.** If $`f`$ is continuous at $`a`$ and $`f(a) > 0`$, there's a strip around $`a`$ in which $`f(x) > \frac{f(a)}{2}`$.

> **Why?** You get to be the skeptic. Choose $`\varepsilon = \frac{f(a)}{2}`$. There's a $`\delta`$ with $`|f(x) - f(a)| < \frac{f(a)}{2}`$ in the strip. So $`f(x) > f(a) - \frac{f(a)}{2} = \frac{f(a)}{2}`$. ∎

One single value that's above 0 gives you a whole interval with values above 0. A function without gaps can't be positive at one lonely point. You'll use this again and again.

## Close the gap, glue the pieces

$`\frac{x^2 - 4}{x - 2}`$ has no value at 2, but it has the limit 4. If you define the value 4 there, the new function is continuous. No other number does it, because there's only one limit.

And in a function made of two pieces, both have to go to the same height:

```math
f(x) = x^2 + c \text{ for } x \le 2, \qquad f(x) = 3x \text{ for } x > 2
```

The left piece ends at $`4 + c`$, the right one starts at 6. So $`f`$ is continuous exactly for $`c = 2`$.

## A lonely point

What if a function only has values at the whole numbers? Take $`a = 5`$ and $`\delta = \frac{1}{2}`$. In this strip, the only place with a value is 5 itself, and there the distance is 0. So **every** function on the whole numbers is continuous! It sounds odd, but it's right: there's nothing close to 5 that its value could be away from.

> [!PITFALL]
> Continuous at one place doesn't mean continuous around it. In [RA39](/tracks/real-analysis/ra39-strange-functions), you'll meet a function that's continuous at 0, and nowhere else.

> [!TIP]
> `glue(x^2 + c, 3x, 2)` ([try it](/math#glue%28x%5E2%20%2B%20c%2C%203x%2C%202%29)) finds the number that makes the pieces meet, and `kindofgap(sin(x)/x, 0)` ([try it](/math#kindofgap%28sin%28x%29%2Fx%2C%200%29)) tells you which value closes a gap.

## Practice

Which value closes the gap?

1. $`\frac{x^2 - 25}{x - 5}`$ at 5
2. $`\frac{x^3}{x}`$ at 0
3. $`\frac{\sqrt{x} - 1}{x - 1}`$ at 1

For which $`c`$ do the pieces meet?

4. $`x + c`$ for $`x \le 1`$, and $`4x`$ for $`x > 1`$
5. $`cx`$ for $`x \le 3`$, and $`x^2`$ for $`x > 3`$
6. $`c`$ for $`x \le 0`$, and $`\cos(x)`$ for $`x > 0`$

And now:

7. $`f`$ is continuous at 7, and $`f(7) = 10`$. There's a strip in which $`f(x)`$ is above which number, by the theorem?
8. Is $`\frac{1}{x}`$ continuous at every place where it has a value?
9. A function is defined for the whole numbers only. Is it continuous?

:::solution Answers
1. $`10`$.
2. $`0`$. Apart from 0, it's $`x^2`$.
3. $`\frac{1}{2}`$, because $`x - 1 = (\sqrt{x} - 1)(\sqrt{x} + 1)`$.
4. $`3`$.
5. $`3`$, because $`3c = 9`$.
6. $`1`$.
7. $`5`$. That's half of the value.
8. Yes. At 0, it has no value, so 0 doesn't count.
9. Yes. Near each place, there's no other place with a value.
:::
