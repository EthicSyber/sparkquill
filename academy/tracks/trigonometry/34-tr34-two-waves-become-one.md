---
title: "TR34: Two waves become one"
group: "Unit 3: Identities"
summary: Add a sine and a cosine with the same period, and you get one wave. It's higher, and it starts somewhere else.
---
## What you'll learn

- how to write $`a\sin x + b\cos x`$ as one wave
- how to find its largest value without a graph
- how headphones cancel noise

## Try it

Choose how much sine and how much cosine you take. Whatever you do, the sum is a plain wave:

```graph
alt: A sine wave with the height a, a cosine wave with the height b, both dashed, and their sum. Sliders change a and b. The sum is always one plain wave with the same period, and its amplitude is shown.
title: y = a sin(x) + b cos(x)
x: -0.5..10
y: -7..7
xstep: pi/2
ystep: 1
slider a = 3 (-4..4 step 1)
slider b = 4 (-4..4 step 1)
dashed curve (t, a*sin(t)) for t in -0.5..10
dashed curve (t, b*cos(t)) for t in -0.5..10
y = a*sin(x) + b*cos(x)
show "Amplitude of the sum" = sqrt(a^2 + b^2)
```

With 3 and 4, the amplitude is 5. That should remind you of a triangle.

## Why it works

Take the finished wave and pull it apart, with the sine of a sum from [TR28](/tracks/trigonometry/tr28-sums-of-angles). Its amplitude is $`r`$, and it's moved by the angle $`\theta`$:

```math
r\sin(x + \theta) = r\cos\theta \sin x + r\sin\theta \cos x
```

Compare it with $`a\sin x + b\cos x`$. The two are the same if $`a = r\cos\theta`$ and $`b = r\sin\theta`$. But that's just a point on a circle with the radius $`r`$: $`(a, b)`$ is $`a`$ across and $`b`$ up.

> **$`a\sin x + b\cos x = r\sin(x + \theta)`$**, where $`r = \sqrt{a^2 + b^2}`$ is the distance of the point $`(a, b)`$ from the origin, and $`\theta`$ is its angle.

## An example

*Write $`\sin x + \sqrt{3}\cos x`$ as one wave.* The point is $`(1, \sqrt{3})`$. Its distance is $`\sqrt{1 + 3} = 2`$. The tangent of its angle is $`\sqrt{3}`$, and it's in the first quadrant, so the angle is $`\frac{\pi}{3}`$:

```math
\sin x + \sqrt{3}\cos x = 2\sin\left(x + \frac{\pi}{3}\right)
```

Check it at $`x = 0`$: on the left $`\sqrt{3}`$, and on the right $`2 \cdot \frac{\sqrt{3}}{2}`$. It fits.

> [!PITFALL]
> Look at the **quadrant** of the point before you trust the tangent. For $`-\sin x + \cos x`$, the point is $`(-1, 1)`$. The tangent is $`-1`$, but the angle is $`\frac{3\pi}{4}`$, not $`-\frac{\pi}{4}`$.

## The largest value

*How large can $`5\sin x + 12\cos x`$ get?* Not 17, because the two never reach their tops at the same time. It's one wave with the amplitude

```math
\sqrt{5^2 + 12^2} = \sqrt{169} = 13
```

So it's between -13 and 13.

## Silence from noise

Two waves with the same period and the same height can also cancel each other out:

```math
\sin x + \sin(x + \pi) = \sin x - \sin x = 0
```

That's what headphones with noise cancelling do. A microphone picks up the noise, and the speaker adds the same wave, half a period later. What reaches your ear is almost nothing.

> [!TIP]
> `onewave(5sin(x) + 12cos(x))` puts two waves together in the [math tools](/math#onewave%285sin%28x%29%20%2B%2012cos%28x%29%29).

## What you have now

| Formula | What it's for |
|---|---|
| $`\sin(a + b) = \sin a \cos b + \cos a \sin b`$ | sums and exact values |
| $`\cos(a + b) = \cos a \cos b - \sin a \sin b`$ | the same for the cosine |
| $`\sin 2x = 2\sin x \cos x`$ | products of sine and cosine |
| $`\cos 2x = 1 - 2\sin^2 x = 2\cos^2 x - 1`$ | squares |
| $`\sin a \cos b = \dfrac{\sin(a + b) + \sin(a - b)}{2}`$ | products of waves |

If you remember only the first two, you can work out all the others in a minute.

## Practice

1. What's the amplitude of $`y = 8\sin x + 6\cos x`$?
2. What's the largest value of $`y = 2\sin x - 5\cos x`$? Give the exact value.
3. Write $`\sin x + \cos x`$ as one wave, with a sine.
4. Write $`\sqrt{3}\sin x + \cos x`$ as one wave, with a sine.
5. Write $`\sin x - \cos x`$ as one wave, with a sine.
6. Write $`-\sin 2x + \cos 2x`$ as one wave, with a sine.
7. What's the largest value of $`y = 3\sin x + 4\cos x + 10`$?
8. For which positive $`b`$ does $`y = 9\sin x + b\cos x`$ have the amplitude 15?
9. What is $`\sin x + \sin\left(x + \frac{2\pi}{3}\right) + \sin\left(x + \frac{4\pi}{3}\right)`$?

:::solution Answers
1. $`10`$
2. $`\sqrt{29}`$, from $`\sqrt{4 + 25}`$.
3. $`\sqrt{2}\sin\left(x + \frac{\pi}{4}\right)`$
4. $`2\sin\left(x + \frac{\pi}{6}\right)`$
5. $`\sqrt{2}\sin\left(x - \frac{\pi}{4}\right)`$, with the point $`(1, -1)`$.
6. $`\sqrt{2}\sin\left(2x + \frac{3\pi}{4}\right)`$, with the point $`(-1, 1)`$. The factor 2 stays inside.
7. $`15`$, because the wave with the amplitude 5 swings around 10.
8. $`12`$, because $`\sqrt{81 + 144} = 15`$.
9. $`0`$. That's why three-phase power needs no current in the return wire when all three phases carry the same load.
:::

## Self-check

> [!CHECK]
> - What do $`a`$ and $`b`$ have to do with a point?
> - Why isn't the largest value $`a + b`$?
> - When do two waves cancel each other out?

## Checkpoint

That's unit 3. Test yourself with [Identities](/decks/identities), where you type the answers, or practice without end with [Endless identities](/decks/generate:identities).
