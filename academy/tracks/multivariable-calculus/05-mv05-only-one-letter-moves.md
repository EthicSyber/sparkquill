---
title: "MV5: Only one letter moves"
group: "Unit 1: Surfaces and slopes"
summary: A partial derivative is a normal derivative, while the other letter waits.
---
## What you'll learn

- what a partial derivative tells you
- how to find one with the rules you know
- how to write it

## East or north?

You're standing on a mountain. How steep is it? That's no question with one answer. Toward the east, it may go up, and toward the north, down.

So ask an easier question: **how steep is it, if you walk exactly along the x-axis?** While you do that, $`y`$ stays the same. It's just a number. And with one letter left, you know everything already ([CA0](/tracks/calculus/ca00-two-questions)).

> **The partial derivative with respect to $`x`$ is the derivative for $`x`$, while all the other letters are treated as numbers.**

```graph
alt: The hill z = 4 - x² - y² with the point above (1, 0.5). Two lines touch the hill there: one runs parallel to the x-axis, the other one parallel to the y-axis.
slider a = 35 (0..360 step 5)
view: a, 25, 0.6
x: -2.8..2.8
y: -1.9..3.1
surface 4 - x^2 - y^2 for x in -1.5..1.6, y in -1.5..1.6
axes 2.4, 2.4, 5
point P = (1, 0.5, 2.75)
segment (0.4, 0.5, 3.95) (1.6, 0.5, 1.55)
segment (1, -0.2, 3.45) (1, 1.2, 2.05)
text (1.75, 0.5, 1.25) "only x"
text (1, 1.5, 1.75) "only y"
```

Both lines touch the hill at the same point, each one in its own cut ([MV2](/tracks/multivariable-calculus/mv02-slice-it)). Two cuts, two slopes.

## How to find it

Take $`f(x, y) = x^2 y^3`$.

**Only $`x`$ moves.** $`y^3`$ is a number that stands there and waits, like the 5 in $`5x^2`$:

```math
\frac{\partial f}{\partial x} = 2x \cdot y^3
```

**Only $`y`$ moves.** Now $`x^2`$ is the number:

```math
\frac{\partial f}{\partial y} = x^2 \cdot 3y^2
```

The round $`\partial`$ is read "partial" or "del". It says: there are other letters, and they stay put. There's a shorter way to write the same thing: $`f_x`$ and $`f_y`$, with the letter that moves at the bottom.

## All the old rules work

| $`f(x, y)`$ | $`f_x`$ | $`f_y`$ | What to look at |
|---|---|---|---|
| $`5x - 3y`$ | $`5`$ | $`-3`$ | a term without the letter becomes 0 |
| $`x^2 + xy`$ | $`2x + y`$ | $`x`$ | term by term |
| $`e^{xy}`$ | $`ye^{xy}`$ | $`xe^{xy}`$ | chain rule: the inside is $`xy`$ |
| $`\sin(2x + 3y)`$ | $`2\cos(2x + 3y)`$ | $`3\cos(2x + 3y)`$ | chain rule again |
| $`\frac{x}{y}`$ | $`\frac{1}{y}`$ | $`-\frac{x}{y^2}`$ | $`x \cdot y^{-1}`$ |

> [!PITFALL]
> In $`x^2 + y^3`$, the $`y^3`$ is a number that's **added**, so for $`x`$ it disappears. In $`x^2 y^3`$, it's a **factor**, so it stays. That's the same as with $`x^2 + 5`$ and $`5x^2`$.

## What the number says

The volume of a can is $`V(r, h) = \pi r^2 h`$. For a can with the radius 3 cm and the height 10 cm:

```math
\begin{aligned}
V_r &= 2\pi r h = 60\pi \approx 188.5 \\
V_h &= \pi r^2 = 9\pi \approx 28.3
\end{aligned}
```

If the can gets a little wider, each centimeter more brings about 188 cm³. If it gets taller, it's only about 28 cm³. So the radius matters a lot more here. That's what partial derivatives are good for: **they tell you which screw to turn.**

With three or more letters, nothing new happens. For $`f = xyz^2`$, you get $`f_z = 2xyz`$. Two letters wait instead of one.

> [!TIP]
> `partial(x^2*y^3, x)` ([try it](/math#partial%28x%5E2%2Ay%5E3%2C%20x%29)) shows every step, and `partial(e^(x*y), y)` ([try it](/math#partial%28e%5E%28x%2Ay%29%2C%20y%29)) uses the chain rule.

## Practice

1. $`f = x^3 y^2`$. What's $`f_x`$?
2. $`f = x^3 y^2`$. What's $`f_y`$?
3. $`f = 5x - 3y + xy`$. What's $`f_x`$?
4. $`f = xe^y`$. What's $`f_y`$?
5. $`f = \sin(4x - y)`$. What's $`f_x`$?
6. $`f = \ln(x^2 + y^2)`$. What's $`f_y`$?
7. $`f = x^2 + xy`$. How large is $`f_x`$ at the point $`(1, 2)`$?
8. A rectangle is $`x`$ cm long and $`y`$ cm wide. How fast does its area grow with $`x`$, if $`y = 7`$? Write cm² per cm.
9. $`f = xy^2 z^3`$. What's $`f_z`$?

:::solution Answers
1. $`3x^2 y^2`$
2. $`2x^3 y`$
3. $`5 + y`$
4. $`xe^y`$. The $`x`$ is only a factor.
5. $`4\cos(4x - y)`$
6. $`\frac{2y}{x^2 + y^2}`$. Chain rule: the inside has the derivative $`2y`$.
7. $`4`$. $`2x + y`$
8. $`7`$. Each centimeter more is one more strip with 7 cm².
9. $`3xy^2 z^2`$
:::

## Self-check

> [!CHECK]
> - What do you do with $`y`$ while you look for $`f_x`$?
> - Which lines touch the surface in the picture, and where do they run?
> - When does a letter that waits disappear, and when does it stay?

## Checkpoint

$`f_x`$ is a function of $`x`$ and $`y`$, too. So you can take its derivatives again, and there's a surprise in store: [MV6](/tracks/multivariable-calculus/mv06-slopes-of-slopes).
