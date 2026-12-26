---
title: "GE38: Sine, cosine and tangent"
group: "Unit 5: Right triangles"
summary: For every angle, somebody has already measured the ratios of the sides. They have names.
---
## What you'll learn

- what sine, cosine and tangent are
- how to read them off a triangle
- why they only depend on the angle

## One angle fixes everything

Take all right triangles with an angle of 40°. By AA, they're similar. So the ratio of any two sides is the same in **all** of them, whether it's drawn on a stamp or laid out in a desert.

There are three sides, seen from the angle $`A`$:

- the **hypotenuse**, opposite the right angle
- the **opposite** leg, on the other side of the triangle
- the **adjacent** leg, which touches the angle

```graph
alt: A right triangle with the right angle at C. Seen from the angle at A, the leg B C is the opposite one, the leg A C is the adjacent one, and A B is the hypotenuse.
title: Seen from A
grid: none
x: -1..7.4
y: -0.9..5
point A = (0, 0)
point C = (6, 0)
point B = (6, 4)
polygon A B C
angle A C B
angle C A B
text (3, -0.5) "adjacent"
text (6.7, 2.2) "opp."
text (1.9, 2.5) "hypotenuse"
```

Three ratios have names:

| Name | Ratio |
|---|---|
| **sine** | $`\sin A = \frac{\text{opposite}}{\text{hypotenuse}}`$ |
| **cosine** | $`\cos A = \frac{\text{adjacent}}{\text{hypotenuse}}`$ |
| **tangent** | $`\tan A = \frac{\text{opposite}}{\text{adjacent}}`$ |

Many people remember **SOH-CAH-TOA**: sine is opposite over hypotenuse, cosine is adjacent over hypotenuse, tangent is opposite over adjacent.

> [!PITFALL]
> "Opposite" and "adjacent" depend on **which angle** you look from. Seen from $`B`$, they trade places. The hypotenuse is always the same one.

## Read them off

*A right triangle has the legs 5 and 12 and the hypotenuse 13. $`A`$ is the angle opposite the leg of 5.*

```math
\sin A = \frac{5}{13} \qquad \cos A = \frac{12}{13} \qquad \tan A = \frac{5}{12}
```

Seen from the other sharp angle, $`B`$, the 12 is opposite. So $`\sin B = \frac{12}{13}`$, and that's $`\cos A`$. The two angles make 90° together:

> **The sine of an angle is the cosine of what's missing from 90°.** $`\sin A = \cos(90^\circ - A)`$

That's where the name comes from: co-sine, the sine of the complement.

## Watch them change

The hypotenuse here is always 1. Then the opposite leg **is** the sine, and the adjacent leg **is** the cosine:

```graph
alt: A right triangle with a hypotenuse of 1. A slider changes the angle at A from 5 to 85 degrees. The larger the angle, the longer the upright leg and the shorter the level one.
grid: none
x: -0.2..1.2
y: -0.15..1.1
slider w = 40 (5..85 step 5)
point A = (0, 0)
point C = (cos(w°), 0)
point B = (cos(w°), sin(w°))
polygon A B C
show "Angle A" = w
show "sin A" = sin(w°)
show "cos A" = cos(w°)
show "tan A" = tan(w°)
```

A leg is always shorter than the hypotenuse. So sine and cosine of a sharp angle lie between 0 and 1. The tangent can be as large as you like: near 90°, the opposite leg is long and the adjacent one tiny.

And because of Pythagoras, with the hypotenuse 1:

```math
(\sin A)^2 + (\cos A)^2 = 1
```

## The ones you know by heart

You found the sides of two special triangles in [GE37](/tracks/geometry/ge37-two-special-triangles). Read off their ratios:

| Angle | sin | cos | tan |
|---|---|---|---|
| 30° | $`\frac{1}{2}`$ | $`\frac{\sqrt{3}}{2}`$ | $`\frac{\sqrt{3}}{3}`$ |
| 45° | $`\frac{\sqrt{2}}{2}`$ | $`\frac{\sqrt{2}}{2}`$ | $`1`$ |
| 60° | $`\frac{\sqrt{3}}{2}`$ | $`\frac{1}{2}`$ | $`\sqrt{3}`$ |

For all others there's a calculator. The [math page](/math) does it, too: type `sin(40°)`.

> [!TIP]
> A calculator must be set to **degrees** (DEG). Test it with $`\sin 30^\circ`$. If it doesn't say 0.5, it's set to another unit.

The tangent is an old friend: it's the **slope** of the hypotenuse, up over right ([AL12](/tracks/algebra/al12-slope)). A line with the slope 1 rises at 45°.

## Practice

A right triangle has the legs 8 and 15 and the hypotenuse 17. $`A`$ is the angle opposite the 8, and $`B`$ the one opposite the 15.

1. Find $`\sin A`$.
2. Find $`\cos A`$.
3. Find $`\tan A`$.
4. Find $`\tan B`$.
5. Which angle has the same sine as the cosine of 25°?
6. The legs of a right triangle are 9 and 12. Find the sine of its smallest angle.
7. $`\cos A = \frac{3}{5}`$. Find $`\sin A`$.
8. $`\tan A = \frac{7}{24}`$. Find $`\cos A`$.
9. Can $`\sin A`$ be 1.2? Can $`\tan A`$?

:::solution Answers
1. $`\frac{8}{17}`$
2. $`\frac{15}{17}`$
3. $`\frac{8}{15}`$
4. $`\frac{15}{8}`$
5. 65°, because $`90 - 25 = 65`$.
6. $`\frac{3}{5}`$. The hypotenuse is 15, and the smallest angle lies opposite the 9.
7. $`\frac{4}{5}`$. With an adjacent leg of 3 and a hypotenuse of 5, the opposite leg is 4.
8. $`\frac{24}{25}`$, because the hypotenuse is $`\sqrt{7^2 + 24^2} = 25`$.
9. The sine can't, because a leg is never longer than the hypotenuse. The tangent can: legs of 6 and 5 do it.
:::

## Self-check

> [!CHECK]
> - Why does $`\sin 40^\circ`$ not depend on the size of the triangle?
> - Which two sides does the tangent compare?
> - What's $`\sin 30^\circ`$, and why?

## Checkpoint

One side and one angle are now enough for a whole right triangle: [GE39](/tracks/geometry/ge39-find-a-side).
