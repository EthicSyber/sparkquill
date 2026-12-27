---
title: "CA27: When limits fight"
group: "Unit 2: What derivatives are good for"
summary: Zero over zero is a race. The derivatives tell you who's faster.
---
## What you'll learn

- L'Hôpital's rule for $`\frac{0}{0}`$ and $`\frac{\infty}{\infty}`$
- how to bring other forms into that shape
- which functions win far out

## A race to zero

What's this limit?

```math
\lim_{x \to 0} \frac{e^x - 1}{\sin 2x}
```

Both go to 0. The top pulls the fraction toward 0, and the bottom pulls it toward infinity. Who wins depends on **how fast** each one gets there. Near 0, each curve is almost its tangent:

```graph
alt: Near 0: the curve y = e to the x minus 1 with its dashed tangent y = x, and the curve y = sine of 2x with its dashed tangent y = 2x. All go through the origin.
title: Two curves and their tangents
x: -1.5..1.5
y: -1.5..1.5
xstep: 0.5
ystep: 0.5
y = e^x - 1
y = sin(2x)
dashed line (0, 0) (1, 1)
dashed line (0, 0) (1, 2)
point (0, 0)
text (1.15, 1.35) "x"
text (0.6, 1.4) "2x"
```

The top is about $`x`$, and the bottom about $`2x`$. So the fraction goes to $`\frac{1}{2}`$. The slopes decide.

## The rule

> **If top and bottom both go to 0, or both go to infinity, you may take the derivative of each. The limit stays the same.**

```math
\lim \frac{f(x)}{g(x)} = \lim \frac{f'(x)}{g'(x)}
```

It's called **L'Hôpital's rule**, say "low-pee-TAHL". Here it is at work:

```math
\lim_{x \to 0} \frac{e^x - 1}{\sin 2x} = \lim_{x \to 0} \frac{e^x}{2\cos 2x} = \frac{1}{2}
```

If you get $`\frac{0}{0}`$ again, do it again:

```math
\lim_{x \to 0} \frac{1 - \cos x}{x^2} = \lim_{x \to 0} \frac{\sin x}{2x} = \lim_{x \to 0} \frac{\cos x}{2} = \frac{1}{2}
```

## Who wins far out?

```math
\lim_{x \to \infty} \frac{\ln x}{x} = \lim_{x \to \infty} \frac{1}{x} = 0 \qquad \lim_{x \to \infty} \frac{x^2}{e^x} = \lim_{x \to \infty} \frac{2x}{e^x} = \lim_{x \to \infty} \frac{2}{e^x} = 0
```

Every power dies after enough derivatives, but $`e^x`$ never does. So far out, there's a clear order:

> **Logarithms are slower than powers, and powers are slower than exponentials.**

Even $`x^{100}`$ loses against $`e^x`$. It just takes a while.

## Other fights

**Zero times infinity.** Turn one factor upside down, and you have a fraction:

```math
\lim_{x \to 0^+} x\ln x = \lim_{x \to 0^+} \frac{\ln x}{\frac{1}{x}} = \lim_{x \to 0^+} \frac{\frac{1}{x}}{-\frac{1}{x^2}} = \lim_{x \to 0^+} (-x) = 0
```

**Exponents.** For $`(1 + \frac{1}{x})^x`$, the base goes to 1 and the exponent to infinity. Look at the logarithm first: $`x\ln(1 + \frac{1}{x})`$ goes to 1. So the limit itself is $`e^1 = e`$ ([AT39](/tracks/algebra-2/at39-interest-and-the-number-e)).

> [!PITFALL]
> Check the form **before** you use the rule. $`\frac{x + 3}{x + 1}`$ at 0 is simply 3. With the rule you'd get 1, and that's wrong. And it's not the quotient rule: top and bottom are done separately.

> [!TIP]
> [`lhopital((1 - cos(x))/x^2, x, 0)`](/math#lhopital%28%281%20-%20cos%28x%29%29%2Fx%5E2%2C%20x%2C%200%29) shows each round.

## Practice

1. $`\lim_{x \to 0} \dfrac{\sin 5x}{x}`$
2. $`\lim_{x \to 0} \dfrac{e^{3x} - 1}{2x}`$
3. $`\lim_{x \to 1} \dfrac{\ln x}{x - 1}`$
4. $`\lim_{x \to 2} \dfrac{x^3 - 8}{x - 2}`$
5. $`\lim_{x \to 0} \dfrac{x - \sin x}{x^3}`$
6. $`\lim_{x \to \infty} \dfrac{x}{e^x}`$
7. $`\lim_{x \to 0^+} \sqrt{x}\ln x`$
8. $`\lim_{x \to \infty} (1 + \dfrac{3}{x})^x`$
9. $`\lim_{x \to 0} \dfrac{x + 3}{x + 1}`$

:::solution Answers
1. $`5`$
2. $`\dfrac{3}{2}`$
3. $`1`$
4. $`12`$
5. $`\dfrac{1}{6}`$. The rule is used three times.
6. $`0`$
7. $`0`$
8. $`e^3`$
9. $`3`$. No fight, no rule.
:::

## Self-check

> [!CHECK]
> - For which two forms does the rule work?
> - What do you do with zero times infinity?
> - Who's faster far out, a power or an exponential?

## Checkpoint

One more use of the derivative, from the world of money: [CA28](/tracks/calculus/ca28-one-more).
