---
title: "AT20: Multiplying turns"
group: "Unit 2: Complex numbers"
summary: Times i means a quarter turn. That's what i really does, and why it's so useful.
---
## What you'll learn

- what multiplying by $`i`$ does in the plane
- what happens to the absolute values
- how one multiplication turns and stretches at once

## Times -1 is half a turn

Start on the number line. Multiply 3 by -1, and you get -3, on the other side of 0. You can see that as **half a turn** around 0.

Now, $`i \cdot i = -1`$. So multiplying by $`i`$ twice has to be half a turn. What does it do once? **A quarter turn.** Try it:

```math
i(4 + i) = 4i + i^2 = -1 + 4i
```

```graph
alt: The complex plane with a point z and the points iz, -z and -iz. Each is a quarter turn counterclockwise from the one before, and all lie on one circle around 0. Two sliders move z.
title: Around the circle in four steps
x: -6..6
y: -5..5
xstep: 1
ystep: 1
size: equal
slider a = 4 (-4..4 step 1)
slider b = 1 (-4..4 step 1)
circle (0, 0) sqrt(a^2 + b^2)
vector (0, 0) (a, b)
vector (0, 0) (-b, a)
point (a, b) "z"
point (-b, a) "iz"
point (-a, -b) "-z"
point (b, -a) "-iz"
```

> **Multiplying by $`i`$ turns the plane by 90° counterclockwise around 0.**

**Why?** $`i(a + bi) = -b + ai`$. So the point $`(a, b)`$ goes to $`(-b, a)`$, and that's exactly a quarter turn. What was to the right is now up, and what was up is now to the left.

That explains the circle of powers in [AT16](/tracks/algebra-2/at16-powers-of-i) as well. $`1`$, $`i`$, $`-1`$, $`-i`$ are four quarter turns, and then you're back.

## The sizes multiply

> **$`|z \cdot w| = |z| \cdot |w|`$**

*Check it with $`z = 3 + 4i`$ and $`w = 1 + 2i`$.* The product is $`3 + 6i + 4i - 8 = -5 + 10i`$. And the sizes:

```math
|3 + 4i| \cdot |1 + 2i| = 5 \cdot \sqrt{5}
```

```math
|-5 + 10i| = \sqrt{125} = 5\sqrt{5}
```

**Why is that always so?** Square both sides, and use $`|z|^2 = z \cdot \overline{z}`$. Then $`|zw|^2 = zw \cdot \overline{z} \, \overline{w}`$. Put the factors in another order, and it's $`z\overline{z} \cdot w\overline{w} = |z|^2 \cdot |w|^2`$.

## Turn and stretch at once

What does multiplying by $`1 + i`$ do? Look at where 1 goes: to $`1 + i`$. That's a turn by 45°, and a stretch by $`|1 + i| = \sqrt{2}`$. Every other point does the same.

> **Multiplying by $`w`$ turns the plane by the angle of $`w`$, and stretches it by $`|w|`$.**

The **angle** of $`w`$ is the one between the direction to the right and the arrow to $`w`$.

**Why does every point do the same?** $`(a + bi)w = a \cdot w + b \cdot iw`$. So you go $`a`$ steps along $`w`$, and $`b`$ steps along $`iw`$, which is a quarter turn further. That's the old grid of squares, only turned and with larger squares.

Twice $`1 + i`$ makes 90° and a stretch by 2. And really, $`(1 + i)^2 = 2i`$.

> [!TIP]
> Turning a picture is hard work with ordinary coordinates. With complex numbers, it's one multiplication for each point. Games, robots and radio signals use that all the time. How to get the number for any angle is a topic for trigonometry.

> [!PITFALL]
> Adding moves, and multiplying turns and stretches. After $`z + i`$, everything is 1 higher. After $`z \cdot i`$, everything is turned around 0.

## Practice

1. The point $`5 + 2i`$ is turned by 90° counterclockwise around 0. Where does it land?
2. The point $`-3 + i`$ is turned by 180° around 0. Where does it land?
3. By which number do you multiply to turn by 90° **clockwise**?
4. The point $`2 - 6i`$ is turned by 90° clockwise around 0. Where does it land?
5. $`|z| = 3`$ and $`|w| = 7`$. What is $`|zw|`$?
6. Calculate $`|(3 + 4i)(5 - 12i)|`$.
7. Calculate $`|(1 + i)^6|`$.
8. By how many degrees does multiplying by $`(1 + i)^3`$ turn the plane?
9. What does multiplying by $`-2`$ do to the plane?
10. $`|z| = 10`$ and $`|w| = 4`$. What is $`\left|\frac{z}{w}\right|`$?

:::solution Answers
1. $`-2 + 5i`$, from $`i(5 + 2i)`$.
2. $`3 - i`$. Multiply by -1.
3. $`-i`$. It's one step back on the circle.
4. $`-6 - 2i`$, from $`-i(2 - 6i)`$.
5. $`21`$
6. $`65`$, from $`5 \cdot 13`$. You don't have to multiply out.
7. $`8`$, from $`(\sqrt{2})^6`$.
8. $`135`$, three times 45°.
9. It turns everything by 180° and doubles every distance from 0.
10. $`\frac{5}{2}`$. Dividing undoes multiplying, so the sizes are divided.
:::

## Self-check

> [!CHECK]
> - Why is multiplying by $`i`$ a quarter turn?
> - What happens to the absolute values when you multiply?
> - Where does the point 1 go when you multiply by $`w`$?

## Checkpoint

One lesson is left in this unit. It goes back from the solutions to the equation: [AT21](/tracks/algebra-2/at21-zeros-in-pairs).
