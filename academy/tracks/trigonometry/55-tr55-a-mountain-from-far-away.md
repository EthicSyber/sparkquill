---
title: "TR55: A mountain from far away"
group: "Unit 5: Triangles without a right angle"
summary: Two angles and a walk toward it: that's enough to measure a mountain.
---
## What you'll learn

- how to measure a height without reaching its foot
- how to use one triangle to get into the next one
- how whole countries were measured

## The foot is missing

In [GE39](/tracks/geometry/ge39-find-a-side), you found the height of a tree from one angle and your distance to the trunk. For a mountain, you don't know that distance. The point straight below the summit is somewhere inside the rock.

So measure the angle **twice**. *From a point $`A`$, you see the summit 32° above the ground. You walk 200 m straight toward it, to $`B`$, and now it's 47°. How high is the mountain?*

```graph
alt: The points A and B on level ground, 200 meters apart, and the summit S to the right and above. The line of sight from A goes up at 32 degrees, the one from B at 47 degrees. The dashed height h goes from S down to H, further to the right.
title: Two looks at the same summit
size: equal
grid: none
x: -40..560
y: -45..345
point A = (0, 0)
point B = (200, 0)
point S = (200*sin(32°)/sin(15°)*cos(47°) + 200, 200*sin(32°)/sin(15°)*sin(47°))
point H = (200*sin(32°)/sin(15°)*cos(47°) + 200, 0)
polygon A B S
dashed segment B H
dashed segment S H "h"
angle B H S
angle B A S "32°"
angle H B S "47°"
text (100, -22) "200 m"
```

## Two triangles in a row

The triangle $`ABS`$ has no right angle, but you know a side and two angles. At $`B`$, the angle in the triangle is $`180^\circ - 47^\circ = 133^\circ`$. That leaves $`180^\circ - 32^\circ - 133^\circ = 15^\circ`$ at the summit.

The law of sines gives the line of sight from $`B`$ to $`S`$, across from the 32°:

```math
\frac{200\sin 32^\circ}{\sin 15^\circ} \approx 409.49
```

And this is the hypotenuse of the right triangle on the right. The height is across from the 47°:

```math
409.49 \cdot \sin 47^\circ \approx 299.48
```

The summit is about 299 m above the ground.

> **If the triangle you want doesn't have enough parts, look for one next to it that shares a side.**

With $`p`$ and $`q`$ for the two angles and $`d`$ for the walk, it's all in one formula. The angle at the summit is always the difference, $`q - p`$:

```math
h = \frac{d\sin p\sin q}{\sin(q - p)}
```

> [!PITFALL]
> If the two angles are almost the same, $`\sin(q - p)`$ is tiny. Then a small mistake in an angle becomes a large one in the height. Walk far enough that the angle really changes.

## Something on top

*A tower stands on top of a cliff, 300 m away from you on the level. You see its foot at an angle of 25° and its top at 33°. How high is the tower?*

Both are heights over the same 300 m, so take the difference:

```math
300\tan 33^\circ - 300\tan 25^\circ \approx 54.93
```

## Chains of triangles

A side and two angles fix a triangle. Angles are easy to measure over long distances, and lengths aren't. So measure **one** length very carefully, and from then on only angles: every new point makes a new triangle, and each side that you work out is the start of the next one. That's **triangulation**.

In the 1790s, two astronomers, Delambre and Méchain, went from Dunkirk to Barcelona with a chain of more than a hundred triangles like that. The result fixed the length of the meter.

## Practice

Round lengths to two decimals.

1. The summit is at 30°. After a walk of 100 m toward it, it's at 45°. How large is the angle at the summit?
2. How high is the mountain in problem 1, in meters?
3. A balloon is seen at 40°. From 50 m closer, it's at 60°. How high is it, in meters?
4. From two points 80 m apart, a cliff is seen at 20° and 35°, in the same direction. How high is the cliff, in meters?
5. How high is a tower on a hill if you see its foot at 30° and its top at 45°, from 60 m away on the level? In meters.
6. A kite is between Ana and Ben, who are 70 m apart. Ana sees it at 50°, and Ben sees it at 65°. How far is the kite from Ana, in meters?
7. How high is the kite in problem 6, in meters?
8. From a lighthouse 40 m high, a boat is seen 12° below the horizon. How far is it from the foot of the lighthouse, in meters?

:::solution Answers
1. $`15^\circ`$, the difference.
2. $`136.6`$, from $`\frac{100\sin 30^\circ \sin 45^\circ}{\sin 15^\circ}`$.
3. $`81.38`$, from $`\frac{50\sin 40^\circ \sin 60^\circ}{\sin 20^\circ}`$.
4. $`60.64`$, from $`\frac{80\sin 20^\circ \sin 35^\circ}{\sin 15^\circ}`$.
5. $`25.36`$, from $`60\tan 45^\circ - 60\tan 30^\circ`$.
6. $`70`$. The angle at the kite is 65°, too, so the triangle is isosceles.
7. $`53.62`$, from $`70\sin 50^\circ`$.
8. $`188.19`$, from $`\frac{40}{\tan 12^\circ}`$. The angle at the boat is 12°, too.
:::

## Self-check

> [!CHECK]
> - Why isn't one angle enough for a mountain?
> - Which angle does the summit have?
> - What's triangulation?

## Checkpoint

One last step in this unit. Everything with straight sides is made of triangles: [TR56](/tracks/trigonometry/tr56-cut-it-into-triangles).
