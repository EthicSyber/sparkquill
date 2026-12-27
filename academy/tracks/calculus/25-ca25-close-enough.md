---
title: "CA25: Close enough"
group: "Unit 2: What derivatives are good for"
summary: Near a point, a curve is almost its tangent. So hard numbers become easy ones.
---
## What you'll learn

- how to estimate a value with a tangent
- how good the estimate is
- how small errors grow

## The root of 4.1

You know $`\sqrt{4} = 2`$. What's $`\sqrt{4.1}`$? The number under the root grew by 0.1. The curve $`y = \sqrt{x}`$ has the slope $`\frac{1}{2\sqrt{4}} = \frac{1}{4}`$ at 4. So the root grows by about a quarter of 0.1:

```math
\sqrt{4.1} \approx 2 + \frac{1}{4} \cdot 0.1 = 2.025
```

A calculator says 2.024846. You're off by less than 0.0002, and you did it in your head.

## The tangent as a stand-in

Zoom in on a smooth curve, and it looks more and more like a line. That line is the tangent. So near $`a`$:

```math
f(x) \approx f(a) + f'(a) \cdot (x - a)
```

Value at the easy place, plus slope times step. That's the **linear approximation**.

```graph
alt: The curve y = square root of x and its dashed tangent at (4, 2). A slider moves a place x between 0.5 and 9. The value of the curve and the value of the tangent there are shown; close to 4 they are nearly the same, and the tangent is always a bit higher.
title: How long is the tangent good enough?
x: 0..10
y: 0..4
xstep: 1
ystep: 1
slider b = 6 (0.5..9 step 0.1)
y = sqrt(x)
dashed line (4, 2) (8, 3)
point (4, 2)
point (b, sqrt(b))
point (b, 2 + (b - 4)/4)
show "curve" = sqrt(b)
show "tangent" = 2 + (b - 4)/4
```

The tangent lies **above** the curve, because the root bends downward. So the estimate is a little too large. For a curve that bends upward, it's a little too small ([CA18](/tracks/calculus/ca18-which-way-it-bends)).

## Five you'll meet again

For $`x`$ close to 0:

| Function | About |
|---|---|
| $`\sin x`$ | $`x`$ |
| $`e^x`$ | $`1 + x`$ |
| $`\ln(1 + x)`$ | $`x`$ |
| $`\sqrt{1 + x}`$ | $`1 + \frac{x}{2}`$ |
| $`(1 + x)^n`$ | $`1 + nx`$ |

So $`1.003^{20}`$ is about $`1 + 20 \cdot 0.003 = 1.06`$. And 3% interest for one year is about the same as a growth rate of 0.03, because $`\ln 1.03 \approx 0.03`$.

## How errors grow

You measure the side of a cube: 10 cm, and you may be off by 0.1 cm. How far off is the volume? $`V = s^3`$ has the slope $`3s^2 = 300`$ at 10. So the volume may be off by about $`300 \cdot 0.1 = 30`$ cm³.

In percent, the rule is even simpler. The side is off by 1%, and the volume by 3%, because 30 is 3% of 1000. A power $`s^n`$ multiplies the percentage by $`n`$.

> [!PITFALL]
> "Near" means near. The same tangent at 4 says that $`\sqrt{16}`$ is 5. Choose the easy place as close as you can.

> [!TIP]
> [`linearize(sqrt(x), 4, 4.1)`](/math#linearize%28sqrt%28x%29%2C%204%2C%204.1%29) gives the tangent, the estimate and how far off it is.

## Practice

Estimate with a tangent in problems 1 to 6.

1. $`\sqrt{9.3}`$
2. $`\sqrt[3]{8.3}`$
3. $`\sin 0.05`$
4. $`1.002^{50}`$
5. $`\ln 1.04`$
6. $`\dfrac{1}{1.98}`$
7. Is the estimate for $`\sqrt{9.3}`$ a bit too large or a bit too small?
8. The radius of a circle is 20 cm, and it may be off by 0.1 cm. By how much may the area be off, in cm²?
9. The side of a square is off by 2%. By how many percent is the area off?

:::solution Answers
1. $`3.05`$
2. $`2.025`$
3. $`0.05`$
4. $`1.1`$
5. $`0.04`$
6. $`0.505`$
7. Too large, because the root bends downward.
8. $`4\pi`$, because $`2\pi \cdot 20 \cdot 0.1 = 4\pi`$. That's about 12.6.
9. $`4`$
:::

## Self-check

> [!CHECK]
> - What replaces the curve near a point?
> - How do you know whether the estimate is too large?
> - Why does an error of 1% in the side become 3% in the volume?

## Checkpoint

Use a tangent again and again, and you can solve almost any equation: [CA26](/tracks/calculus/ca26-newtons-shortcut).
