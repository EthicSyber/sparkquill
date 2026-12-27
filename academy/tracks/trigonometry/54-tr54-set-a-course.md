---
title: "TR54: Set a course"
group: "Unit 5: Triangles without a right angle"
summary: Directions are angles, too, and a compass counts them in its own way.
---
## What you'll learn

- how to read a bearing
- how to find the angle in the triangle from two bearings
- how to get back home

## A compass counts differently

A **bearing** is a direction as an angle. It starts at **north** and goes **clockwise**, always with three digits:

| Bearing | Direction |
|---|---|
| 000° | north |
| 090° | east |
| 180° | south |
| 270° | west |
| 045° | northeast |

> [!PITFALL]
> On the unit circle, angles start at the right and turn the other way. A bearing of 030° is close to north. As an angle on the circle, it's $`90^\circ - 30^\circ = 60^\circ`$.

To go **back**, turn around: half a turn, so 180° more or less. The way back from a bearing of 070° has the bearing 250°.

## Two legs of a trip

*A ship sails 12 km on a bearing of 050°, and then 9 km on a bearing of 110°. How far is it from the harbor, and in which direction?*

```graph
alt: The harbor H, a turning point P and the ship S. From H, the ship goes 12 kilometers to P on a bearing of 50 degrees, then 9 kilometers to S on a bearing of 110 degrees. A dashed segment leads from H to S. At H and at P, a dashed line points north.
title: Two legs, two bearings
size: equal
grid: none
x: -2..20
y: -2..13.5
point H = (0, 0)
point P = (12*sin(50°), 12*cos(50°))
point S = (12*sin(50°) + 9*sin(110°), 12*cos(50°) + 9*cos(110°))
segment H P "12"
segment P S "9"
dashed segment H S
dashed segment H (0, 6)
dashed segment P (12*sin(50°), 13)
angle P H (0, 6) "50°"
angle S P (12*sin(50°), 13) "110°"
text (0.7, 6.4) "N"
text (9.9, 13) "N"
```

You need the angle **in** the triangle, at $`P`$. The ship turns by $`110^\circ - 50^\circ = 60^\circ`$ there. Without the turn, it would go straight on, and that's 180°. So the angle at $`P`$ is $`180^\circ - 60^\circ = 120^\circ`$.

> **The angle at a turning point is 180° minus the turn.**

Two sides and the angle between them, so it's the law of cosines, with $`d`$ for the distance:

```math
\begin{aligned}
d^2 &= 12^2 + 9^2 - 2 \cdot 12 \cdot 9 \cdot \cos 120^\circ \\
d^2 &= 333 \\
d &\approx 18.25
\end{aligned}
```

For the direction, you need the angle $`H`$ at the harbor. It's across from the 9 km:

```math
\begin{aligned}
\sin H &= \frac{9\sin 120^\circ}{18.25} \\
H &\approx 25.3^\circ
\end{aligned}
```

The first leg went out at 50°, and the ship is 25.3° further to the right. So its bearing from the harbor is about 075°, and the bearing for the way home is about 255°.

## Find a place from two others

*A coast runs from west to east. Two stations are 20 km apart on it. The western one sees a fire on a bearing of 040°, the eastern one on a bearing of 330°. How far is the fire from the western station?*

The coast has the bearing 090° from the western station, so its angle in the triangle is $`90^\circ - 40^\circ = 50^\circ`$. From the eastern one, west is 270°, so the angle there is $`330^\circ - 270^\circ = 60^\circ`$. At the fire, 70° are left:

```math
\frac{20\sin 60^\circ}{\sin 70^\circ} \approx 18.43
```

It's 18.43 km away. This is how ships found their place before there were satellites: two bearings are enough.

## Practice

Give bearings in degrees, and round lengths to two decimals.

1. Which bearing is southeast?
2. What is the bearing for the way back from a bearing of 125°?
3. What is the bearing for the way back from a bearing of 310°?
4. A ship on a bearing of 040° changes to 100°. How large is the angle in the triangle at the turning point?
5. A ship sails 8 km on a bearing of 040°, and then 5 km on a bearing of 100°. How far is it from the start, in kilometers?
6. A plane flies 300 km on a bearing of 010°, and then 400 km on a bearing of 100°. How far is it from the start, in kilometers?
7. Two hikers leave a hut on bearings of 065° and 140°. One walks 6 km, and the other one 7 km. How far apart are they, in kilometers?
8. A coast runs from west to east, and two stations on it are 12 km apart. The western one sees a ship on a bearing of 030°, the eastern one on a bearing of 300°. How far is the ship from the western station, in kilometers?
9. A ship sails 10 km north and then 10 km on a bearing of 120°. How far is it from the start, in kilometers?

:::solution Answers
1. $`135^\circ`$, halfway between 90° and 180°.
2. $`305^\circ`$, from $`125 + 180`$.
3. $`130^\circ`$, from $`310 - 180`$.
4. $`120^\circ`$, because it turns by 60°.
5. $`11.36`$. The angle is 120°, and $`64 + 25 + 40 = 129`$.
6. $`500`$. It turns by 90°, so that's Pythagoras.
7. $`7.95`$. The angle at the hut is 75°.
8. $`6`$. The angles at the stations are 60° and 30°, so there's a right angle at the ship.
9. $`10`$. The angle at the turning point is 60°, so the triangle is equilateral.
:::

## Self-check

> [!CHECK]
> - Where does a bearing start, and which way does it turn?
> - How do you get the angle at a turning point?
> - How do you find the bearing for the way back?

## Checkpoint

From sea to the mountains: how high is something if you can't get to its foot? [TR55](/tracks/trigonometry/tr55-a-mountain-from-far-away).
