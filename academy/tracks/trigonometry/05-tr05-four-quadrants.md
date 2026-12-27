---
title: "TR5: Four quadrants"
group: "Unit 1: Angles and the unit circle"
summary: The place of the point decides the signs of sine, cosine and tangent.
---
## What you'll learn

- where sine, cosine and tangent are positive
- how to find the quadrant of an angle
- how two signs lead you to a quadrant

## Quarters with numbers

The axes cut the plane into four **quadrants**, counted the way the angle turns: counterclockwise, from the upper right.

```graph
alt: The unit circle with the four quadrants. First, upper right: cosine and sine are positive. Second, upper left: cosine negative, sine positive. Third, lower left: both negative. Fourth, lower right: cosine positive, sine negative.
title: (cos, sin)
size: equal
x: -1.6..1.6
y: -1.3..1.3
xstep: 1
ystep: 1
circle (0, 0) 1
text (0.38, 0.55) "1st"
text (0.38, 0.35) "(+, +)"
text (-0.42, 0.55) "2nd"
text (-0.42, 0.35) "(-, +)"
text (-0.42, -0.35) "3rd"
text (-0.42, -0.55) "(-, -)"
text (0.38, -0.35) "4th"
text (0.38, -0.55) "(+, -)"
```

| Quadrant | Angles | cos | sin | tan |
|---|---|---|---|---|
| first | 0° to 90° | + | + | + |
| second | 90° to 180° | - | + | - |
| third | 180° to 270° | - | - | + |
| fourth | 270° to 360° | + | - | - |

There's nothing to memorize for the first two. The cosine is positive on the **right**, the sine is positive **above**. The tangent is the sine divided by the cosine, so it's positive where the two have the same sign.

> [!TIP]
> Some people remember what's positive, quadrant by quadrant, with "All Students Take Calculus": All, Sine, Tangent, Cosine.

## Which quadrant?

*Is $`\sin 200^\circ`$ positive or negative?* 200° is between 180° and 270°, so it's in the third quadrant, below the axis. The sine is negative.

*And $`\cos(-100^\circ)`$?* Add a full turn: 260°, the third quadrant again. The cosine is negative.

*And $`\sin \frac{7\pi}{4}`$?* Compare with the borders $`\frac{\pi}{2}`$, $`\pi`$, $`\frac{3\pi}{2}`$ and $`2\pi`$, written in quarters: $`\frac{2\pi}{4}`$, $`\frac{4\pi}{4}`$, $`\frac{6\pi}{4}`$ and $`\frac{8\pi}{4}`$. So $`\frac{7\pi}{4}`$ is in the fourth quadrant, and the sine is negative.

An angle such as 180° lies on an axis, and so in no quadrant at all.

## From the signs to the quadrant

*$`\sin \theta`$ is negative and $`\tan \theta`$ is positive. Where is $`\theta`$?* A negative sine means below the axis: third or fourth. A positive tangent means first or third. Only the **third** is in both.

One sign leaves two quadrants. Two signs leave one.

> [!PITFALL]
> A positive cosine doesn't mean a sharp angle. $`\cos 300^\circ`$ is positive, too. When all you know is $`\cos \theta = \frac{1}{2}`$, there are two places on the circle: one above the axis and one below.

## Practice

For 1 to 5, say in which quadrant the angle ends.

1. $`250^\circ`$
2. $`-20^\circ`$
3. $`500^\circ`$
4. $`\frac{5\pi}{6}`$
5. $`4`$, in radians
6. Is $`\cos 170^\circ`$ positive or negative?
7. Is $`\tan 220^\circ`$ positive or negative?
8. Is $`\sin \frac{11\pi}{6}`$ positive or negative?
9. $`\cos \theta`$ is negative and $`\sin \theta`$ is positive. In which quadrant is $`\theta`$?
10. $`\tan \theta`$ is negative and $`\cos \theta`$ is positive. In which quadrant is $`\theta`$?

:::solution Answers
1. The third.
2. The fourth. It's the same place as 340°.
3. The second, because $`500 - 360 = 140`$.
4. The second. It's $`\frac{\pi}{6}`$ less than half a turn.
5. The third. 4 is between $`\pi \approx 3.14`$ and $`\frac{3\pi}{2} \approx 4.71`$.
6. Negative. The point is on the left.
7. Positive. In the third quadrant, both coordinates are negative.
8. Negative. It's just before a full turn, so below the axis.
9. The second.
10. The fourth.
:::

## Self-check

> [!CHECK]
> - On which side of the circle is the cosine positive?
> - Why is the tangent positive in the third quadrant?
> - How many signs do you need to know the quadrant?

## Checkpoint

You know the sign. Now for the size, and the circle does most of the work: [TR6](/tracks/trigonometry/tr06-the-angle-to-the-axis).
