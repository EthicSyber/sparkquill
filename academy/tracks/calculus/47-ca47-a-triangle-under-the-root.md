---
title: "CA47: A triangle under the root"
group: "Unit 4: More ways to integrate"
summary: A root of squares is a side of a right triangle. Use the angle.
---
## What you'll learn

- how to get rid of a root with a sine or a tangent
- how a small triangle takes you back to x
- the area of an ellipse

## The root is a side

*What's $`\int \sqrt{4 - x^2} \, dx`$?* There's no inside whose slope is there. But $`\sqrt{4 - x^2}`$ is what Pythagoras gives you for the third side of a right triangle, with 2 as the longest side and $`x`$ as another one:

```graph
alt: A right triangle. The longest side is 2, the upright side is x, and the side on the ground is the root of 4 minus x squared. The angle w is between the ground and the longest side.
title: The sides belong to one angle
grid: none
x: -0.6..2.9
y: -0.5..1.6
point A = (0, 0)
point B = (1.6, 0)
point C = (1.6, 1.2)
polygon A B C
angle A B C
angle B A C "w"
text (0.75, 0.78) "2"
text (1.8, 0.6) "x"
text (0.85, -0.25) "√(4 − x²)"
```

Describe all sides with the angle $`w`$ instead: $`x = 2\sin w`$, and the root is $`2\cos w`$. So put a sine in for $`x`$. This is called **trigonometric substitution**:

```math
x = 2\sin w \qquad dx = 2\cos w \, dw \qquad \sqrt{4 - x^2} = 2\cos w
```

The root is gone, and a square of a cosine is left. That's [CA46](/tracks/calculus/ca46-powers-of-waves):

```math
\int \sqrt{4 - x^2} \, dx = \int 4\cos^2 w \, dw = 2w + 2\sin w \cos w + C
```

Now go back to $`x`$. The triangle knows everything: $`\sin w = \frac{x}{2}`$, $`\cos w = \frac{\sqrt{4 - x^2}}{2}`$, and $`w = \arcsin \frac{x}{2}`$.

```math
\int \sqrt{4 - x^2} \, dx = 2\arcsin\frac{x}{2} + \frac{x\sqrt{4 - x^2}}{2} + C
```

Test it: from 0 to 2, that's $`2 \cdot \frac{\pi}{2} = \pi`$, a quarter of a circle with the radius 2.

## Three triangles

| Under the root | Put in | The root becomes |
|---|---|---|
| $`a^2 - x^2`$ | $`x = a\sin w`$ | $`a\cos w`$ |
| $`a^2 + x^2`$ | $`x = a\tan w`$ | $`\frac{a}{\cos w}`$ |
| $`x^2 - a^2`$ | $`x = \frac{a}{\cos w}`$ | $`a\tan w`$ |

*An example for the second line: $`\int \frac{1}{x^2 \sqrt{x^2 + 4}} \, dx`$.* With $`x = 2\tan w`$ and $`dx = \frac{2}{\cos^2 w} \, dw`$, nearly everything cancels:

```math
\int \frac{1}{x^2 \sqrt{x^2 + 4}} \, dx = \int \frac{\cos w}{4\sin^2 w} \, dw = -\frac{1}{4\sin w} + C = -\frac{\sqrt{x^2 + 4}}{4x} + C
```

In this triangle, $`x`$ and 2 are the short sides, so $`\sin w = \frac{x}{\sqrt{x^2 + 4}}`$.

If there's an $`x`$ without a square, complete the square first ([AL59](/tracks/algebra/al59-complete-the-square)): $`6x - x^2 = 9 - (x - 3)^2`$. Then $`x - 3`$ takes the place of $`x`$.

## The area of an ellipse

The upper half of the ellipse $`\frac{x^2}{a^2} + \frac{y^2}{b^2} = 1`$ is $`y = \frac{b}{a}\sqrt{a^2 - x^2}`$. That's a circle, squashed by the factor $`\frac{b}{a}`$. So the area is $`\frac{b}{a} \cdot \pi a^2`$, and:

> **An ellipse with the half axes $`a`$ and $`b`$ has the area $`\pi a b`$.**

> [!PITFALL]
> Look for the easy way first. $`\int x\sqrt{4 - x^2} \, dx`$ needs no triangle at all: the $`x`$ in front is the slope of the inside, up to a number. The substitution $`u = 4 - x^2`$ does it in one line.

> [!TIP]
> [`integrate(1/(x^2*sqrt(x^2 + 4)))`](/math#integrate%281%2F%28x%5E2%2Asqrt%28x%5E2%20%2B%204%29%29%29) tells you which triangle it uses and how it gets back.

## Practice

1. $`\int_0^3 \sqrt{9 - x^2} \, dx`$
2. $`\int \dfrac{1}{\sqrt{25 - x^2}} \, dx`$
3. $`\int x\sqrt{9 - x^2} \, dx`$
4. $`\int \dfrac{1}{(x^2 + 1)^{3/2}} \, dx`$
5. $`\int \dfrac{x^2}{\sqrt{1 - x^2}} \, dx`$
6. $`\int \dfrac{1}{x^2 \sqrt{9 - x^2}} \, dx`$
7. What do you put in for $`x`$ when you see $`\sqrt{x^2 - 16}`$?
8. What's the area of the ellipse $`\dfrac{x^2}{25} + \dfrac{y^2}{9} = 1`$?

:::solution Answers
1. $`\dfrac{9\pi}{4}`$
2. $`\arcsin\dfrac{x}{5} + C`$
3. $`-\dfrac{(9 - x^2)^{3/2}}{3} + C`$, without a triangle.
4. $`\dfrac{x}{\sqrt{x^2 + 1}} + C`$
5. $`\dfrac{\arcsin x}{2} - \dfrac{x\sqrt{1 - x^2}}{2} + C`$
6. $`-\dfrac{\sqrt{9 - x^2}}{9x} + C`$
7. $`\dfrac{4}{\cos w}`$
8. $`15\pi`$
:::

## Self-check

> [!CHECK]
> - Which substitution removes $`\sqrt{a^2 + x^2}`$?
> - How do you get from $`w`$ back to $`x`$?
> - When don't you need a triangle?

## Checkpoint

Roots are done. Fractions are next: [CA48](/tracks/calculus/ca48-taken-apart).
