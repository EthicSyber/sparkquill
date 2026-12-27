---
title: "TR10: One gives the others"
group: "Unit 1: Angles and the unit circle"
summary: The point lies on the circle. So the sine and the cosine can't change without each other.
---
## What you'll learn

- the most used formula of trigonometry
- how to get from one value to all the others
- where the sign comes from

## The circle has an equation

The unit circle is the set of all points with the distance 1 from the origin: $`x^2 + y^2 = 1`$ ([GE66](/tracks/geometry/ge66-the-equation-of-a-circle)). Our point has $`x = \cos \theta`$ and $`y = \sin \theta`$. So for **every** angle:

```math
\sin^2 \theta + \cos^2 \theta = 1
```

$`\sin^2 \theta`$ is short for $`(\sin \theta)^2`$: first the sine, then the square. This is the theorem of Pythagoras, written with angles. It's called the **Pythagorean identity**.

*Try it at 60°:*

```math
\sin^2 60^\circ + \cos^2 60^\circ = \frac{3}{4} + \frac{1}{4} = 1
```

## From the sine to the cosine

*$`\sin \theta = \frac{3}{5}`$, and $`\theta`$ is in the second quadrant. What is $`\cos \theta`$?* Put it in and solve:

```math
\begin{aligned}
\cos^2 \theta &= 1 - \frac{9}{25} = \frac{16}{25} \\
\cos \theta &= \frac{4}{5} \text{ or } -\frac{4}{5}
\end{aligned}
```

The equation gives you the size. The **quadrant** gives you the sign: on the left the cosine is negative, so $`\cos \theta = -\frac{4}{5}`$.

Then the others follow without any thinking:

```math
\tan \theta = \frac{3}{5} \div \left(-\frac{4}{5}\right) = -\frac{3}{4}
```

And turned over: $`\sec \theta = -\frac{5}{4}`$, $`\csc \theta = \frac{5}{3}`$ and $`\cot \theta = -\frac{4}{3}`$.

> [!PITFALL]
> Without the quadrant there are two answers. A level line at the height $`\frac{3}{5}`$ meets the circle twice.

## With a triangle

You can also draw it. The sine is opposite over hypotenuse, so draw a right triangle with 3 opposite and 5 as its hypotenuse. The third side is 4. Read off the sizes, and put the signs in by the quadrant.

This is the best way when the **tangent** is given. *$`\tan \theta = \frac{5}{12}`$, in the third quadrant.* The legs are 5 and 12, so the hypotenuse is $`\sqrt{5^2 + 12^2} = 13`$. In the third quadrant, both are negative:

```math
\sin \theta = -\frac{5}{13} \qquad \cos \theta = -\frac{12}{13}
```

## Two more of the same kind

Divide the whole identity by $`\cos^2 \theta`$, or by $`\sin^2 \theta`$:

```math
\tan^2 \theta + 1 = \sec^2 \theta \qquad 1 + \cot^2 \theta = \csc^2 \theta
```

You don't have to learn them. You can make them in one line.

*$`\tan \theta = 2`$, in the first quadrant. What is $`\cos \theta`$?* $`\sec^2 \theta = 2^2 + 1 = 5`$, so $`\cos^2 \theta = \frac{1}{5}`$ and

```math
\cos \theta = \frac{1}{\sqrt{5}} = \frac{\sqrt{5}}{5}
```

> [!NOTE]
> An **identity** is an equation that's true for every number you may put in. There'll be a whole unit about them. $`\sin \theta = \cos \theta`$ isn't one. It's only true for some angles, such as 45°.

## Practice

1. $`\sin \theta = \frac{5}{13}`$, first quadrant. What is $`\cos \theta`$?
2. $`\cos \theta = \frac{4}{5}`$, fourth quadrant. What is $`\sin \theta`$?
3. $`\sin \theta = -\frac{8}{17}`$, third quadrant. What is $`\cos \theta`$?
4. The same angle as in 3: what is $`\tan \theta`$?
5. $`\cos \theta = \frac{1}{3}`$, first quadrant. What is $`\sin \theta`$?
6. $`\tan \theta = -\frac{3}{4}`$, second quadrant. What is $`\sin \theta`$?
7. $`\tan \theta = 3`$, third quadrant. What is $`\cos \theta`$?
8. $`\sec \theta = \frac{25}{7}`$, fourth quadrant. What is $`\sin \theta`$?
9. What is $`\sin^2 17^\circ + \cos^2 17^\circ`$?
10. Is there an angle with $`\sin \theta = \frac{1}{2}`$ and $`\cos \theta = \frac{1}{2}`$?

:::solution Answers
1. $`\frac{12}{13}`$
2. $`-\frac{3}{5}`$
3. $`-\frac{15}{17}`$
4. $`\frac{8}{15}`$. Two negative numbers give a positive one.
5. $`\frac{2\sqrt{2}}{3}`$, from $`\sqrt{1 - \frac{1}{9}} = \sqrt{\frac{8}{9}}`$.
6. $`\frac{3}{5}`$. The hypotenuse is 5, and above the axis the sine is positive.
7. $`-\frac{\sqrt{10}}{10}`$. The hypotenuse is $`\sqrt{10}`$, and $`\frac{1}{\sqrt{10}} = \frac{\sqrt{10}}{10}`$.
8. $`-\frac{24}{25}`$. The cosine is $`\frac{7}{25}`$.
9. $`1`$. It's 1 for every angle.
10. No. The squares would add up to $`\frac{1}{4} + \frac{1}{4} = \frac{1}{2}`$, and it has to be 1.
:::

## Self-check

> [!CHECK]
> - Which theorem is behind $`\sin^2 \theta + \cos^2 \theta = 1`$?
> - Why isn't $`\sin \theta`$ alone enough to know $`\cos \theta`$?
> - What does the word identity mean?

## Checkpoint

The circle has many mirrors, and each of them is a formula you don't have to learn: [TR11](/tracks/trigonometry/tr11-mirrors-and-turns).
