---
title: "CA44: The product rule, backwards"
group: "Unit 4: More ways to integrate"
summary: Integration by parts trades a hard integral for an easier one.
---
## What you'll learn

- where integration by parts comes from
- which factor gets the derivative
- how to integrate the logarithm

## A trade

The product rule ([CA4](/tracks/calculus/ca04-two-factors)) says $`(f \cdot g)' = f' g + f g'`$. Integrate both sides. On the left, the integral undoes the derivative, and $`f \cdot g`$ is left. Move one part to the other side:

```math
\int f \cdot g' \, dx = f \cdot g - \int f' \cdot g \, dx
```

This is **integration by parts**. It doesn't solve the integral. It *trades* it for another one, in which $`f`$ has turned into its derivative and $`g'`$ into its antiderivative. If the new one is easier, you've won.

*What's $`\int x \cos x \, dx`$?* Take $`f = x`$ and $`g' = \cos x`$. Then $`f' = 1`$ and $`g = \sin x`$, and the annoying $`x`$ disappears:

```math
\int x \cos x \, dx = x \sin x - \int 1 \cdot \sin x \, dx = x \sin x + \cos x + C
```

Check it with the product rule: the slope of $`x \sin x + \cos x`$ is $`\sin x + x \cos x - \sin x`$. It works.

You can even see the trade. In the picture, the curve cuts a rectangle in two. The area below it is $`\int f \, dg`$, the area to its left is $`\int g \, df`$, and together they're the whole rectangle, $`f \cdot g`$.

```graph
alt: A rectangle from (0, 0) to (2, 4), cut in two by the curve y = x squared. The colored part below the curve is one integral, the part to the left of the curve is the other one.
title: Two integrals make one rectangle
x: -0.4..2.8
y: -0.5..4.8
xstep: 1
ystep: 1
y = x^2 for 0..2
area x^2 for 0..2
polygon (0, 0) (2, 0) (2, 4) (0, 4)
text (1.5, 0.7) "f dg"
text (0.6, 2.7) "g df"
```

## Who is f?

Swap the roles in the example: $`f = \cos x`$ and $`g' = x`$. Then $`g = \frac{x^2}{2}`$, and the new integral has an $`x^2`$ in it. That's worse than before.

Two questions decide. Does $`f`$ get **simpler** when you take its derivative? And can you **integrate** $`g'`$? Go down this list, and let the first one you find be $`f`$:

| Order | Kind | Example |
|---|---|---|
| 1 | logarithms | $`\ln x`$ |
| 2 | inverse functions | $`\arctan x`$ |
| 3 | powers of x | $`x^2`$ |
| 4 | waves and exponentials | $`\sin x`$, $`e^x`$ |

So for $`\int x e^x \, dx`$, the power is $`f`$:

```math
\int x e^x \, dx = x e^x - \int e^x \, dx = x e^x - e^x + C
```

## Only one factor

*What's $`\int \ln x \, dx`$?* There's no product. But you can always multiply by 1. Take $`f = \ln x`$ and $`g' = 1`$, so $`f' = \frac{1}{x}`$ and $`g = x`$:

```math
\int \ln x \, dx = x \ln x - \int \frac{1}{x} \cdot x \, dx = x \ln x - x + C
```

The same trick works for the inverse functions. For $`\arctan x`$ it leaves $`\int \frac{x}{1 + x^2} \, dx`$, and that's a substitution ([CA38](/tracks/calculus/ca38-gears-in-reverse)):

```math
\int \arctan x \, dx = x \arctan x - \int \frac{x}{1 + x^2} \, dx = x \arctan x - \frac{\ln(1 + x^2)}{2} + C
```

## With limits

The product gets its limits as well:

```math
\int_0^1 x e^x \, dx = \left[x e^x\right]_0^1 - \int_0^1 e^x \, dx = e - (e - 1) = 1
```

> [!PITFALL]
> There's a minus in front of the new integral. If that integral has a minus of its own, you get a plus. Put brackets around it until you're sure.

> [!TIP]
> [`byparts(x*cos(x), x)`](/math#byparts%28x%2Acos%28x%29%2C%20x%29) shows each step. The second value is your $`f`$, so you can also try a bad choice: [`byparts(x*e^x, e^x)`](/math#byparts%28x%2Ae%5Ex%2C%20e%5Ex%29).

## Practice

1. $`\int x \sin x \, dx`$
2. $`\int 4x e^x \, dx`$
3. $`\int x \ln x \, dx`$
4. $`\int x e^{3x} \, dx`$
5. $`\int \dfrac{\ln x}{x^2} \, dx`$
6. $`\int_0^{\pi/2} x \cos x \, dx`$
7. $`\int_1^e x^2 \ln x \, dx`$
8. $`\int \arcsin x \, dx`$
9. For $`\int x^3 \ln x \, dx`$, which factor should be $`f`$?

:::solution Answers
1. $`\sin x - x \cos x + C`$
2. $`4x e^x - 4e^x + C`$
3. $`\dfrac{x^2 \ln x}{2} - \dfrac{x^2}{4} + C`$
4. $`\dfrac{x e^{3x}}{3} - \dfrac{e^{3x}}{9} + C`$
5. $`-\dfrac{\ln x}{x} - \dfrac{1}{x} + C`$
6. $`\dfrac{\pi}{2} - 1`$
7. $`\dfrac{2e^3 + 1}{9}`$
8. $`x \arcsin x + \sqrt{1 - x^2} + C`$
9. The logarithm. Its derivative is a power, and then only powers are left.
:::

## Self-check

> [!CHECK]
> - Which rule for derivatives is behind integration by parts?
> - What makes a good $`f`$?
> - How do you integrate a single logarithm?

## Checkpoint

Sometimes one trade isn't enough: [CA45](/tracks/calculus/ca45-again-and-again).
