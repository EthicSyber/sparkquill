---
title: "GE39: Find a side"
group: "Unit 5: Right triangles"
summary: One angle and one side of a right triangle, and you can compute all the rest.
---
## What you'll learn

- how to choose between sine, cosine and tangent
- how to find a side with them
- how to measure heights with an angle

## Three questions

1. Which side do I **know**?
2. Which side do I **want**?
3. Which ratio has **both** in it?

*In a right triangle, $`A`$ is 35°, and the hypotenuse is 12 long. How long is the leg opposite $`A`$?*

```graph
alt: A right triangle with an angle of 35 degrees at A and a hypotenuse of 12. The leg opposite A is unknown.
grid: none
x: -1..11.6
y: -0.9..7.6
point A = (0, 0)
point C = (12*cos(35°), 0)
point B = (12*cos(35°), 12*sin(35°))
polygon A B C
angle A C B
angle C A B "35°"
text (4.2, 4.2) "12"
text (10.5, 3.4) "x"
```

You know the hypotenuse and want the opposite leg. That's the sine:

```math
\begin{aligned}
\sin 35^\circ &= \frac{x}{12} && \text{multiply by 12} \\
12 \cdot \sin 35^\circ &= x
\end{aligned}
```

The calculator says $`12 \cdot \sin 35^\circ \approx 6.88`$.

## When it's at the bottom

*$`A`$ is 50°, and the leg next to it is 8 long. How long is the hypotenuse?* Adjacent and hypotenuse: that's the cosine.

```math
\begin{aligned}
\cos 50^\circ &= \frac{8}{x} && \text{multiply by } x \\
x \cdot \cos 50^\circ &= 8 && \text{divide by } \cos 50^\circ \\
x &= \frac{8}{\cos 50^\circ}
\end{aligned}
```

That's $`\frac{8}{\cos 50^\circ} \approx 12.45`$.

> [!PITFALL]
> Check the size of your answer. The hypotenuse has to be longer than both legs. If you multiplied where you should have divided, you'd get 5.14, shorter than the leg, and that can't be.

## Heights

The angle between the level and your line of sight is the **angle of elevation**, when you look up. When you look down, it's the **angle of depression**.

*You stand 40 m from a tower and look up at its top at an angle of 32°. Your eyes are 1.7 m above the ground. How high is the tower?* You know the adjacent leg and want the opposite one, so it's the tangent:

```math
40 \cdot \tan 32^\circ \approx 24.99
```

That's the height above your **eyes**. Together it's $`24.99 + 1.7 = 26.69`$, so about 26.7 m.

*From a cliff 60 m high, you see a boat at an angle of depression of 18°. How far out is it?* The level at your eyes and the sea are parallel, so the boat sees you at the same 18° (alternate interior angles). The cliff is the opposite leg:

```math
\frac{60}{\tan 18^\circ} \approx 184.66
```

About 185 m.

> [!TIP]
> Round only at the end. If you round $`\tan 18^\circ`$ to 0.3 first, you get 200 m, and that's 15 m off.

## Any triangle

No right angle? Drop an altitude. *Two sides of a triangle are 10 and 7 long, with 48° between them. How high is it over the side of 10?* The altitude, the side of 7 and part of the base make a right triangle, so it's $`7 \cdot \sin 48^\circ \approx 5.2`$.

You'll need that in the unit about area.

## Practice

Round to two decimals. $`C`$ is the right angle.

1. $`\angle A`$ is 28°, and $`AB`$ is 15 long. How long is $`BC`$?
2. $`\angle A`$ is 28°, and $`AB`$ is 15 long. How long is $`AC`$?
3. $`\angle A`$ is 63°, and $`AC`$ is 4 long. How long is $`BC`$?
4. $`\angle A`$ is 41°, and $`BC`$ is 9 long. How long is $`AB`$?
5. $`\angle B`$ is 55°, and $`BC`$ is 6 long. How long is $`AC`$?
6. A kite flies on a line of 80 m at an angle of 52°. How many meters high is it?
7. A wheelchair ramp may rise at 4.8°. It has to climb 0.6 m. How many meters long is it?
8. From a tower of 45 m you see a car at an angle of depression of 25°. How many meters is it from the tower?
9. An isosceles triangle has two sides of 20 and an angle of 40° between them. How long is its base?

:::solution Answers
1. 7.04, because $`15 \cdot \sin 28^\circ \approx 7.04`$.
2. 13.24, because $`15 \cdot \cos 28^\circ \approx 13.24`$.
3. 7.85, because $`4 \cdot \tan 63^\circ \approx 7.85`$.
4. 13.72, because $`\frac{9}{\sin 41^\circ} \approx 13.72`$.
5. 8.57, because $`6 \cdot \tan 55^\circ \approx 8.57`$.
6. 63.04, because $`80 \cdot \sin 52^\circ \approx 63.04`$.
7. 7.17, because $`\frac{0.6}{\sin 4.8^\circ} \approx 7.17`$.
8. 96.5, because $`\frac{45}{\tan 25^\circ} \approx 96.5`$.
9. 13.68. The altitude cuts the angle in half, so half the base is $`20 \cdot \sin 20^\circ \approx 6.84`$, and $`2 \cdot 6.84 = 13.68`$.
:::

## Self-check

> [!CHECK]
> - Which three questions do you ask first?
> - When do you divide by the sine instead of multiplying?
> - Why is the angle of depression equal to the one at the boat?

## Checkpoint

And if you know two sides and want the angle? Then you read the table backwards: [GE40](/tracks/geometry/ge40-find-an-angle).
