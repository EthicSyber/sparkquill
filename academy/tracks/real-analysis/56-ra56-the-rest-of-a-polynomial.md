---
title: "RA56: The rest of a polynomial"
group: "Unit 4: Derivatives and integrals"
summary: How far is a Taylor polynomial from its function? A mean value theorem with more derivatives knows.
---
## What you'll learn

- Taylor's theorem with a rest that you can estimate
- a proof that uses Rolle again and again
- the test with the second derivative, finally proven

## One derivative more

The mean value theorem says $`f(x) = f(a) + f'(c)(x - a)`$. Read it like this: the constant $`f(a)`$ is a poor copy of $`f`$, and the rest is a derivative at some place in between. Taylor's theorem does the same with a better copy. In [CA70](/tracks/calculus/ca70-everything-from-one-point), you made the polynomial

```math
P(x) = f(a) + f'(a)(x - a) + \frac{f''(a)}{2!}(x - a)^2 + \dots + \frac{f^{(n)}(a)}{n!}(x - a)^n
```

It has the same value and the same first $`n`$ derivatives at $`a`$ as $`f`$.

> [!NOTE]
> **Taylor, with Lagrange's rest.** Let $`f`$ have $`n + 1`$ derivatives on an interval with $`a`$ and $`x`$. Then there's a $`c`$ between $`a`$ and $`x`$ with

```math
f(x) = P(x) + \frac{f^{(n + 1)}(c)}{(n + 1)!}(x - a)^{n + 1}
```

For $`n = 0`$, it's the mean value theorem.

> **Why?** Hold $`x`$ fixed. Choose the number $`K`$ so that $`f(x) = P(x) + K(x - a)^{n + 1}`$. Look at
>
> ```math
> g(t) = f(t) - P(t) - K(t - a)^{n + 1}
> ```
>
> At $`t = a`$, $`g`$ is 0, and so are its first $`n`$ derivatives. At $`t = x`$, $`g`$ is 0, by the choice of $`K`$. So by Rolle, $`g'`$ is 0 at some $`c_1`$ between $`a`$ and $`x`$. And $`g'(a) = 0`$, so $`g''`$ is 0 at some $`c_2`$ between $`a`$ and $`c_1`$. Go on: $`g^{(n + 1)}`$ is 0 at some $`c`$. But $`P`$ has the degree $`n`$, so its derivative number $`n + 1`$ is 0. What's left is
>
> ```math
> f^{(n + 1)}(c) - K \cdot (n + 1)! = 0
> ```
>
> So $`K = \frac{f^{(n + 1)}(c)}{(n + 1)!}`$. ∎

## You don't know $`c`$, and you don't need it

For $`\sin(x)`$, all derivatives have a size of at most 1. So with the polynomial of degree $`n`$ at 0:

```math
|\sin(x) - P(x)| \le \frac{|x|^{n + 1}}{(n + 1)!}
```

The factorial grows faster than any power. So for each fixed $`x`$, the rest goes to 0: the sine **is** its series, everywhere. The same proof works for the cosine, and for $`e^x`$, where the derivative is at most $`e^{|x|}`$ between 0 and $`x`$.

**How good is $`x - \frac{x^3}{6}`$ at $`x = \frac{1}{2}`$?** The term with $`x^4`$ is 0, so this is the polynomial of degree 4, too. The rest is at most $`\frac{1}{2^5 \cdot 120} = \frac{1}{3840}`$.

## Peaks and valleys

Let $`f'(a) = 0`$ and $`f''(a) > 0`$, and let $`f''`$ be continuous. Then $`f''`$ is positive in a strip around $`a`$ ([RA35](/tracks/real-analysis/ra35-no-gap-here)). In that strip,

```math
f(x) = f(a) + 0 + \frac{f''(c)}{2}(x - a)^2 \ge f(a)
```

So there's a valley at $`a`$. That's the second derivative test from [CA18](/tracks/calculus/ca18-which-way-it-bends), proven.

> [!PITFALL]
> A small rest at each step isn't automatic. There's a function with derivatives of every order, all of them 0 at 0, and it isn't 0. Its Taylor polynomials are all 0, and the rest is the whole function. You'll meet it in unit 5.

> [!TIP]
> `restplace(x^3, 1, 1, 2)` ([try it](/math#restplace%28x%5E3%2C%201%2C%201%2C%202%29)) finds the $`c`$, where that's possible. `taylorerror(sin(x), 0, 5, 1)` ([try it](/math#taylorerror%28sin%28x%29%2C%200%2C%205%2C%201%29)) compares the rest with its bound.

## Practice

1. $`f(x) = x^2`$ with $`a = 1`$ and $`n = 1`$. What's the rest at $`x = 4`$?
2. $`f(x) = x^3`$ with $`a = 0`$ and $`n = 2`$. What's the rest at $`x = 2`$?
3. $`f(x) = x^3`$ with $`a = 0`$ and $`n = 1`$. What's $`c`$ for $`x = 6`$?
4. $`f(x) = x^4`$ with $`a = 0`$ and $`n = 2`$. What's $`c`$ for $`x = 8`$?
5. $`f(x) = \frac{1}{x}`$ with $`a = 1`$ and $`n = 0`$. What's $`c`$ for $`x = 4`$?
6. $`e^x`$ with $`n = 3`$ at $`x = 1`$. Because $`e < 3`$, the rest is below which number?
7. $`\cos(x)`$ with $`n = 3`$ at $`x = \frac{1}{10}`$. What does the bound for the rest say?
8. Which degree is enough for $`\sin(1)`$ with a rest of at most $`\frac{1}{5000}`$, by the bound? Give the smallest $`n`$.
9. $`f'(2) = 0`$ and $`f''(2) = -3`$, and $`f''`$ is continuous. Is there a peak or a valley at 2?

:::solution Answers
1. $`9`$. The rest is $`(x - 1)^2`$.
2. $`8`$. The polynomial is 0.
3. $`2`$. $`\frac{6c}{2} \cdot 36 = 216`$
4. $`2`$. $`\frac{24c}{6} \cdot 512 = 4096`$
5. $`2`$. $`-\frac{1}{c^2} \cdot 3 = \frac{1}{4} - 1`$
6. $`\frac{1}{8}`$. $`\frac{3}{4!}`$
7. $`\frac{1}{240000}`$. $`\frac{1}{4! \cdot 10^4}`$
8. $`6`$. $`7! = 5040`$, and $`6! = 720`$ is too small.
9. A peak. The curve bends downward.
:::
