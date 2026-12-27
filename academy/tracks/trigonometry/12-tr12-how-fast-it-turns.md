---
title: "TR12: How fast it turns"
group: "Unit 1: Angles and the unit circle"
summary: A turning wheel has two speeds: how fast the angle grows, and how fast a point on it moves.
---
## What you'll learn

- what angular speed is
- how to get from it to the speed of a point
- how gears and wheels work together

## Two speeds

On a carousel, everybody needs the same time for one turn. But whoever sits further out has a longer way, and moves faster. So there are two speeds:

- The **angular speed** $`\omega`$, omega, says how much the angle grows per second. It's the same for the whole carousel.
- The **linear speed** $`v`$ says how far a point moves per second. It depends on the radius.

Divide the formula for the arc, $`s = r\theta`$, by the time, and you have the link between them:

> $`v = r\omega`$, with $`\omega`$ in radians per second

*A carousel turns once in 8 seconds. How fast is a horse 3 m from the center?* One turn is $`2\pi`$:

```math
\omega = \frac{2\pi}{8} = \frac{\pi}{4} \approx 0.785
```

```math
v = 3 \cdot \frac{\pi}{4} = \frac{3\pi}{4} \approx 2.36
```

2.36 meters per second, a slow jog. At 1.5 m from the center, it's half of that.

```graph
alt: A turning disk with two seats on one radius, one at distance 1 and one at distance 3. A slider for the time turns it. The ways that both have traveled are shown, and the outer one is three times as long.
title: Same turn, longer way
size: equal
grid: none
x: -4.2..4.2
y: -3.5..3.5
slider s = 1.5 (0..8 step 0.25)
circle (0, 0) 3
circle (0, 0) 1
segment (0, 0) (3*cos(pi/4*s), 3*sin(pi/4*s))
point (cos(pi/4*s), sin(pi/4*s)) "A"
point (3*cos(pi/4*s), 3*sin(pi/4*s)) "B"
show "Seconds" = s
show "Way of A" = pi/4*s
show "Way of B" = 3*pi/4*s
```

## Turns per minute

Motors are measured in **rpm**, revolutions per minute. Change it in two steps: each turn is $`2\pi`$, and a minute has 60 seconds.

*A drill runs at 1,500 rpm:*

```math
\omega = \frac{1500 \cdot 2\pi}{60} = 50\pi \approx 157.08
```

That's radians per second. A drill bit with a radius of 5 mm has a rim that moves at $`5 \cdot 50\pi \approx 785`$ mm per second.

*A bicycle rides at 6 m/s, and its wheels have a radius of 0.35 m. How fast do they turn?* Where the wheel touches the road, it doesn't slip, so its rim moves at 6 m/s, too. Now solve for $`\omega`$:

```math
\omega = \frac{6}{0.35} \approx 17.14
```

Divided by $`2\pi`$, that's about 2.7 turns per second.

## Gears

Two gears that mesh, or two wheels with one belt, have the **same linear speed** at the rim. If the radius is three times as large, the angular speed is a third:

```math
r_1 \omega_1 = r_2 \omega_2
```

*A gear with a radius of 4 cm turns at 90 rpm and drives one with 12 cm.* The large one turns at $`\frac{4 \cdot 90}{12} = 30`$ rpm. Here you may stay with rpm, because the factor is the same on both sides.

> [!PITFALL]
> $`v = r\omega`$ needs **radians**, like the formula for the arc it comes from. With rpm or degrees, the result is nonsense.

## Where is it now?

After the time $`t`$, the angle is $`\theta = \omega t`$. And the unit circle tells you where the point is: at $`(r \cos \omega t, r \sin \omega t)`$.

*Where is the horse after 3 seconds, if it starts on the right?* The angle is $`\frac{\pi}{4} \cdot 3 = \frac{3\pi}{4}`$, so its height above the level of the center is

```math
3 \cdot \sin \frac{3\pi}{4} = \frac{3\sqrt{2}}{2} \approx 2.12
```

Now the sine is a function of **time**. Its graph is a wave, and waves are the next unit.

