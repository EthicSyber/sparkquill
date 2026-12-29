---
title: "RA49: Smooth means no gaps"
group: "Unit 4: Derivatives and integrals"
summary: Where there's a slope, there's no gap. The other way round, it's false, and very false.
---
## What you'll learn

- why a function with a slope is continuous
- the derivative as the best straight stand-in
- how many corners a function without gaps can have

## One way

> [!NOTE]
> If $`f`$ is differentiable at $`a`$, then $`f`$ is continuous at $`a`$.

> **Why?** For $`x \ne a`$, write the change as quotient times distance:
>
> ```math
> f(x) - f(a) = \frac{f(x) - f(a)}{x - a} \cdot (x - a)
> ```
>
> The first factor goes to $`f'(a)`$, a number. The second one goes to 0. So the product goes to $`f'(a) \cdot 0 = 0`$. That means $`f(x) \to f(a)`$. ∎

So before you look for a slope, look for gaps. $`\frac{|x|}{x}`$ with the value 0 at 0 is level on both sides, but it jumps at 0, so it has no derivative there.

## Not the other way

$`|x|`$ is continuous everywhere, but has a corner at 0. How bad can it get? $`|x| + |x - 1| + |x - 2|`$ has three corners. With an endless sum of smaller and smaller zigzags, you get a function without any gap that has **no slope at any place**. Weierstrass showed one in 1872, and many people were shocked. In unit 5, you'll build one yourself.

## The best straight stand-in

There's another way to say what a derivative is. It has no quotient in it, and it's the one that works in higher dimensions, too ([MV7](/tracks/multivariable-calculus/mv07-a-plane-that-touches)).

> [!NOTE]
> $`f`$ has the derivative $`m`$ at $`a`$ exactly if you can write $`f(x) = f(a) + m(x - a) + r(x)`$ with a rest $`r`$ that's small **even compared with the distance**: $`\frac{r(x)}{x - a} \to 0`$ for $`x \to a`$.

> **Why?** The equation says what $`r`$ is. Divide it by $`x - a`$:
>
> ```math
> \frac{r(x)}{x - a} = \frac{f(x) - f(a)}{x - a} - m
> ```
>
> The left side goes to 0 exactly if the quotient goes to $`m`$. ∎

Every continuous function has a rest that goes to 0. With a derivative, the rest loses the race against the distance, too. For $`x^2`$ at 3:

```math
x^2 = 9 + 6(x - 3) + (x - 3)^2
```

The rest is $`(x - 3)^2`$. At the distance $`\frac{1}{100}`$, it's only $`\frac{1}{10000}`$.

## Two pieces, one curve

A roller coaster is made of pieces. Where two of them meet, there mustn't be a gap, and no corner either. So both the values and the slopes have to agree. For $`x^2`$ up to 3, and $`ax + b`$ after that:

- the values: $`9 = 3a + b`$
- the slopes: $`6 = a`$

So $`a = 6`$ and $`b = -9`$. The second piece is the tangent.

> [!PITFALL]
> If both slopes are the same, but the values aren't, there's still no derivative. $`x^2`$ up to 0 and $`x^2 + 1`$ after it: from both sides, the pieces are level at 0, but the function jumps.

> [!TIP]
> `smoothglue(x^2, a*x + b, 3)` ([try it](/math#smoothglue%28x%5E2%2C%20a%2Ax%20%2B%20b%2C%203%29)) finds the two numbers for you.

## Practice

What's the rest $`r(x)`$ at the given distance?

1. $`f(x) = x^2`$ at $`a = 3`$, for $`x = 3.1`$
2. $`f(x) = x^2`$ at $`a = 50`$, for $`x = 50.1`$
3. $`f(x) = x^3`$ at $`a = 0`$, for $`x = \frac{1}{2}`$
4. $`f(x) = 7x + 1`$ at $`a = 2`$, for $`x = 5`$

And now:

5. $`f(x) = x^2`$ for $`x \le 1`$, and $`ax + b`$ after that. For which $`a`$ is there no gap and no corner?
6. What's $`b`$ in exercise 5?
7. $`f(x) = ax^2 + b`$ for $`x \le 2`$, and $`8x - 3`$ after that. For which $`a`$ do the slopes agree at 2?
8. At how many places does $`|x^2 - 4|`$ have a corner?
9. $`f`$ is differentiable at 5, and $`f(5) = 2`$. What's the limit of $`f`$ at 5?

:::solution Answers
1. $`\frac{1}{100}`$. The rest is $`(x - 3)^2`$.
2. $`\frac{1}{100}`$. The rest is $`(x - 50)^2`$, so the place doesn't matter.
3. $`\frac{1}{8}`$. The tangent at 0 is level, so the rest is $`x^3`$.
4. $`0`$. A straight line is its own tangent.
5. $`2`$. That's the slope of $`x^2`$ at 1.
6. $`-1`$. From $`1 = 2 + b`$.
7. $`2`$. From $`4a = 8`$.
8. $`2`$. At $`-2`$ and 2, where the inside changes its sign.
9. $`2`$. Differentiable means continuous.
:::
