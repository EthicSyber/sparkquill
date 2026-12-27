---
title: "TR70: The whole of trigonometry"
group: "Unit 6: Vectors and polar form"
summary: Six units on one page, a set of mixed problems, and where the road goes from here.
---
## What you'll learn

- how the six units fit together
- how to tell which tool a problem needs
- what comes after trigonometry

## One circle in six units

Everything in this track is one picture: a point that goes around a circle.

| Unit | The point on the circle |
|---|---|
| angles and the unit circle | its two coordinates are the cosine and the sine |
| waves | its height, drawn over time |
| identities | it's one point, so its coordinates belong together |
| inverse functions and equations | you know a coordinate, and ask where it was |
| triangles without a right angle | the same coordinates, measured in a triangle |
| vectors and polar form | it can be any distance away, and it can be a number |

## Which tool does it need?

| You see | Think of | Lesson |
|---|---|---|
| something that repeats | a wave: amplitude, period, shift, midline | [TR22](/tracks/trigonometry/tr22-tides-wheels-and-long-days) |
| sine **and** cosine in one expression | $`\sin^2 x + \cos^2 x = 1`$ | [TR25](/tracks/trigonometry/tr25-shorten-it) |
| $`a\sin x + b\cos x`$ | one wave | [TR34](/tracks/trigonometry/tr34-two-waves-become-one) |
| an equation with a sine | two angles and full turns | [TR39](/tracks/trigonometry/tr39-one-value-many-angles) |
| a side and the angle across from it | the law of sines | [TR47](/tracks/trigonometry/tr47-the-law-of-sines) |
| two sides and the angle between them, or three sides | the law of cosines | [TR49](/tracks/trigonometry/tr49-the-law-of-cosines) |
| several forces or speeds | components, then add | [TR60](/tracks/trigonometry/tr60-wind-current-and-ropes) |
| the angle between two directions | the dot product | [TR61](/tracks/trigonometry/tr61-the-dot-product) |
| a high power or a root of a complex number | size and angle | [TR68](/tracks/trigonometry/tr68-de-moivres-formula) |

## This unit on one page

| You want | Do this |
|---|---|
| components from length and angle | $`(r\cos\theta, r\sin\theta)`$ |
| the angle from components | $`\tan^{-1} \frac{y}{x}`$, and 180° more if $`x < 0`$ |
| the angle between two vectors | dot product, divided by both lengths, is the cosine |
| a test for a right angle | the dot product is 0 |
| to multiply complex numbers | multiply the sizes, add the angles |
| the $`n`$-th power | $`r^n`$ and $`n\theta`$ |
| all $`n`$-th roots | the $`n`$-th root of $`r`$, and $`\frac{\theta}{n}`$ with steps of $`\frac{360^\circ}{n}`$ |

## Practice

Two from each unit. Take your time, and look back when you're stuck.

1. What is $`\sin 240^\circ`$, exactly?
2. A wheel with the radius 30 cm turns by 2 radians. How far does it roll, in centimeters?
3. What's the period of $`y = 3\cos 4x`$?
4. What's the highest value of $`y = 5\sin x + 12\cos x`$?
5. What is $`\cos 75^\circ`$, exactly?
6. Simplify $`\frac{1 - \cos^2 x}{\sin x}`$.
7. What is $`\cos^{-1} \left(-\frac{1}{2}\right)`$, in radians?
8. Solve $`2\sin x = 1`$ for $`0 \le x < 2\pi`$.
9. In a triangle, $`a = 7`$, $`b = 8`$ and $`C = 120^\circ`$. How long is $`c`$?
10. In a triangle, $`a = 7`$, $`b = 8`$ and $`C = 30^\circ`$. What is its area?
11. What's the angle between the vectors $`(1, 2)`$ and $`(3, 1)`$, in degrees?
12. What is $`(1 - i)^6`$?

:::solution Answers
1. $`-\frac{\sqrt{3}}{2}`$
2. $`60`$, the radius times the angle.
3. $`\frac{\pi}{2}`$
4. $`13`$. Together they're one wave with the amplitude $`\sqrt{5^2 + 12^2}`$.
5. $`\frac{\sqrt{6} - \sqrt{2}}{4}`$, from $`\cos(45^\circ + 30^\circ)`$.
6. $`\sin x`$
7. $`\frac{2\pi}{3}`$
8. $`x = \frac{\pi}{6} \text{ or } x = \frac{5\pi}{6}`$
9. $`13`$, because $`49 + 64 + 56 = 169`$.
10. $`14`$, from $`\frac{1}{2} \cdot 7 \cdot 8 \cdot \frac{1}{2}`$.
11. $`45^\circ`$. The dot product is 5, and the lengths are $`\sqrt{5}`$ and $`\sqrt{10}`$.
12. $`8i`$. The size is $`(\sqrt{2})^6 = 8`$, and the angle is $`6 \cdot (-45^\circ) = -270^\circ`$.
:::

## Self-check

> [!CHECK]
> - Where is the point on the circle in each unit?
> - Which two laws do you need for a triangle without a right angle?
> - Why are angles added when complex numbers are multiplied?

## Checkpoint

You've finished trigonometry. Play the [Vectors and polar form](/decks/vectors-and-polar-form) deck, where you type the answers, [Endless vectors](/decks/generate:vectors) for new numbers on every run, and the [Trigonometry quiz](/decks/trigonometry-quiz) across all six units.

There's a secret left in this unit. Angles **add** when numbers are multiplied. You know another thing that does that: exponents, in $`2^a \cdot 2^b = 2^{a + b}`$. That's no accident. With the number $`e`$ from algebra 2 and angles in radians, $`\cos\theta + i\sin\theta`$ really **is** a power, and it's written $`e^{i\theta}`$. To see why, you need calculus.
