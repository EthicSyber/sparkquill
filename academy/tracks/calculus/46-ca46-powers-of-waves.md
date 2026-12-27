---
title: "CA46: Powers of waves"
group: "Unit 4: More ways to integrate"
summary: An odd power hides a substitution, an even one a doubled angle.
---
## What you'll learn

- how to integrate powers of sine and cosine
- why odd and even are two different stories
- where 230 volts come from

## Odd: split one off

*What's $`\int \sin^3 x \, dx`$?* Take **one** sine away and keep it for the substitution. What's left is an even power, and the theorem of Pythagoras ([TR10](/tracks/trigonometry/tr10-one-gives-the-others)) turns it into cosines:

```math
\int \sin^3 x \, dx = \int (1 - \cos^2 x) \sin x \, dx
```

Now $`u = \cos x`$ with $`du = -\sin x \, dx`$. The sine you kept is exactly what $`du`$ needs:

```math
\int (1 - \cos^2 x) \sin x \, dx = -\int (1 - u^2) \, du = -\cos x + \frac{\cos^3 x}{3} + C
```

It works for any product of sines and cosines, as long as **one of the two exponents is odd**. That one gives a factor away.

## Even: double the angle

With $`\int \cos^2 x \, dx`$ that fails. Split off a cosine, and another single one is left over. Instead, use the formulas from [TR31](/tracks/trigonometry/tr31-squares-without-squares). They turn a square into a wave without a square:

```math
\cos^2 x = \frac{1 + \cos(2x)}{2} \qquad \sin^2 x = \frac{1 - \cos(2x)}{2}
```

And that you can integrate term by term:

```math
\int \cos^2 x \, dx = \frac{x}{2} + \frac{\sin(2x)}{4} + C
```

For $`\cos^4 x`$, do it twice. It's dull, but it always ends.

## The average of a squared wave

The picture shows $`\sin^2 x`$. It swings between 0 and 1, and it looks as if it were $`\frac{1}{2}`$ on average. It is:

```math
\frac{1}{\pi} \int_0^{\pi} \sin^2 x \, dx = \frac{1}{\pi} \left[\frac{x}{2} - \frac{\sin(2x)}{4}\right]_0^{\pi} = \frac{1}{2}
```

```graph
alt: The graph of sine squared from 0 to 2 pi. It has two hills of the height 1 and touches 0 at 0, pi and 2 pi. A dashed line at the height one half cuts off as much above as is missing below.
title: The hills fill the valleys up to one half
x: -0.3..6.8
y: -0.3..1.4
xstep: pi/2
ystep: 0.5
y = sin(x)^2 for 0..2pi
area sin(x)^2 for 0..pi
dashed segment (0, 1/2) (2pi, 1/2)
```

The power of an electric current depends on the **square** of the voltage. In a European socket, the voltage swings between $`-325`$ and 325 volts. The average of its square is half of $`325^2`$, and the root of that is $`\frac{325}{\sqrt{2}} \approx 230`$ volts. That's the number on the label: a steady voltage with the same power.

## Tangents

For the tangent, use $`\tan^2 x = \frac{1}{\cos^2 x} - 1`$. The first part is the slope of the tangent itself:

```math
\int \tan^2 x \, dx = \int \left(\frac{1}{\cos^2 x} - 1\right) dx = \tan x - x + C
```

For higher powers, change only two of the tangents, and go on with what's left.

> [!PITFALL]
> $`\int \sin^2 x \, dx`$ is **not** $`\frac{\sin^3 x}{3}`$. The derivative of $`\frac{\sin^3 x}{3}`$ is $`\sin^2 x \cos x`$, with the slope of the inside. Without the $`\cos x`$, the power rule can't be used.

> [!TIP]
> [`integrate(sin(x)^3*cos(x)^2)`](/math#integrate%28sin%28x%29%5E3%2Acos%28x%29%5E2%29) tells you which of the two ways it takes. A product of two different waves, such as $`\sin(3x) \cos x`$, becomes a sum first, as in [TR33](/tracks/trigonometry/tr33-products-and-beats).

## Practice

1. $`\int \cos^3 x \, dx`$
2. $`\int \sin^2 x \, dx`$
3. $`\int \sin^2 x \cos^3 x \, dx`$
4. $`\int_0^{\pi} \sin^2 x \, dx`$
5. $`\int \cos^2(3x) \, dx`$
6. $`\int \tan^3 x \, dx`$
7. $`\int_0^{\pi/2} \sin^3 x \cos^2 x \, dx`$
8. $`\int \sin(3x) \cos x \, dx`$
9. $`\int \sin^2 x \cos^2 x \, dx`$

:::solution Answers
1. $`\sin x - \dfrac{\sin^3 x}{3} + C`$
2. $`\dfrac{x}{2} - \dfrac{\sin(2x)}{4} + C`$
3. $`\dfrac{\sin^3 x}{3} - \dfrac{\sin^5 x}{5} + C`$
4. $`\dfrac{\pi}{2}`$
5. $`\dfrac{x}{2} + \dfrac{\sin(6x)}{12} + C`$
6. $`\dfrac{\tan^2 x}{2} + \ln|\cos x| + C`$
7. $`\dfrac{2}{15}`$
8. $`-\dfrac{\cos(4x)}{8} - \dfrac{\cos(2x)}{4} + C`$
9. $`\dfrac{x}{8} - \dfrac{\sin(4x)}{32} + C`$
:::

## Self-check

> [!CHECK]
> - What do you do with an odd power?
> - Why doesn't that work for an even one?
> - What's the average of $`\cos^2 x`$?

## Checkpoint

Now that you can handle waves, you can use them where there are none: [CA47](/tracks/calculus/ca47-a-triangle-under-the-root).
