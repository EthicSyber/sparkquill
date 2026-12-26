---
title: "GE69: Turns"
group: "Unit 8: Coordinates and moving shapes"
summary: One point stays, and everything else goes around it by the same angle.
---
## What you'll learn

- what a rotation needs: a center, an angle and a direction
- the rules for 90° and 180°
- how to find the center of a turn

## Around a point

Put a needle through a sheet of paper and turn it. The point under the needle stays. Every other point runs along a circle around it, and all of them by the same angle. That's a **rotation**.

> **A rotation needs a center, an angle and a direction.** In math, a turn is **counterclockwise** unless somebody says otherwise.

```graph
alt: A triangle and its image, turned around the origin. A slider changes the angle. A dashed segment leads from the origin to a corner and to its image.
size: equal
x: -6..6
y: -5..6
xstep: 1
ystep: 1
slider w = 90 (0..360 step 15)
point O = (0, 0)
point A = (2, 1)
point B = (5, 1)
point C = (5, 3)
polygon A B C
polygon (2*cos(w°) - sin(w°), 2*sin(w°) + cos(w°)) (5*cos(w°) - sin(w°), 5*sin(w°) + cos(w°)) (5*cos(w°) - 3*sin(w°), 5*sin(w°) + 3*cos(w°))
dashed segment O C
dashed segment O (5*cos(w°) - 3*sin(w°), 5*sin(w°) + 3*cos(w°))
```

A turn keeps lengths and angles. The triangle from the center to two points and the one to their images are congruent by SAS: the radii are the same, and so is the angle between them.

## Turning by 90°

You've already done it, in [GE63](/tracks/geometry/ge63-slope): what goes to the right then goes up, and what goes up then goes to the left. So $`(3, 1)`$ goes to $`(-1, 3)`$.

| Turn around the origin | $`(x, y)`$ goes to |
|---|---|
| 90° counterclockwise | $`(-y, x)`$ |
| 180° | $`(-x, -y)`$ |
| 90° clockwise, or 270° counterclockwise | $`(y, -x)`$ |

> [!PITFALL]
> Two things happen with 90°: the numbers change places **and** one sign changes. If you only do one of them, it's a reflection. Always check with a sketch in which quarter the image has to be.

## Another center

*Turn $`(4, 1)`$ by 90° counterclockwise around $`(1, 1)`$.* Look from the center: the point is 3 to the right and 0 up. After the turn, it's 0 to the right and 3 up from there. So it lands on $`(1, 4)`$.

> [!TIP]
> Three steps always work: move the center to the origin, turn, and move back.

## Find the center

You see a shape and its turned image. Where was the needle? The center is equally far from $`A`$ and $`A'`$, so it's on the perpendicular bisector of $`AA'`$. It's also on the one of $`BB'`$. Draw both, and they cross at the center.

## Practice

1. The point $`(5, 2)`$ is turned by 90° counterclockwise around the origin. Where does it land?
2. The point $`(-3, 4)`$ is turned by 180° around the origin. Where does it land?
3. The point $`(1, -6)`$ is turned by 90° clockwise around the origin. Where does it land?
4. The point $`(0, 7)`$ is turned by 270° counterclockwise around the origin. Where does it land?
5. The point $`(6, 3)`$ is turned by 90° counterclockwise around $`(2, 1)`$. Where does it land?
6. By how many degrees does the hour hand of a clock turn in 5 hours?
7. A wheel was turned by 110° counterclockwise. By how many degrees do you have to go on in the same direction until it stands as before?
8. A point is 9 away from the center and is turned by 40°. How far away is it then?
9. A line has the slope 2 and is turned by 90°. What's its slope now?

:::solution Answers
1. $`(-2, 5)`$. The numbers change places, and the new first one changes its sign.
2. $`(3, -4)`$. Both signs change.
3. $`(-6, -1)`$. The rule is $`(y, -x)`$.
4. $`(7, 0)`$. It's the same as 90° clockwise.
5. $`(0, 5)`$. From the center, it's 4 to the right and 2 up. After the turn, it's 2 to the left and 4 up.
6. 150°, because each hour is 30°, and $`5 \cdot 30 = 150`$.
7. 250°, because $`360 - 110 = 250`$.
8. 9. It stays on its circle.
9. $`-\frac{1}{2}`$, because the lines are perpendicular.
:::

## Self-check

> [!CHECK]
> - Which three things describe a rotation?
> - What happens to the two numbers when you turn by 90°?
> - How do you find the center from two points and their images?

## Checkpoint

Slide, mirror, turn. What happens when you do one after the other? [GE70](/tracks/geometry/ge70-one-move-after-another).
