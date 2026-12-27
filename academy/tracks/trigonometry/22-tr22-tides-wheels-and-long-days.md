---
title: "TR22: Tides, wheels and long days"
group: "Unit 2: Waves"
summary: Water, wheels and seasons come back again and again. With four numbers, you can say what they do next.
---
## What you'll learn

- how to turn a story into a wave
- how to use the formula for a prediction
- where such a model stops being true

## The wheel again

*A Ferris wheel has a radius of 25 m, and its center is 27 m above the ground. One turn takes 8 minutes. You get on at the bottom. How high are you after $`t`$ minutes?*

Ask the four questions, one after the other:

- **Midline:** you swing around the height of the center, so $`k = 27`$.
- **Amplitude:** the radius, 25.
- **Period:** 8 minutes, so $`b = \frac{2\pi}{8} = \frac{\pi}{4}`$.
- **Start:** at the bottom. That's a cosine with a minus, without a shift.

```math
y = 27 - 25\cos \frac{\pi t}{4}
```

```graph
alt: A wheel seen as a graph: the height over the time in minutes. The curve starts at the height 2, rises to 52 after 4 minutes and is back at 2 after 8 minutes. A slider moves a dot along the curve.
title: Your ride
x: 0..16
y: 0..60
xstep: 2
ystep: 10
slider m = 3 (0..16 step 0.5)
y = 27 - 25cos(pi*x/4)
dashed segment (0, 27) (16, 27)
point (m, 27 - 25cos(pi*m/4))
show "Minutes" = m
show "Height in m" = 27 - 25cos(pi*m/4)
```

Check it: at the start it's $`27 - 25 = 2`$ m, and after 4 minutes $`27 + 25 = 52`$ m. After 3 minutes, you're here:

```math
27 - 25\cos \frac{3\pi}{4} \approx 44.7
```

## The tide

*In a harbor, high tide is at 3:00 with 7 m of water. Low tide follows at 9:00 with 3 m. How deep is the water at 5:00?*

From high to low tide is **half** a period, so the period is 12 hours. Start the cosine at the top, at $`t = 3`$:

```math
\begin{aligned}
y &= 2\cos\left(\frac{\pi}{6}(t - 3)\right) + 5 && \text{midline 5, amplitude 2} \\
y &= 2\cos\left(\frac{\pi}{6} \cdot 2\right) + 5 && \text{at 5:00} \\
y &= 2 \cdot \frac{1}{2} + 5 = 6 && \text{because } \cos \frac{\pi}{3} = \frac{1}{2}
\end{aligned}
```

The water is 6 m deep.

> [!NOTE]
> Real tides are a little slower, with about 12 hours and 25 minutes from one high tide to the next, because the Moon moves on in the meantime. And the heights change from day to day. A model is a simplification. It's useful as long as you remember what it leaves out.

## The length of the day

In a certain town, the longest day has 16 hours of daylight, on day 172 of the year. The shortest one has 8 hours. The period is a year, 365 days:

```math
y = 4\cos\left(\frac{2\pi}{365}(d - 172)\right) + 12
```

*How long is day 60, the first of March?*

```math
4\cos\left(\frac{2\pi \cdot 112}{365}\right) + 12 \approx 10.6
```

Around the longest day, the curve is flat, so the days hardly change for weeks. In March and September, it's steep. Then every day is several minutes longer or shorter than the one before.

## The plan

1. What's the highest and the lowest value? That gives the midline and the amplitude.
2. How long until it starts again? That gives $`b`$. Watch out for half periods.
3. What happens at the start? Top: cosine. Bottom: cosine with a minus. Middle: sine, or a sine with a minus if it goes down.
4. If the start isn't at 0, put $`t - h`$ into the brackets.
5. Check the formula with a value you know.

## Practice

A swing's distance from the wall is between 1 m and 4 m. It starts at the far end and needs 3 seconds to get back there.

1. What's the midline of the swing's wave?
2. What's its amplitude?
3. Which formula gives the distance $`y`$ after $`t`$ seconds?
4. How far from the wall is the swing after 1 second?

The temperature in a desert swings between 10°C at 3:00 and 38°C at 15:00.

5. What's the period, in hours?
6. Which formula gives the temperature $`y`$ at the time $`t`$, as a cosine with a plus in front?
7. How warm is it at 9:00, in °C?
8. How warm is it at 11:00, in °C?

More waves:

9. In the harbor of this lesson, how deep is the water at 7:00, in meters?
10. On the wheel of this lesson, how high are you after 2 minutes, in meters?

:::solution Answers
1. $`y = 2.5`$, halfway between 1 and 4.
2. $`1.5`$
3. $`y = 1.5\cos \frac{2\pi t}{3} + 2.5`$, because the far end is the top of the wave.
4. $`1.75`$, from $`1.5 \cdot \left(-\frac{1}{2}\right) + 2.5`$. In meters.
5. $`24`$, because 12 hours are half of it.
6. $`y = 14\cos\left(\frac{\pi}{12}(t - 15)\right) + 24`$
7. $`24`$, the midline, a quarter of a period before the top.
8. $`31`$, from $`14 \cdot \frac{1}{2} + 24`$.
9. $`4`$, from $`2 \cdot \left(-\frac{1}{2}\right) + 5`$.
10. $`27`$, the height of the center, after a quarter of a turn.
:::

## Self-check

> [!CHECK]
> - Which four questions turn a story into a wave?
> - When do you start with a cosine, and when with a sine?
> - What does the model of the tide leave out?

## Checkpoint

There's one kind of wave that you can hear: [TR23](/tracks/trigonometry/tr23-waves-on-waves).
