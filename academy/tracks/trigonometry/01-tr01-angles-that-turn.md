---
title: "TR1: Angles that turn"
group: "Unit 1: Angles and the unit circle"
summary: An angle is a turn. It can go either way, and it can go around more than once.
---
## What you'll learn

- what the standard position of an angle is
- what negative angles and angles over 360° mean
- how to find all angles that end at the same place

## An angle is a turn

In geometry, an angle was the opening between two rays. Now it's a **movement**: a ray starts at the positive x-axis and turns around the origin.

- The **initial side** is where it starts, always on the positive x-axis.
- The **terminal side** is where it ends.
- **Counterclockwise** is positive, **clockwise** is negative.

An angle that starts there is in **standard position**. Move the slider:

```graph
alt: A circle around the origin. A slider turns an arrow from the positive x-axis, by up to two full turns in either direction. The number of degrees and the place between 0 and 360 are shown.
title: Turn it
size: equal
x: -1.6..1.6
y: -1.3..1.3
xstep: 1
ystep: 1
slider w = 130 (-720..720 step 10)
circle (0, 0) 1
dashed segment (0, 0) (1.5, 0)
vector (0, 0) (cos(w°), sin(w°))
curve ((0.25 + 0.1*abs(t)/(2pi))*cos(t), (0.25 + 0.1*abs(t)/(2pi))*sin(t)) for t in 0..w°
show "Turn, in degrees" = w
show "Ends at" = w - 360*floor(w/360)
```

So 90° points up, 180° to the left, and 270° down. But -90° points down, too. And 450° is a full turn and 90° more, so it points up again.

## Same end, different turn

Angles that end at the same place are called **coterminal**. A full turn changes nothing about the end, so:

> **Add or take away 360° as often as you like, and the terminal side stays the same.**

All angles coterminal with 50° are $`50^\circ + n \cdot 360^\circ`$, for any whole number $`n`$: 410°, 770°, -310° and so on.

*Where does 1000° end?* Take away full turns until you're between 0° and 360°. $`1000 \div 360`$ is 2 and a bit, so it's two of them:

```math
1000^\circ - 2 \cdot 360^\circ = 280^\circ
```

*And -500°?* Add full turns. One isn't enough, two are:

```math
-500^\circ + 2 \cdot 360^\circ = 220^\circ
```

> [!PITFALL]
> 50° and 410° end at the same place, but they aren't the same turn. For a screw or a winch, that's a big difference. For the direction, it's none.

*Are 1100° and -340° coterminal?* Their difference has to be a whole number of turns:

```math
\frac{1100 - (-340)}{360} = \frac{1440}{360} = 4
```

Yes, they're four turns apart.

> [!TIP]
> The [math tools](/math) do it, too: `coterminal(1000°)` in degrees or in the unit of the next lesson. There's a key for the degree sign, or you type `1000 deg`.

## Practice

For 1 to 6, find the coterminal angle from 0° up to 360°.

1. $`400^\circ`$
2. $`-60^\circ`$
3. $`765^\circ`$
4. $`-450^\circ`$
5. $`2000^\circ`$
6. $`-1^\circ`$
7. Which negative angle, closest to 0°, is coterminal with $`250^\circ`$?
8. Are $`75^\circ`$ and $`-285^\circ`$ coterminal?
9. Are $`100^\circ`$ and $`-100^\circ`$ coterminal?
10. The minute hand of a clock moves for 40 minutes. By which angle does it turn, with its sign?

:::solution Answers
1. $`40^\circ`$
2. $`300^\circ`$
3. $`45^\circ`$. Take away two full turns.
4. $`270^\circ`$. One full turn gives -90°, so you need two.
5. $`200^\circ`$, from $`2000 - 5 \cdot 360 = 200`$.
6. $`359^\circ`$
7. $`-110^\circ`$, from $`250 - 360 = -110`$.
8. Yes. The difference is $`75 - (-285) = 360`$, one full turn.
9. No. The difference is 200°, and that isn't a whole number of turns.
10. $`-240^\circ`$. It's $`\frac{40}{60}`$ of a full turn, and clockwise is negative.
:::

## Self-check

> [!CHECK]
> - Which direction is positive?
> - How do you see that two angles are coterminal?
> - Where does the terminal side of -90° point?

## Checkpoint

Why should a full turn have 360 parts? There's a unit that the circle itself suggests: [TR2](/tracks/trigonometry/tr02-radians).
