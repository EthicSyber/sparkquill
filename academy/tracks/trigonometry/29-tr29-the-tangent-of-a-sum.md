---
title: "TR29: The tangent of a sum"
group: "Unit 3: Identities"
summary: Divide one formula by another, and out comes a third one. It knows how steep lines meet.
---
## What you'll learn

- the formulas for $`\tan(a + b)`$ and $`\tan(a - b)`$
- how to find the angle between two lines from their slopes

## Divide

The tangent is the sine over the cosine. So write one formula over the other. Then divide everything by $`\cos a \cos b`$, so that only tangents are left:

```math
\begin{aligned}
\tan(a + b) &= \frac{\sin a \cos b + \cos a \sin b}{\cos a \cos b - \sin a \sin b} && \text{sine over cosine} \\
&= \frac{\tan a + \tan b}{1 - \tan a \tan b} && \text{all four terms divided}
\end{aligned}
```

The tangent is odd, so for a difference, two signs change:

```math
\tan(a - b) = \frac{\tan a - \tan b}{1 + \tan a \tan b}
```

> [!NOTE]
> If $`\tan a \tan b = 1`$, the denominator of the first formula is 0. Then $`a + b`$ is a right angle, or one plus half turns, and the tangent of that doesn't exist. The formula knows it.

## An exact value

*What is $`\tan 75^\circ`$?* It's $`45^\circ + 30^\circ`$, and $`\tan 45^\circ = 1`$:

```math
\begin{aligned}
\tan 75^\circ &= \frac{1 + \frac{\sqrt{3}}{3}}{1 - \frac{\sqrt{3}}{3}} = \frac{3 + \sqrt{3}}{3 - \sqrt{3}} && \text{times 3 above and below} \\
&= \frac{(3 + \sqrt{3})^2}{9 - 3} = \frac{12 + 6\sqrt{3}}{6} = 2 + \sqrt{3} && \text{times the partner}
\end{aligned}
```

## Where two lines cross

The slope of a line is the tangent of its angle ([TR8](/tracks/trigonometry/tr08-tangent-on-the-circle)). So the formula for a difference tells you the angle between two lines, straight from their slopes $`m_1`$ and $`m_2`$. *Two lines have the slopes 3 and $`\frac{1}{2}`$. At which angle do they cross?*

```graph
alt: Two lines through the origin. The steeper one has the slope 3 and goes through (1, 3). The other one has the slope one half and goes through (2, 1). The angle between them is marked.
title: Slopes 3 and 1/2
size: equal
x: -2..4
y: -1.5..3.5
xstep: 1
ystep: 1
point O = (0, 0)
point A = (2, 1)
point B = (1, 3)
line O A
line O B
angle A O B
```

```math
\tan(a - b) = \frac{3 - \frac{1}{2}}{1 + 3 \cdot \frac{1}{2}} = \frac{\frac{5}{2}}{\frac{5}{2}} = 1
```

The tangent is 1, so the angle is exactly 45°. You'd never have guessed that from the slopes.

> [!TIP]
> If the result is negative, you've taken the lines in the other order. Leave out the minus to get the sharp angle between them.

And when do they cross at a right angle? When the denominator is 0: $`1 + m_1 m_2 = 0`$, so $`m_1 m_2 = -1`$. That's the rule you know from [AL16](/tracks/algebra/al16-parallel-and-perpendicular).

## Practice

1. What is $`\tan 15^\circ`$? Use $`45^\circ - 30^\circ`$.
2. What is $`\tan 105^\circ`$? Use $`60^\circ + 45^\circ`$.
3. $`\tan a = 2`$ and $`\tan b = 3`$. What is $`\tan(a + b)`$?
4. $`\tan a = \frac{1}{2}`$ and $`\tan b = \frac{1}{3}`$. What is $`\tan(a + b)`$?
5. $`\tan a = 5`$ and $`\tan b = 2`$. What is $`\tan(a - b)`$?
6. Write $`\tan\left(x + \frac{\pi}{4}\right)`$ with $`\tan x`$ only.
7. What is $`\frac{\tan 20^\circ + \tan 25^\circ}{1 - \tan 20^\circ \tan 25^\circ}`$?
8. Two lines have the slopes 2 and $`-3`$. How large is the sharp angle between them, in degrees?
9. Two lines have the slopes 4 and $`-\frac{1}{4}`$. How large is the angle between them, in degrees?

:::solution Answers
1. $`2 - \sqrt{3}`$
2. $`-2 - \sqrt{3}`$, because 105° is in the second quadrant.
3. $`-1`$, from $`\frac{5}{1 - 6}`$.
4. $`1`$, from $`\frac{5}{6} \div \frac{5}{6}`$. So these two sharp angles make 45° together.
5. $`\frac{3}{11}`$
6. $`\frac{\tan x + 1}{1 - \tan x}`$
7. $`1`$, because it's $`\tan 45^\circ`$.
8. $`45^\circ`$, because $`\frac{2 + 3}{1 - 6} = -1`$.
9. $`90^\circ`$, because the product of the slopes is $`-1`$.
:::

## Self-check

> [!CHECK]
> - Where does the formula for the tangent come from?
> - How do you find the angle between two lines?
> - What does a denominator of 0 mean here?

## Checkpoint

What happens when the two angles are the same? [TR30](/tracks/trigonometry/tr30-twice-the-angle).