## Practice

Give exact answers with $`\pi`$, unless the question says to round.

1. A record turns 45 times per minute. What's its angular speed, in radians per second?
2. A wheel turns once in 5 seconds. What's its angular speed, in radians per second?
3. A point is 2 m from the center, and the angular speed is 7 radians per second. How fast is it, in m/s?
4. A Ferris wheel with a radius of 30 m needs 10 minutes for a turn. How fast is a seat, in meters per minute?
5. A car drives at 24 m/s on wheels with a radius of 0.3 m. What's their angular speed, in radians per second?
6. A gear with a radius of 5 cm turns at 120 rpm and drives one with a radius of 15 cm. How fast does the large one turn, in rpm?
7. By which angle does the second hand of a clock turn in 25 seconds, in radians, without a sign?
8. A wheel turns with $`\frac{\pi}{6}`$ radians per second. How many seconds does one turn take?
9. The Earth turns once in 24 hours and has a radius of 6,378 km at the equator. How fast does a point there move, in km per hour, rounded to a whole number?
10. A point starts at $`(1, 0)`$ and runs around the unit circle with $`\frac{\pi}{3}`$ radians per second. How high is it after 5 seconds?

:::solution Answers
1. $`\frac{3\pi}{2}`$, from $`\frac{45 \cdot 2\pi}{60}`$.
2. $`\frac{2\pi}{5}`$
3. $`14`$
4. $`6\pi`$, about 18.8. The angular speed is $`\frac{2\pi}{10} = \frac{\pi}{5}`$ per minute.
5. $`80`$, from $`\frac{24}{0.3}`$.
6. $`40`$. The radius is three times as large.
7. $`\frac{5\pi}{6}`$, from $`\frac{25}{60} \cdot 2\pi`$.
8. $`12`$, from $`2\pi \div \frac{\pi}{6}`$.
9. $`1670`$, from $`6378 \cdot \frac{2\pi}{24}`$.
10. $`-\frac{\sqrt{3}}{2}`$. The angle is $`\frac{5\pi}{3}`$, in the fourth quadrant.
:::

## Self-check

> [!CHECK]
> - Which of the two speeds is the same for everybody on a carousel?
> - How do you change rpm into radians per second?
> - What do two gears that mesh have in common?

## The whole unit on one page

| You want | Do this | From |
|---|---|---|
| a coterminal angle | add or take away $`360^\circ`$ or $`2\pi`$ | [TR1](/tracks/trigonometry/tr01-angles-that-turn) |
| radians from degrees | times $`\frac{\pi}{180}`$ | [TR2](/tracks/trigonometry/tr02-radians) |
| an arc | $`s = r\theta`$ | [TR3](/tracks/trigonometry/tr03-arcs-and-sectors) |
| a sector | $`A = \frac{1}{2} r^2 \theta`$ | [TR3](/tracks/trigonometry/tr03-arcs-and-sectors) |
| sine and cosine | up and across on the unit circle | [TR4](/tracks/trigonometry/tr04-the-unit-circle) |
| the sign | the quadrant | [TR5](/tracks/trigonometry/tr05-four-quadrants) |
| the size | the reference angle | [TR6](/tracks/trigonometry/tr06-the-angle-to-the-axis) |
| the tangent | $`\frac{\sin \theta}{\cos \theta}`$, the slope | [TR8](/tracks/trigonometry/tr08-tangent-on-the-circle) |
| the other three | turn it upside down | [TR9](/tracks/trigonometry/tr09-three-upside-down) |
| the cosine from the sine | $`\sin^2 \theta + \cos^2 \theta = 1`$ | [TR10](/tracks/trigonometry/tr10-one-gives-the-others) |
| a speed | $`v = r\omega`$ | this lesson |

## Checkpoint

That's unit 1. Test yourself with [Angles and the unit circle](/decks/angles-and-the-unit-circle), where you type the answers, or practice without end with [Endless unit circle](/decks/generate:unit-circle). The next unit unrolls the circle into waves: [TR13](/tracks/trigonometry/tr13-the-circle-unrolls).
