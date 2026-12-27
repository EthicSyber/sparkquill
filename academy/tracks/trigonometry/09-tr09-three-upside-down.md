---
title: "TR9: Three upside down"
group: "Unit 1: Angles and the unit circle"
summary: Secant, cosecant and cotangent are the old three, turned upside down.
---
## What you'll learn

- what secant, cosecant and cotangent are
- how to find their values
- where they have none

## One over

Three sides make six ratios. Three of them have the names you know. Turn those upside down, and you have the other three:

| Name | Is | In a triangle | On the unit circle |
|---|---|---|---|
| **secant** | $`\sec \theta = \frac{1}{\cos \theta}`$ | hypotenuse over adjacent | $`\frac{1}{x}`$ |
| **cosecant** | $`\csc \theta = \frac{1}{\sin \theta}`$ | hypotenuse over opposite | $`\frac{1}{y}`$ |
| **cotangent** | $`\cot \theta = \frac{\cos \theta}{\sin \theta}`$ | adjacent over opposite | $`\frac{x}{y}`$ |

> [!PITFALL]
> The names cross over. The **s**ecant belongs to the **c**osine, and the **c**osecant to the **s**ine. Each pair has exactly one "co".

Why bother? They save fractions. $`\frac{5}{\cos \theta}`$ is $`5 \sec \theta`$, and in calculus that will be shorter to work with. For calculating, you can always go back to sine and cosine.

## Find the value

First the old one, then turn it over.

*$`\sec 60^\circ`$:* the cosine is $`\frac{1}{2}`$, so the secant is 2.

*$`\csc \frac{5\pi}{4}`$:* the sine is $`-\frac{\sqrt{2}}{2}`$. Turned over, that's

```math
\csc \frac{5\pi}{4} = -\frac{2}{\sqrt{2}} = -\sqrt{2}
```

*$`\cot 120^\circ`$:* use the cosine over the sine.

```math
\cot 120^\circ = -\frac{1}{2} \div \frac{\sqrt{3}}{2} = -\frac{1}{\sqrt{3}} = -\frac{\sqrt{3}}{3}
```

A number and one over it have the same sign. So each of the three is positive exactly where its partner is.

## Where there's none

Nothing divided by 0 has a value. So the secant is missing where the cosine is 0, and the cosecant and the cotangent where the sine is 0:

| | No value at |
|---|---|
| $`\sec`$ and $`\tan`$ | $`\frac{\pi}{2} + n\pi`$ |
| $`\csc`$ and $`\cot`$ | $`n\pi`$ |

$`\cot \frac{\pi}{2}`$ does have a value, although $`\tan \frac{\pi}{2}`$ has none: $`\frac{0}{1} = 0`$. That's why the cotangent is better defined as $`\frac{\cos \theta}{\sin \theta}`$ than as $`\frac{1}{\tan \theta}`$.

Sine and cosine are never larger than 1. Turned over, they're never **smaller** than 1: $`\sec \theta`$ is at least 1 or at most -1, and never $`\frac{1}{2}`$.

## Shorten with them

*Write $`\sin \theta \cdot \sec \theta`$ as one function:*

```math
\sin \theta \cdot \sec \theta = \sin \theta \cdot \frac{1}{\cos \theta} = \frac{\sin \theta}{\cos \theta} = \tan \theta
```

> **When you're stuck, write everything with sine and cosine.** It nearly always helps.

> [!PITFALL]
> $`\sec \theta`$ isn't $`\cos^{-1} \theta`$. The -1 after a function's name means the way back ([GE40](/tracks/geometry/ge40-find-an-angle)), and that's another question entirely.

## Practice

1. What is $`\csc 30^\circ`$?
2. What is $`\sec 45^\circ`$?
3. What is $`\cot \frac{\pi}{3}`$?
4. What is $`\sec \pi`$?
5. What is $`\csc \frac{4\pi}{3}`$?
6. What is $`\cot \frac{3\pi}{4}`$?
7. $`\cos \theta = -\frac{2}{7}`$. What is $`\sec \theta`$?
8. Has $`\csc 180^\circ`$ a value?
9. Write $`\cos \theta \cdot \csc \theta`$ as one function.
10. Write $`\tan \theta \cdot \cos \theta`$ as one function.

:::solution Answers
1. $`2`$
2. $`\sqrt{2}`$
3. $`\frac{\sqrt{3}}{3}`$
4. $`-1`$
5. $`-\frac{2\sqrt{3}}{3}`$, from $`-\frac{2}{\sqrt{3}}`$.
6. $`-1`$
7. $`-\frac{7}{2}`$
8. No, because $`\sin 180^\circ = 0`$.
9. $`\cot \theta`$, because it's $`\frac{\cos \theta}{\sin \theta}`$.
10. $`\sin \theta`$. The cosine cancels.
:::

## Self-check

> [!CHECK]
> - Which function belongs to the secant?
> - Why can't a cosecant be $`\frac{1}{3}`$?
> - Where do the cotangent and the cosecant have no value?

## Checkpoint

Six functions, and yet one of them is enough to know them all: [TR10](/tracks/trigonometry/tr10-one-gives-the-others).
