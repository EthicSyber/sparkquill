---
title: "CA75: What series are for"
group: "Unit 5: Series"
summary: One page with all the tests, and one with all the series.
---
## What you'll learn

- how the whole unit fits together
- which series to know by heart
- what to practice before you go on

## Two questions

Everything in this unit answers one of two questions.

**Does it converge?** Look at the terms first. If they don't go to 0, stop. Then compare with one you know, look at the signs, or divide the next term by this one. [CA66](/tracks/calculus/ca66-which-test) has the order.

**What does it add up to?** That's harder. You can do it when the series telescopes, when it's geometric, or when it's one of the great series with a number put in.

## The great series

| Function | Series | For |
|---|---|---|
| $`\frac{1}{1 - x}`$ | $`1 + x + x^2 + x^3 + \dots`$ | $`-1 < x < 1`$ |
| $`e^x`$ | $`1 + x + \frac{x^2}{2!} + \frac{x^3}{3!} + \dots`$ | every $`x`$ |
| $`\sin x`$ | $`x - \frac{x^3}{3!} + \frac{x^5}{5!} - \dots`$ | every $`x`$ |
| $`\cos x`$ | $`1 - \frac{x^2}{2!} + \frac{x^4}{4!} - \dots`$ | every $`x`$ |
| $`\ln(1 + x)`$ | $`x - \frac{x^2}{2} + \frac{x^3}{3} - \dots`$ | $`-1 < x \le 1`$ |
| $`\arctan x`$ | $`x - \frac{x^3}{3} + \frac{x^5}{5} - \dots`$ | $`-1 \le x \le 1`$ |
| $`(1 + x)^p`$ | $`1 + px + \frac{p(p - 1)}{2!} x^2 + \dots`$ | $`-1 < x < 1`$ |

Everything else comes from these: put something in, multiply, take the derivative, integrate.

## The whole idea in one example

*Work out $`\int_0^{1/2} \frac{\sin x}{x} \, dx`$ to four digits.* There's no antiderivative. But there's a series, and you can integrate it:

```math
\int_0^{1/2} \left(1 - \frac{x^2}{3!} + \frac{x^4}{5!} - \dots\right) dx = \frac{1}{2} - \frac{1}{3 \cdot 3! \cdot 2^3} + \frac{1}{5 \cdot 5! \cdot 2^5} - \dots
```

The first two terms give $`0.49306`$. The third one is only $`0.00005`$, and the signs take turns, so you're already close enough. With the third, it's $`0.49311`$.

You needed a new series from an old one, an integral of each term, and a limit for the error. That's the whole unit in four lines.

```graph
alt: The curve sine of x over x, a wave that gets flatter on both sides of a hill of height 1 in the middle. The colored area from 0 to one half is under the hill.
title: No antiderivative, but a series
x: -10..10
y: -0.45..1.35
xstep: 2
ystep: 0.5
y = sin(x)/x
area sin(x)/x for 0..0.5
```

> [!TIP]
> For every type of problem in this unit, there's a tool in the [math tools](/math): `converges`, `interval`, `partialsums`, `sum`, `taylor`, `powerseries` and `taylorerror`. Use them to check your work, not to replace it.

## Practice

1. What's $`\sum_{k=1}^{\infty} \dfrac{3}{4^k}`$?
2. Does $`\sum_{k=1}^{\infty} \dfrac{k}{k^2 + 1}`$ converge?
3. Does $`\sum_{k=1}^{\infty} \dfrac{(-1)^k}{\sqrt[3]{k}}`$ converge absolutely, conditionally or not at all?
4. Does $`\sum_{k=1}^{\infty} \dfrac{k \cdot 2^k}{3^k}`$ converge?
5. For which $`x`$ does $`\sum_{k=1}^{\infty} \dfrac{(x + 1)^k}{k \cdot 2^k}`$ converge?
6. What's the Taylor polynomial of $`\sin(2x)`$ at 0 with the degree 3?
7. What's $`\sum_{k=0}^{\infty} \dfrac{(-1)^k}{(2k)!}`$?
8. What's $`\lim_{x \to 0} \dfrac{\ln(1 + x) - x}{x^2}`$?
9. What do the first two terms of the series give for $`\int_0^1 \cos(x^2) \, dx`$?
10. How far off is $`\cos(0.1) \approx 1 - 0.005`$ at most?
11. Write $`e^{3i\pi/2}`$ without an exponent.

:::solution Answers
1. $`1`$
2. It diverges, like $`\frac{1}{k}`$.
3. Conditionally
4. It converges. The quotient goes to $`\frac{2}{3}`$.
5. $`-3 \le x < 1`$
6. $`2x - \dfrac{4x^3}{3}`$
7. $`\cos 1`$
8. $`-\dfrac{1}{2}`$
9. $`\dfrac{9}{10}`$
10. $`\dfrac{1}{240000}`$, which is $`\frac{0.1^4}{4!}`$.
11. $`-i`$
:::

## Self-check

> [!CHECK]
> - Which of the great series do you know without looking?
> - Which test do you still find hard?
> - What would you do with $`\int_0^1 \frac{1 - \cos x}{x^2} \, dx`$?

## Checkpoint

Type your answers in the [Series](/decks/series) deck, and get new problems on every run in [Endless series](/decks/generate:series). Then take the [whole quiz](/decks/calculus-quiz) again.

One unit is left, and it's the one calculus was invented for: equations that say how something changes, and leave you to find out what it is.
