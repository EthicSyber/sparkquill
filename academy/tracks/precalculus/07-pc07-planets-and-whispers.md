---
title: "PC7: Planets and whispers"
group: "Unit 1: Conic sections"
summary: The Earth flies on an ellipse, and a whisper finds its way across a hall.
---
## What you'll learn

- where the sun is in the orbit of a planet
- how to find the nearest and the farthest point of an orbit
- why you can hear a whisper across a large hall

## The sun sits in a focus

For two thousand years, people thought that the planets move on circles. Around 1605, Johannes Kepler had measurements of Mars that didn't fit, not even nearly. After years of work, he found the right curve:

> **Every planet moves on an ellipse, and the sun is in one of its foci.**

The other focus is an empty place in space. The same goes for moons, for satellites, and for comets that come back.

## Near and far

The two ends of the long axis are the nearest and the farthest point:

```graph
alt: The orbit of a comet with the long axis 10 and the eccentricity 0.8. The sun S is in the right focus. A slider moves the comet P along the ellipse, and its distance from the sun is shown. It goes from 1 to 9.
title: A comet and the sun
size: equal
x: -7..7
y: -4..4
xstep: 1
ystep: 1
slider w = 80 (0..360 step 5)
curve (5*cos(t), 3*sin(t)) for t in 0..2pi
point S = (4, 0)
point P = (5*cos(w°), 3*sin(w°))
segment S P
show "distance from the sun" = dist(S, P)
```

```math
\text{nearest} = a - c \qquad \text{farthest} = a + c
```

With $`c = ea`$, that's $`a(1 - e)`$ and $`a(1 + e)`$.

*The Earth is on average 149.6 million km from the sun, and that's its $`a`$. The eccentricity of its orbit is 0.0167. How near does it get?*

```math
149.6 \cdot (1 - 0.0167) \approx 147.1
```

That's 147.1 million km, and it happens in early January. In July, it's 152.1 million km. So summer and winter have nothing to do with the distance. They come from the tilt of the Earth's axis.

You can go the other way, too. Add both distances, and the $`c`$ cancels:

> **The nearest and the farthest distance add up to the long axis,** $`2a`$. **Their difference is** $`2c`$.

*A satellite is 7,000 km from the center of the Earth at its nearest point and 9,000 km at its farthest.* Then $`2a = 16000`$ and $`2c = 2000`$, so its eccentricity is

```math
e = \frac{2000}{16000} = \frac{1}{8}
```

## The whispering gallery

An ellipse has a secret, just as the parabola has one: a ray that leaves one focus is reflected **to the other focus**, no matter which way it went. And every way has the same length, $`2a`$. That's the thread.

In a hall with the shape of an ellipse, you can stand at one focus and whisper. Someone at the other focus hears every word, and people in between hear nothing. In medicine, the same trick breaks kidney stones: a strong sound starts in one focus, and the stone lies in the other.

*A hall is 30 m long and 18 m wide. Where do you have to stand?*

```math
c = \sqrt{15^2 - 9^2} = 12
```

So stand 12 m from the middle, on the long axis. That's 3 m from the wall.

## Practice

1. A comet has $`a = 20`$ and $`e = 0.9`$, in astronomical units. How near does it get to the sun?
2. The same comet: how far does it get from the sun?
3. A satellite's distances from the center of the Earth go from 8,000 km to 12,000 km. What's the eccentricity of its orbit?
4. Mars has $`a = 227.9`$ million km and $`e = 0.0934`$. How near does it get to the sun, in millions of kilometers, to one decimal?
5. Mars has $`a = 227.9`$ million km and $`e = 0.0934`$. How far does it get, in millions of kilometers, to one decimal?
6. A whispering gallery is 50 m long and 30 m wide. How far apart are the two best places, in meters?
7. In the gallery of problem 6, how long is the way of the sound, from one place over the wall to the other, in meters?
8. A pool table has the shape of an ellipse, 26 dm long and 24 dm wide. How far from the middle are the ball and the hole, if every shot goes in, in decimeters?
9. The moon's distance goes from 363,300 km to 405,500 km. What's the eccentricity of its orbit, to three decimals?

:::solution Answers
1. $`2`$, from $`20 \cdot 0.1`$.
2. $`38`$, from $`20 \cdot 1.9`$.
3. $`\frac{1}{5}`$, from $`\frac{4000}{20000}`$.
4. $`206.6`$, from $`227.9 \cdot (1 - 0.0934)`$.
5. $`249.2`$, from $`227.9 \cdot (1 + 0.0934)`$.
6. $`40`$, from $`2\sqrt{25^2 - 15^2}`$.
7. $`50`$. It's always as long as the long axis.
8. $`5`$, from $`\sqrt{13^2 - 12^2}`$.
9. $`0.055`$, from $`\frac{42200}{768800}`$.
:::

## Self-check

> [!CHECK]
> - What's in the other focus of the Earth's orbit?
> - How do you get $`a`$ from the nearest and the farthest distance?
> - Why does the sound arrive all at once?

## Checkpoint

Change one sign, and the closed curve breaks into two: [PC8](/tracks/precalculus/pc08-the-hyperbola).
