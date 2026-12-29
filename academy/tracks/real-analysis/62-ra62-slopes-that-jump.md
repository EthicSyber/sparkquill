---
title: "RA62: Slopes that jump"
group: "Unit 4: Derivatives and integrals"
summary: A derivative can have gaps, but only wild ones. And without care, the fundamental theorem breaks.
---
## What you'll learn

- a function whose derivative isn't continuous
- why a derivative never skips a value
- three warnings about the fundamental theorem

## A slope with a gap

In [RA48](/tracks/real-analysis/ra48-the-slope-exactly), you met $`g(x) = x^2\sin(\frac{1}{x})`$ with $`g(0) = 0`$. It has the slope 0 at 0. At all other places, the rules give

```math
g'(x) = 2x\sin(\frac{1}{x}) - \cos(\frac{1}{x})
```

For $`x \to 0`$, the first term goes to 0. The second one swings between $`-1`$ and 1 forever. So $`g`$ is differentiable **everywhere**, but $`g'`$ has a gap at 0, a wild one.

```graph
alt: The curve y = x^2 sin(1/x) near 0, between the two parabolas x^2 and -x^2. It swings faster and faster, and the swings get smaller and smaller.
title: Slope 0 in the middle of endless swings
x: -0.3..0.3
y: -0.09..0.09
xstep: 0.1
ystep: 0.05
y = x^2*sin(1/x) for 0.012..0.3
y = x^2*sin(1/x) for -0.3..-0.012
y = x^2
y = -x^2
point (0, 0)
```

Can a derivative have a **jump**, too? Say, the slope $`-1`$ on the left and 1 on the right? $`|x|`$ tries, but it pays with a corner: at 0, there's no derivative at all.

## It never skips

> [!NOTE]
> **Darboux's theorem.** Let $`f`$ be differentiable on $`[a, b]`$, and let $`h`$ be between $`f'(a)`$ and $`f'(b)`$. Then there's a $`c`$ in between with $`f'(c) = h`$.

> **Why?** Let $`f'(a) < h < f'(b)`$. (Otherwise, look at $`-f`$.) Take $`g(x) = f(x) - hx`$. Then $`g'(a) < 0`$ and $`g'(b) > 0`$. $`g`$ is continuous, so it has a smallest value on $`[a, b]`$ ([RA43](/tracks/real-analysis/ra43-highest-and-lowest)). Where is it?
>
> - Not at $`a`$: the slope is below 0 there, so just to the right, $`g`$ is smaller.
> - Not at $`b`$: the slope is above 0 there, so just to the left, $`g`$ is smaller.
>
> So it's inside, at some $`c`$. By Fermat ([RA51](/tracks/real-analysis/ra51-flat-at-the-top)), $`g'(c) = 0`$. That means $`f'(c) = h`$. ∎

Compare it with [RA42](/tracks/real-analysis/ra42-nothing-is-skipped). There, a **continuous** function skips nothing. Here, $`f'`$ needn't be continuous. It's enough to be somebody's derivative.

> [!NOTE]
> A derivative has no jumps and no holes. All its gaps are wild, or it grows without end on the way there.

> **Why?** Let $`f'(x) \to L`$ for $`x \to a`$ from the right. By the mean value theorem, the quotient $`\frac{f(x) - f(a)}{x - a}`$ is $`f'(c)`$ with $`c`$ between $`a`$ and $`x`$. So it goes to $`L`$, too. But it goes to $`f'(a)`$. So $`f'(a) = L`$. If there's a limit from one side, it's already the value. ∎

So a function with a jump has **no** antiderivative on an interval around the jump, though it has an integral.

## Three warnings

The fundamental theorem has two halves, and they don't fit together perfectly.

1. **An integral, but no antiderivative.** A function with a jump. Its growing area has a corner.
2. **An antiderivative, but no integral.** $`x^2\sin(\frac{1}{x^2})`$, with 0 at 0, is differentiable everywhere. But its derivative has the term $`-\frac{2}{x}\cos(\frac{1}{x^2})`$, which isn't bounded near 0. So it has no Riemann integral on $`[0, 1]`$. Volterra even found one with a **bounded** derivative that isn't integrable.
3. **"Nearly everywhere" isn't enough.** The devil's staircase from [RA46](/tracks/real-analysis/ra46-the-way-back-has-no-gap) is continuous, and it has the slope 0 at every place outside the Cantor set, so everywhere apart from a set of length zero. The integral of 0 is 0. But the staircase climbs from 0 to 1. "Two values are enough" would say $`1 - 0 = 0`$.

> [!PITFALL]
> To find $`g'(0)`$ for $`x^2\sin(\frac{1}{x})`$, don't put 0 into the formula for $`g'`$. It has no value there. Go back to the definition.

> [!TIP]
> `slopekind(x^2*sin(1/x), 0)` ([try it](/math#slopekind%28x%5E2%2Asin%281%2Fx%29%2C%200%29)) goes back to the definition. `whereslope(x^3 - x, 2, 0, 3)` ([try it](/math#whereslope%28x%5E3%20-%20x%2C%202%2C%200%2C%203%29)) finds a slope in between.

## Practice

1. $`f(x) = x^3 - x`$. What are the slopes at 0 and at 2? Give the one at 2.
2. In exercise 1: where between 0 and 2 is the slope 2?
3. $`f'(0) = -3`$ and $`f'(1) = 4`$, and $`f`$ is differentiable. How many whole numbers are slopes of $`f`$ on $`[0, 1]`$ for sure?
4. What's the derivative of $`x^3\sin(\frac{1}{x})`$, with 0 at 0, at the place 0?
5. Is the derivative in exercise 4 continuous at 0?
6. $`f`$ is 1 for $`x < 0`$ and 3 for $`x \ge 0`$. Is there a function with the derivative $`f`$ everywhere?
7. What's $`\int_{-1}^{1} f(x)\,dx`$ for this $`f`$?
8. $`f'(x) \to 6`$ for $`x \to 2`$, and $`f`$ is differentiable at 2. What's $`f'(2)`$?
9. $`f`$ is differentiable everywhere, and $`f'`$ is never 0. $`f'(1) = 5`$. Can $`f'(2)`$ be $`-5`$?

:::solution Answers
1. $`11`$. $`3x^2 - 1`$, and at 0 it's $`-1`$.
2. $`1`$. $`3x^2 - 1 = 2`$
3. $`8`$. All from $`-3`$ to 4.
4. $`0`$. The quotient is $`x^2\sin(\frac{1}{x})`$.
5. Yes. $`3x^2\sin(\frac{1}{x}) - x\cos(\frac{1}{x})`$ goes to 0.
6. No. A derivative can't jump.
7. $`4`$. $`1 + 3`$
8. $`6`$. If there's a limit, it's the value.
9. No. It would have to be 0 somewhere in between.
:::
