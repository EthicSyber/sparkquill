---
title: "TR62: Shadows and work"
group: "Unit 6: Vectors and polar form"
summary: How much of an arrow points in a given direction? A pull on a sled and the slope of a road ask the same question.
---
## What you'll learn

- how to find the shadow of one vector on another
- how to split a vector into two perpendicular parts
- what work means in physics

## The shadow

Let light fall onto $`\vec{b}`$ from straight above it. Then $`\vec{a}`$ throws a shadow. Its length is the short side next to the angle, so it's $`|\vec{a}|\cos\theta`$. The dot product has exactly this in it, together with $`|\vec{b}|`$. Divide that away:

```math
|\vec{a}| \cdot \cos\theta = \frac{\vec{a} \cdot \vec{b}}{|\vec{b}|}
```

```graph
alt: Two arrows a and b from the origin. A dashed line goes from the tip of a at a right angle to the direction of b, and its foot P is the end of the shadow. The tip A can be moved.
title: The shadow of a on b
x: -3..9
y: -3..7
xstep: 1
ystep: 1
size: equal
point O = (0, 0)
drag A = (3, 6) step 1
point B = (8, 4)
point P = ((A_x*8 + A_y*4)/80*8, (A_x*8 + A_y*4)/80*4) "P"
line O B
vector O B "b"
vector O A "a"
dashed segment A P
show "shadow" = (A_x*8 + A_y*4)/sqrt(80)
```

*How long is the shadow of $`(6, 2)`$ on $`(4, 3)`$?*

```math
\frac{(6, 2) \cdot (4, 3)}{|(4, 3)|} = \frac{30}{5} = 6
```

If the angle is more than 90°, the result is negative. Then the shadow falls backwards.

## The shadow as an arrow

The shadow points in the direction of $`\vec{b}`$. So take the unit vector of $`\vec{b}`$, and make it as long as the shadow. That divides by $`|\vec{b}|`$ once more, and $`|\vec{b}|^2`$ is $`\vec{b} \cdot \vec{b}`$. This is the **projection** of $`\vec{a}`$ onto $`\vec{b}`$, here called $`\vec{p}`$:

```math
\vec{p} = \frac{\vec{a} \cdot \vec{b}}{\vec{b} \cdot \vec{b}} \cdot \vec{b}
```

For the two vectors above, it's

```math
\frac{30}{25} \cdot (4, 3) = (4.8, 3.6)
```

What's left of $`\vec{a}`$ is $`(6, 2) - (4.8, 3.6) = (1.2, -1.6)`$, and that's **perpendicular** to $`\vec{b}`$: $`1.2 \cdot 4 + (-1.6) \cdot 3 = 0`$. So you've split $`\vec{a}`$ into a part along $`\vec{b}`$ and one across. The length of the part across is 2. That's how far the point $`(6, 2)`$ is from the line through the origin and $`(4, 3)`$.

> [!TIP]
> `proj([6, 2], [4, 3])` in the [math tools](/math#proj%28[6,%202],%20[4,%203]%29) does all of that with steps.

## Work

You pull a sled over 20 m with a force of 50 newtons. But the rope goes up at 40°, and lifting doesn't move the sled forward. Only the part of the force **along the way** counts. In physics, that part times the way is the **work**, in joules:

```math
W = \vec{F} \cdot \vec{s}
```

$`\vec{F}`$ is the force and $`\vec{s}`$ is the way. For the sled:

```math
50 \cdot 20 \cdot \cos 40^\circ \approx 766.04
```

So you do about 766 joules of work. With a flat rope, it would be 1,000.

> [!PITFALL]
> Carry a heavy bag along a level road, and you do **no** work in this sense. Your force points up, the way goes forward, and the dot product of perpendicular vectors is 0. Your arms may see that differently.

## On a slope

A car stands on a road that rises at 10°. Its weight of 12,000 newtons points straight down. How much of it pulls the car down the road? The angle between "straight down" and "down the road" is 80°:

```math
12000 \cdot \cos 80^\circ \approx 2083.78
```

That's the same as $`12000\sin 10^\circ`$. The brakes have to hold that much.

## Practice

1. How long is the shadow of $`(7, 1)`$ on $`(3, 4)`$?
2. What is the projection of $`(5, -3)`$ onto $`(1, 0)`$?
3. What is the projection of $`(2, 6)`$ onto $`(1, 1)`$?
4. In problem 3, what's left of $`(2, 6)`$ when you take the projection away?
5. How far is the point $`(2, 6)`$ from the line $`y = x`$, exactly?
6. You pull a cart over 25 m with 80 newtons. The rope makes an angle of 60° with the way. How much work is that, in joules?
7. The force $`(10, -4)`$, in newtons, moves something along $`(3, 5)`$, in meters. How much work is that, in joules?
8. How long is the shadow of $`(-3, 1)`$ on $`(4, 3)`$, with its sign?
9. A box of 300 newtons lies on a ramp that rises at 25°. Which force pulls it down the ramp, in newtons, to two decimals?

:::solution Answers
1. $`5`$, from $`\frac{21 + 4}{5}`$.
2. $`(5, 0)`$. The x-axis keeps the first component.
3. $`(4, 4)`$, from $`\frac{8}{2} \cdot (1, 1)`$.
4. $`(-2, 2)`$. And it's perpendicular to $`(1, 1)`$.
5. $`2\sqrt{2}`$. It's the length of what's left.
6. $`1000`$, from $`80 \cdot 25 \cdot \frac{1}{2}`$.
7. $`10`$, from $`30 - 20`$.
8. $`-\frac{9}{5}`$. The angle is more than 90°.
9. $`126.79`$, from $`300\sin 25^\circ`$.
:::

## Self-check

> [!CHECK]
> - Why does the length of $`\vec{b}`$ not matter for the shadow?
> - What's special about the part that's left?
> - Why is there no work in carrying something on a level road?

## Checkpoint

A length and a direction describe an arrow. They can describe a **point** just as well, and then curves get a new kind of equation: [TR63](/tracks/trigonometry/tr63-a-second-address).
