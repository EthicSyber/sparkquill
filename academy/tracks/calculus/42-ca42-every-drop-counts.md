---
title: "CA42: Every drop counts"
group: "Unit 3: Integrals"
summary: Add up a rate, and you get how much has changed.
---
## What you'll learn

- what the integral of a rate means
- the difference between how far you went and how far away you are
- how to read the units

## The net change

If $`f`$ is a rate, "something per second", then $`f(t)\,dt`$ is what comes in during one tiny moment. The integral adds up all the moments:

```math
\int_a^b F'(t) \, dt = F(b) - F(a)
```

It's the fundamental theorem again, read as a sentence: **the integral of a rate is the net change**. The units tell you the same. Liters per minute times minutes are liters.

*Water runs into a tank at $`r(t) = 6t - t^2`$ liters per minute. How much comes in during the first 3 minutes?*

```math
\int_0^3 (6t - t^2) \, dt = \left[3t^2 - \frac{t^3}{3}\right]_0^3 = 27 - 9 = 18
```

That's 18 liters. If there were already 10 liters in the tank, there are now $`10 + 18 = 28`$. The integral gives the change, not the level.

## How far, and how far away

Take a walk along a street with the velocity $`v(t) = t^2 - 4t + 3`$, in meters per second, from 0 to 4. Where $`v`$ is negative, you walk back.

```graph
alt: The velocity v = t squared minus 4t plus 3 from 0 to 4. From 0 to 1 and from 3 to 4 it is above the axis, with an area of 4/3 each. From 1 to 3 it is below the axis, with the area 4/3.
title: Forward, back, forward
x: -0.5..4.5
y: -2..4
xstep: 1
ystep: 1
y = x^2 - 4x + 3 for 0..4
area x^2 - 4x + 3 for 0..4
text (1, 1.7) "forward"
text (2, -1.4) "back"
text (3, 1.7) "forward"
```

- **How far away are you at the end?** Way back counts as negative, so take the integral: $`\int_0^4 v(t) \, dt = \frac{4}{3} - \frac{4}{3} + \frac{4}{3} = \frac{4}{3}`$. This is the **displacement**.
- **How far did you walk?** Now every step counts, so take the absolute value: $`\int_0^4 |v(t)| \, dt = \frac{4}{3} + \frac{4}{3} + \frac{4}{3} = 4`$. This is the **distance**.

For the distance, find the zeros of $`v`$ first, cut there, and add the sizes of the parts.

## Everywhere the same idea

| Rate | Integral |
|---|---|
| velocity, meters per second | displacement, meters |
| acceleration, meters per second per second | change of the velocity |
| flow, liters per minute | liters that came in |
| power, kilowatts | energy, kilowatt-hours |
| marginal cost, dollars per piece | cost of the additional pieces |
| growth, bacteria per hour | how many more there are |

The marginal cost from [CA28](/tracks/calculus/ca28-one-more) fits in, too. If piece number $`x`$ costs about $`C'(x)`$, then going from 100 to 200 pieces costs $`\int_{100}^{200} C'(x) \, dx`$ more. The fixed costs don't show up, because they don't change.

> [!PITFALL]
> Read the question. "How much is in the tank?" needs the amount at the start **plus** the integral. "How much came in?" is the integral alone.

> [!TIP]
> [`integrate(abs(t^2 - 4t + 3), 0, 4)`](/math#integrate%28abs%28t%5E2%20-%204t%20%2B%203%29%2C%200%2C%204%29) cuts at the zeros for you.

## Practice

1. $`v(t) = 6t`$ meters per second. How far do you get from $`t = 0`$ to $`t = 5`$?
2. $`v(t) = 4 - 2t`$. What's the displacement from 0 to 5?
3. And the distance in problem 2?
4. Oil leaks out at $`\dfrac{12}{t + 1}`$ liters per hour. How much is lost in the first 3 hours?
5. A tank holds 50 liters. Water flows in at $`3t^2`$ liters per minute. How much is in it after 2 minutes?
6. The marginal cost is $`C'(x) = 20 - 0.1x`$ dollars. How much more do 100 pieces cost than 0 pieces?
7. A culture grows at $`200e^{t}`$ bacteria per hour. How many are added during the first 2 hours?
8. $`v(t) = \cos t`$ from 0 to $`\pi`$. What are the displacement and the distance?

:::solution Answers
1. $`75`$ meters
2. $`-5`$
3. $`13`$, which is $`4 + 9`$.
4. $`12\ln 4`$ liters, about $`16.6`$.
5. $`58`$ liters
6. $`1500`$ dollars
7. $`200(e^2 - 1)`$, about $`1278`$.
8. The displacement is $`0`$, the distance is $`2`$.
:::

## Self-check

> [!CHECK]
> - What does the integral of a rate tell you?
> - When are displacement and distance the same?
> - How do the units help you?

## Checkpoint

Time to put it all side by side: [CA43](/tracks/calculus/ca43-both-questions).
