---
title: "MV6: Slopes of slopes"
group: "Unit 1: Surfaces and slopes"
summary: Second derivatives in two letters, and why the order doesn't matter.
---
## What you'll learn

- how many second derivatives there are
- what each of them tells you
- why $`f_{xy}`$ and $`f_{yx}`$ are the same

## Four of them

Let $`f = x^3 y^2`$. The two first derivatives are

```math
f_x = 3x^2 y^2 \qquad f_y = 2x^3 y
```

Each of them can be differentiated for $`x`$ and for $`y`$. That makes four:

| | then for $`x`$ | then for $`y`$ |
|---|---|---|
| $`f_x = 3x^2 y^2`$ | $`f_{xx} = 6xy^2`$ | $`f_{xy} = 6x^2 y`$ |
| $`f_y = 2x^3 y`$ | $`f_{yx} = 6x^2 y`$ | $`f_{yy} = 2x^3`$ |

Read the letters at the bottom from left to right: $`f_{xy}`$ is first for $`x`$, then for $`y`$. With round letters, $`\frac{\partial^2 f}{\partial x^2}`$ is $`f_{xx}`$.

Look at the two in the middle: $`f_{xy} = f_{yx}`$. That's no accident.

> **If the second derivatives are continuous, the order doesn't matter: $`f_{xy} = f_{yx}`$.**

This is called **Clairaut's theorem**, or Schwarz's theorem. For every function made of powers, roots, sines, exponentials and logarithms, it's true wherever the derivatives exist without a gap around them.

## Why it's true

Take a small rectangle on the ground, with the sides $`h`$ and $`k`$, and look at the heights at its corners. Go along $`x`$ first, and compare how much you climb on the upper and on the lower side. Or go along $`y`$ first, and compare the right and the left side. Both times, you calculate

```math
f(x + h, y + k) - f(x + h, y) - f(x, y + k) + f(x, y)
```

It's the same four numbers with the same signs, only in another order. Divide by $`h \cdot k`$, make the rectangle tiny, and one way gives $`f_{xy}`$ and the other one $`f_{yx}`$.

## What they say

- $`f_{xx}`$ tells you how the cut along $`x`$ **bends**. Above 0, it smiles, below 0, it frowns ([CA18](/tracks/calculus/ca18-which-way-it-bends)).
- $`f_{yy}`$ says the same for the cut along $`y`$.
- $`f_{xy}`$ is the **twist**: how much the slope along $`x`$ changes when you take a step along $`y`$.

The saddle $`x^2 - y^2`$ has $`f_{xx} = 2`$ and $`f_{yy} = -2`$: a smile one way, and a frown the other way. The twist $`f_{xy}`$ is 0. For the saddle $`xy`$, both bends are 0, and the twist is 1.

## The order can save you work

*What's $`f_{xy}`$ for $`f = x^2 y + \sin(e^{x})`$?* Start with $`x`$, and you need the chain rule. Start with $`y`$, and the sine is gone at once: $`f_y = x^2`$, so $`f_{yx} = 2x`$. The other order gives the same. Choose the easier one!

It's also a test. *Is there a function with $`f_x = 2xy`$ and $`f_y = 3x^2`$?* Then $`f_{xy} = 2x`$, and $`f_{yx} = 6x`$. They're different, so **no such function exists**. You'll need this trick again in unit 4.

> [!PITFALL]
> $`f_{xx}`$ isn't $`(f_x)^2`$. The first one takes the derivative twice, the second one multiplies the slope by itself.

> [!TIP]
> `partial(x^3*y^2, x, y)` ([try it](/math#partial%28x%5E3%2Ay%5E2%2C%20x%2C%20y%29)) takes one derivative after the other. `hessian(x^3*y^2)` ([try it](/math#hessian%28x%5E3%2Ay%5E2%29)) puts all four into a square.

## Practice

Let $`f = x^3 y^2`$ in problem 1, and $`g = x^2 y^3 + 4x`$ in problems 2 to 4.

1. What's $`f_{xy}`$ at the point $`(1, 5)`$?
2. What's $`g_{xx}`$?
3. What's $`g_{yy}`$?
4. What's $`g_{xy}`$?
5. $`f = xe^y`$. What's $`f_{yx}`$?
6. $`f = x^2 + y^2`$. What's $`f_{xy}`$?
7. $`f = e^x \sin y`$. What's $`f_{xx} + f_{yy}`$?
8. $`f = x^2 y^3`$. What's $`f_{xyy}`$?
9. Is there a function with $`f_x = y`$ and $`f_y = x`$?

:::solution Answers
1. $`30`$. $`6x^2 y`$
2. $`2y^3`$
3. $`6x^2 y`$
4. $`6xy^2`$. The $`4x`$ has no $`y`$ in it, so it's gone.
5. $`e^y`$
6. $`0`$. There's no twist.
7. $`0`$. $`e^x \sin y - e^x \sin y`$
8. $`12xy`$. $`2xy^3`$, then $`6xy^2`$, then $`12xy`$.
9. Yes. Both mixed derivatives are 1, and the function is $`xy`$.
:::

## Self-check

> [!CHECK]
> - What does $`f_{xy}`$ mean, letter by letter?
> - Which of the second derivatives tell you about smiles and frowns?
> - How can you show that there's no function with two given slopes?

## Checkpoint

Two slopes at one point: that's enough to lay a whole plane against the surface. [MV7](/tracks/multivariable-calculus/mv07-a-plane-that-touches)
