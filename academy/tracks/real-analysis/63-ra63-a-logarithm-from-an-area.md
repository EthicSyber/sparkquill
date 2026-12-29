---
title: "RA63: A logarithm from an area"
group: "Unit 4: Derivatives and integrals"
summary: One area under one simple curve gives you logarithms, the number e, and all powers.
---
## What you'll learn

- the logarithm, defined without any exponents
- $`e^x`$ and $`a^x`$ for every real $`x`$, at last with a proper definition
- what you now know about derivatives and integrals, on one page

## A gap in the power rule

The antiderivative of $`x^n`$ is $`\frac{x^{n + 1}}{n + 1}`$, for every whole $`n`$ but one. For $`\frac{1}{x}`$, you'd divide by 0. But $`\frac{1}{x}`$ is continuous for $`x > 0`$. So it **has** an antiderivative, by [RA61](/tracks/real-analysis/ra61-the-two-halves-meet). Take it, and give it a name.

```math
L(x) = \int_1^x \frac{1}{t}\,dt
```

Forget for a moment that you know logarithms. What can you find out about $`L`$?

- $`L(1) = 0`$, and $`L'(x) = \frac{1}{x}`$.
- $`L' > 0`$, so $`L`$ is strictly rising ([RA54](/tracks/real-analysis/ra54-what-a-slope-tells)).

> [!NOTE]
> $`L(a \cdot x) = L(a) + L(x)`$ for all $`a > 0`$ and $`x > 0`$.

> **Why?** Hold $`a`$ fixed. The derivative of $`L(ax)`$ is $`\frac{1}{ax} \cdot a = \frac{1}{x}`$, by the chain rule. That's the derivative of $`L(x)`$, too. So they differ by a constant: $`L(ax) = L(x) + C`$. Put in $`x = 1`$: $`C = L(a)`$. ∎

It turns products into sums. That's what a logarithm does! So $`L(2^n) = n \cdot L(2)`$, and $`L(2) > \frac{1}{2}`$, because $`\frac{1}{t} \ge \frac{1}{2}`$ on $`[1, 2]`$. So $`L`$ grows without end, and $`L(\frac{1}{2^n}) = -nL(2)`$ falls without end. As it's continuous, it reaches **every** real number exactly once.

## Turn it around

So $`L`$ has an inverse on all real numbers. Call it $`E`$. By [RA50](/tracks/real-analysis/ra50-the-rules-with-proof), its slope is

```math
E'(y) = \frac{1}{L'(E(y))} = E(y)
```

It's its own derivative, and $`E(0) = 1`$. By [RA54](/tracks/real-analysis/ra54-what-a-slope-tells), there's only one such function. So $`E(y) = e^y`$, and $`L`$ is $`\ln`$. And the number $`e`$ is the place where the area reaches 1.

Now you can say what $`2^{\pi}`$ is. For $`a > 0`$ and any real $`x`$:

```math
a^x = e^{x\ln(a)}
```

For fractions $`x`$, it's the old power. And $`a^x \cdot a^y = a^{x + y}`$ comes from $`E(u)E(v) = E(u + v)`$.

```graph
alt: The curve y = 1/x for x from 0.3 to 4. The area under it from 1 to about 2.72 is filled. It's exactly 1.
title: The area reaches 1 at e
x: 0..4
y: 0..3
xstep: 1
ystep: 1
y = 1/x for 0.33..4
area 1/x for 1..2.71828
text (1.75, 0.27) "1"
point (2.71828, 0) "e"
```

## An old promise

In [RA11](/tracks/real-analysis/ra11-up-but-never-over), you looked at $`\frac{1}{n + 1} + \frac{1}{n + 2} + \dots + \frac{1}{2n}`$. You knew that it has a limit, but not which one. Now cut $`[1, 2]`$ into $`n`$ equal pieces and take the lower sum of $`\frac{1}{t}`$. The lowest value of a piece is at its right end $`1 + \frac{k}{n}`$:

```math
L = \frac{1}{n} \cdot (\frac{n}{n + 1} + \frac{n}{n + 2} + \dots + \frac{n}{2n}) = \frac{1}{n + 1} + \dots + \frac{1}{2n}
```

So the limit is $`\ln(2)`$. The same number is the partial sum of $`1 - \frac{1}{2} + \frac{1}{3} - \frac{1}{4} + \dots`$ up to the term number $`2n`$. So that series has the sum $`\ln(2)`$, which [RA23](/tracks/real-analysis/ra23-back-and-forth) only borrowed.

**The harmonic sum.** In the same way, $`1 + \frac{1}{2} + \dots + \frac{1}{N}`$ is an upper sum of $`\frac{1}{t}`$ on $`[1, N + 1]`$. So it's above $`\ln(N + 1)`$. Without the 1 in front, it's a lower sum on $`[1, N]`$, so it's below $`1 + \ln(N)`$. That's why it grows like a logarithm, as you saw in [RA18](/tracks/real-analysis/ra18-small-isnt-enough).

## The unit on one page

| Question | Answer | Lesson |
|---|---|---|
| What's a slope? | a limit of quotients | RA48 |
| Why is it 0 at a peak? | the two sides disagree about the sign | RA51 |
| What connects slopes and changes? | the mean value theorem | RA53 |
| How good is a polynomial copy? | the next derivative knows | RA56 |
| What's an area? | what's between all lower and all upper sums | RA57 |
| What has one? | what has only few gaps | RA59 |
| Why do the two undo each other? | an average over a tiny interval is the value | RA61 |

At the root of all of it, there's one chain: no holes in the numbers, so a highest value, so Fermat, so Rolle, so the mean value theorem, so the fundamental theorem.

> [!PITFALL]
> $`\ln(x + y)`$ isn't $`\ln(x) + \ln(y)`$. The rule is about products.

> [!TIP]
> `darboux(1/x, 1, 2, 10)` ([try it](/math#darboux%281%2Fx%2C%201%2C%202%2C%2010%29)) locks $`\ln(2)`$ between two fractions.

## Practice

Let $`L(2) = p`$ and $`L(3) = q`$. Write it with $`p`$ and $`q`$.

1. $`L(6)`$
2. $`L(8)`$
3. $`L(\frac{3}{2})`$
4. $`L(\sqrt{2})`$

And now:

5. What's the lower sum of $`\frac{1}{t}`$ on $`[1, 2]`$ with 2 equal pieces?
6. And the upper sum?
7. With $`n`$ pieces, how far are the two sums apart?
8. What's the limit of $`\frac{1}{n + 1} + \frac{1}{n + 2} + \dots + \frac{1}{3n}`$?
9. What's the derivative of $`2^x`$ at 0?

:::solution Answers
1. $`p + q`$. $`6 = 2 \cdot 3`$
2. $`3p`$. $`8 = 2^3`$
3. $`q - p`$. A quotient becomes a difference.
4. $`\frac{p}{2}`$. Twice this is $`L(2)`$.
5. $`\frac{7}{12}`$. $`\frac{1}{3} + \frac{1}{4}`$
6. $`\frac{5}{6}`$. $`\frac{1}{2} + \frac{1}{3}`$
7. $`\frac{1}{2n}`$. The function falls from 1 to $`\frac{1}{2}`$.
8. $`\ln(3)`$. It's a lower sum on $`[1, 3]`$ with pieces of the width $`\frac{1}{n}`$.
9. $`\ln(2)`$. $`2^x = e^{x\ln(2)}`$
:::
