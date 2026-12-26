---
title: "GE41: Circles and their chords"
group: "Unit 6: Circles"
summary: All points at the same distance from one point. From that single idea comes everything in this unit.
---
## What you'll learn

- the names of the parts of a circle
- why the center lies over the middle of every chord
- how to find the center of a circle, and the length of a chord

## One distance

A **circle** is made of all points that have the same distance from one point, the **center**. That distance is the **radius**. A dog on a leash, tied to a post, can run along a circle.

```graph
alt: A circle with the center O. A radius goes from O to A. The chord B C joins two points of the circle. The chord D E goes through the center and is a diameter.
title: Radius, chord, diameter
grid: none
x: -5.6..5.6
y: -4.8..4.8
point O = (0, 0)
circle O 4
point A = (4*cos(100°), 4*sin(100°))
point B = (4*cos(215°), 4*sin(215°))
point C = (4*cos(325°), 4*sin(325°))
point D = (4*cos(165°), 4*sin(165°))
point E = (4*cos(345°), 4*sin(345°))
segment O A
segment B C
segment D E
```

- A **radius** is also a segment from the center to the circle. All of them are equally long.
- A **chord** joins two points of the circle.
- A **diameter** is a chord through the center. It's twice as long as the radius: $`d = 2r`$.

> [!PITFALL]
> The center doesn't belong to the circle. The circle is only the line around it. The surface inside is called a **disk**.

## Two radii make an isosceles triangle

This is the trick that opens almost every problem about circles. Take a chord $`AB`$ and draw the radii to its ends. $`OA = OB`$, so $`\triangle OAB`$ is isosceles, and its base angles are equal.

Now drop the altitude from $`O`$. In an isosceles triangle, it goes to the middle of the base ([GE14](/tracks/geometry/ge14-isosceles-triangles)):

```graph
alt: A circle with the center O and the chord A B. The perpendicular from O meets the chord at its midpoint M. Two radii go to A and B.
title: From the center to the middle
grid: none
x: -5.6..5.6
y: -4.8..4.8
point O = (0, 0)
circle O 4
point A = (4*cos(220°), 4*sin(220°))
point B = (4*cos(320°), 4*sin(320°))
point M = (0, 4*sin(220°))
segment A B
segment O A
segment O B
segment O M
equal A M
equal M B
equal 2 O A
equal 2 O B
angle O M B
```

> **The perpendicular from the center to a chord cuts the chord in half.** And the other way around: the perpendicular bisector of any chord goes through the center.

The second half is true because the center is equally far from both ends of the chord ([GE16](/tracks/geometry/ge16-put-it-to-use)).

## Find a lost center

You've drawn around a plate, and now you need the center. Draw two chords, and the perpendicular bisector of each. Both go through the center, so it's where they cross. That's also how archaeologists find the size of a pot from a single piece of its edge.

## How long is a chord?

*A circle has a radius of 13. A chord is 5 away from the center. How long is it?* The distance is measured along the perpendicular, so there's a right triangle: the radius is the hypotenuse, and one leg is 5.

```math
\begin{aligned}
x^2 + 5^2 &= 13^2 && \text{subtract } 5^2 \\
x^2 &= 144
\end{aligned}
```

So half the chord is 12, and the whole chord is $`2 \cdot 12 = 24`$ long.

> [!TIP]
> Half chord, distance, radius: with any two of them, Pythagoras gives you the third. Just don't forget to double or halve the chord.

The same triangle shows two more things. The closer to the center, the longer the chord, and the longest one is the diameter. And chords with the same distance from the center are equally long.

## Practice

1. The radius of a circle is 7.5. How long is its diameter?
2. A circle has a radius of 10. A chord is 6 away from the center. How long is it?
3. A chord of 30 lies in a circle with a radius of 17. How far is it from the center?
4. A chord of 16 is 6 away from the center. How long is the radius?
5. $`OA`$ and $`OB`$ are radii, and $`\angle AOB`$ is 80°. How large is $`\angle OAB`$?
6. A chord is exactly as long as the radius. How large is the angle at the center between the radii to its ends?
7. Two chords of a circle are 9 and 11 long. Which one is closer to the center?
8. A pipe with a radius of 25 cm lies level. The water in it is 50 cm wide at the top. How deep is it?
9. Can a chord be longer than the diameter?

:::solution Answers
1. 15, because $`2 \cdot 7.5 = 15`$.
2. 16. Half of it is $`\sqrt{10^2 - 6^2} = 8`$, and $`2 \cdot 8 = 16`$.
3. 8. Half the chord is 15, and $`\sqrt{17^2 - 15^2} = 8`$.
4. 10. Half the chord is 8, and $`\sqrt{8^2 + 6^2} = 10`$.
5. 50°, because the base angles are equal, and $`(180 - 80) \div 2 = 50`$.
6. 60°. All three sides are equal, so it's an equilateral triangle, and $`180 \div 3 = 60`$.
7. The one of 11. The longer the chord, the closer it is.
8. 25, in centimeters. The water is as wide as the diameter, so it reaches exactly to the center: $`50 \div 2 = 25`$.
9. No. With the radii to its ends, it makes a triangle, and a side is never longer than the two others together, which are $`2r`$.
:::

## Self-check

> [!CHECK]
> - Which triangle do you get from a chord and two radii?
> - How do you find the center of a circle that's already drawn?
> - What do you have to do before you put a chord into Pythagoras?

## Checkpoint

A chord cuts a piece out of the circle. How large is it? [GE42](/tracks/geometry/ge42-arcs-and-angles).
