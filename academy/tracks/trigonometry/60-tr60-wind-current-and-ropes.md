---
title: "TR60: Wind, current and ropes"
group: "Unit 6: Vectors and polar form"
summary: Speeds and forces add up like arrows. That's why a boat lands somewhere else than it aims.
---
## What you'll learn

- how two speeds make one
- how several forces work together
- when things stay where they are

## Two speeds at once

A boat heads straight across a river, with 4 meters per second. The current carries it along with 3 meters per second. Both happen at the same time, so the vectors add up:

```math
(0, 4) + (3, 0) = (3, 4)
```

Seen from the shore, the boat is **faster** than its engine: $`\sqrt{3^2 + 4^2} = 5`$ meters per second. But it doesn't go where it points. Its way is $`\tan^{-1} \frac{4}{3} \approx 53.1^\circ`$ from the shore.

```graph
alt: A river between two shores. An arrow of the engine points straight across, an arrow of the current along the river, and their sum goes across at an angle. A slider changes the current.
title: A boat in a river
x: -2..10
y: -1..6
xstep: 1
ystep: 1
size: equal
slider c = 3 (0..6 step 0.5)
y = 0 "shore"
y = 5
vector (0, 0) (0, 4) "engine"
vector (0, 0) (c, 0) "current"
vector (0, 0) (c, 4) "both"
dashed segment (0, 4) (c, 4)
dashed segment (c, 0) (c, 4)
show "speed" = sqrt(16 + c^2)
show "carried along on 100 m" = 25*c
```

*The river is 100 m wide. How long does the boat take?* Only the 4 meters per second across bring it to the other side, so it's $`\frac{100}{4} = 25`$ seconds. The current doesn't change that at all. It only carries the boat $`3 \cdot 25 = 75`$ meters along.

> **The components don't disturb each other.** Work with each on its own.

## Aim against it

*The boat can go 5 meters per second, and it wants to land exactly on the other side. Where does it have to aim?* Upstream, so that its own arrow has $`-3`$ along the river. The tilt $`\alpha`$ away from straight across follows from

```math
\begin{aligned}
\sin\alpha &= \frac{3}{5} \\
\alpha &\approx 36.9^\circ
\end{aligned}
```

What's left for the way across is $`\sqrt{5^2 - 3^2} = 4`$ meters per second. Pilots do this on every flight with a wind from the side.

## Two people, two ropes

Forces are vectors, too. *One person pulls a cart with 30 newtons in the direction 20°, the other one with 40 newtons in the direction 80°. What's the total?* Take both apart, add, and put the sum together ([TR58](/tracks/trigonometry/tr58-length-and-direction)):

| | Across | Up |
|---|---|---|
| 30 N at 20° | 28.19 | 10.26 |
| 40 N at 80° | 6.95 | 39.39 |
| together | 35.14 | 49.65 |

```math
\sqrt{35.14^2 + 49.65^2} \approx 60.83
```

So it's about 61 newtons, in the direction $`\tan^{-1} \frac{49.65}{35.14} \approx 54.7^\circ`$. It's not the 70 newtons you might expect, because the two don't pull in the same direction.

> [!NOTE]
> The law of cosines gives the same. The arrows are two sides of a triangle, tip to tail, and the angle inside is $`180^\circ - 60^\circ = 120^\circ`$. Then $`30^2 + 40^2 - 2 \cdot 30 \cdot 40 \cdot \cos 120^\circ = 3700`$, and the root is about 60.83. For **two** arrows, take what you like. For three or more, components are easier.

## Nothing moves

If all forces on a thing add up to $`(0, 0)`$, it stays at rest. That's **equilibrium**, and it's how you calculate bridges, cranes and shelves.

*A lamp of 100 newtons hangs in the middle of a rope. Both halves rise at 30°. How strong is the pull $`F`$ in each half?* To the left and right, the two pulls cancel each other. Upwards, each half gives $`F\sin 30^\circ`$, and together they have to carry the lamp:

```math
\begin{aligned}
2 \cdot F \cdot \sin 30^\circ &= 100 \\
F &= 100
\end{aligned}
```

> [!PITFALL]
> Each half pulls with the **whole** 100 newtons, and not with 50. The flatter the rope, the worse it gets: at 5°, it's more than 570 newtons. That's why nobody can pull a rope with something on it completely straight.

## Practice

1. You swim straight across a river with 2 meters per second. The current has 1.5 meters per second. How fast are you, seen from the shore, in meters per second?
2. The river in problem 1 is 60 m wide. How many meters does the current carry you along?
3. The forces $`(10, 0)`$ and $`(0, 24)`$, in newtons, pull at a post. How strong are they together?
4. Two forces of 50 newtons pull with an angle of 120° between them. How strong are they together, in newtons?
5. A plane heads north with 500 km/h, and a wind blows to the east with 50 km/h. How fast is the plane over the ground, in km/h, to two decimals?
6. A boat can go 13 km/h, and the current has 5 km/h. It aims upstream so that it goes straight across. How fast does it get across, in km/h?
7. By how many degrees does the boat in problem 6 aim upstream, to one decimal?
8. Two forces, $`(3, -7)`$ and $`(-5, 2)`$, pull at a ring. Which third force keeps it at rest?
9. A picture of 40 newtons hangs on a nail by a string. Both halves of the string rise at 45°. How strong is the pull in each half, in newtons, to two decimals?

:::solution Answers
1. $`2.5`$, from $`\sqrt{2^2 + 1.5^2}`$.
2. $`45`$. It takes 30 seconds.
3. $`26`$, from $`\sqrt{10^2 + 24^2}`$.
4. $`50`$. The triangle has three equal sides.
5. $`502.49`$. A wind from the side hardly makes it faster.
6. $`12`$, from $`\sqrt{13^2 - 5^2}`$.
7. $`22.6^\circ`$, from $`\sin^{-1} \frac{5}{13}`$.
8. $`(2, 5)`$. The first two make $`(-2, -5)`$.
9. $`28.28`$, from $`\frac{40}{2\sin 45^\circ}`$.
:::

## Self-check

> [!CHECK]
> - Why does the current not change how long the boat takes?
> - When do two forces of 50 newtons make 100?
> - What do the forces on a thing at rest add up to?

## Checkpoint

You can add vectors. Can you multiply them, too? [TR61](/tracks/trigonometry/tr61-the-dot-product).
