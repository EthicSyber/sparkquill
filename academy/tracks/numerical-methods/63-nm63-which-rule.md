---
title: "NM63: Which rule?"
group: "Unit 4: Slopes and areas from numbers"
summary: A few questions tell you which rule to take for a slope or an area.
---
## What you'll learn

- which questions to ask first
- which rule fits which problem
- how to check a slope or an area

## Four questions

1. **Do you have a table or a function?** With a table, you can't choose the places.
2. **Are the values exact?** Noise ruins slopes, but it hardly hurts areas.
3. **Is the curve smooth?** Look for corners, walls and needles, and cut there.
4. **How many letters are there?** Up to three or four, a grid is fine.

## Slopes

| You have | Take | Lesson |
|---|---|---|
| A function | Both sides, with a step that isn't too small | [NM48](/tracks/numerical-methods/nm48-look-both-ways) |
| A function that has to be very exact | Two or three steps, and mix | [NM53](/tracks/numerical-methods/nm53-two-poor-guesses) |
| A table | Both sides, and three points at the edge | [NM51](/tracks/numerical-methods/nm51-at-the-edge) |
| Noisy values | A large step, or fit a curve first | [NM52](/tracks/numerical-methods/nm52-noise-eats-slopes) |
| You need the bend | 1, −2, 1 | [NM49](/tracks/numerical-methods/nm49-the-bend-from-three-points) |

And if you know the formula of the function, use the rules of calculus. Then there's no step at all.

## Areas

| You have | Take | Lesson |
|---|---|---|
| A table with uneven steps | Trapezoids | [NM54](/tracks/numerical-methods/nm54-areas-from-a-table) |
| A table with even steps and smooth values | Simpson | [NM56](/tracks/numerical-methods/nm56-two-parts-and-one-part) |
| A smooth function | Romberg or Gauss | [NM57](/tracks/numerical-methods/nm57-halve-mix-repeat), [NM58](/tracks/numerical-methods/nm58-choose-your-places) |
| A function with a difficult spot | Short pieces there | [NM59](/tracks/numerical-methods/nm59-work-where-its-hard) |
| A corner, a wall or no end | Cut, or take a new letter | [NM60](/tracks/numerical-methods/nm60-endless-ranges-and-walls) |
| Many letters | Darts | [NM62](/tracks/numerical-methods/nm62-throw-darts) |

## Four functions, four rules

Here's the error if every rule may look at **five** heights:

| Rule | $`e^{-x^2}`$ from 0 to 1 | $`\sqrt{x}`$ from 0 to 1 | $`\frac{1}{1 + 25x^2}`$ from −1 to 1 | $`(\sin x)^2`$ from 0 to π |
|---|---|---|---|---|
| Trapezoids | $`0.0038`$ | $`0.023`$ | $`0.108`$ | $`0`$ |
| Middles | $`0.0012`$ | $`0.0046`$ | $`0.058`$ | $`0`$ |
| Simpson | $`0.000031`$ | $`0.010`$ | $`0.019`$ | $`0`$ |
| Gauss | $`0.000000006`$ | $`0.00063`$ | $`0.158`$ | $`0.000048`$ |

- For the smooth function, Gauss is a million times better than the trapezoids.
- At the steep start of the root, everybody has trouble.
- Runge's function from [NM37](/tracks/numerical-methods/nm37-more-points-more-trouble) is too wild for five heights. Whoever wins here is just lucky.
- The last one is a surprise. Over a **full wave**, the simple trapezoids are perfect. All their errors cancel. That's why they're used for sounds and other things that repeat.

## Check it

- **Halve the step**, and compare. The change tells you how good the first result was.
- **Try it on something you know**, such as $`x^2`$ or a constant.
- **Estimate it roughly:** the area must be between the lowest and the highest height, times the width.
- **Look at the unit.** A slope is "per" something, and an area is "times" something.

> [!PITFALL]
> Ten digits on the screen aren't ten right digits. Without a second result to compare with, you don't know how many are right.

> [!TIP]
> `arearace(e^(-x^2), 0, 1, 5)` ([try it](/math#arearace%28e%5E%28-x%5E2%29%2C%200%2C%201%2C%205%29)) makes one column of the table. Try it with your own function.

## Practice

Which one do you take? Choose from: both sides, trapezoids, Gauss, darts, new letter, cut.

1. A patient's blood was tested after 0, 1, 2, 5 and 12 hours. You need the area below the values.
2. A function is smooth, and each height takes an hour to compute. You need its area.
3. An average over all positions of 12 particles.
4. A function has a corner at 0.7, and you need its area from 0 to 1.
5. You need the area below $`\frac{e^x}{\sqrt{x}}`$ from 0 to 1.
6. A radar measures a plane's position every second. You need its speed in the middle of the flight.
7. A height is always between 2 and 5, and the range is 4 long. What's the largest possible area?
8. An area is 6.4 with a step and 6.1 with half of it, and the order is 2. What's the best guess?
9. How many heights does Gauss need to be exact for $`x^5`$?

:::solution Answers
1. Trapezoids. The steps are uneven, and you can't choose the places.
2. Gauss. It gets the most out of each height.
3. Darts. There are 36 letters.
4. Cut it at 0.7, and use a good rule for each part.
5. A new letter, $`x = u^2`$. Then it's $`2e^{u^2}`$.
6. Both sides, with a step that isn't too short, because the radar is noisy.
7. $`20`$. $`4 \cdot 5`$
8. $`6`$. $`\frac{24.4 - 6.4}{3}`$
9. $`3`$. $`2 \cdot 3 - 1 = 5`$
:::

## Self-check

> [!CHECK]
> - Which question comes first?
> - Which rule is perfect for a full wave?
> - Name two ways to check an area without knowing the true value.

## Checkpoint

That's the fourth unit. You can take a curve apart into slopes, and put it back together as an area. Now turn it around: you know the slope at every moment, and you want the curve. Where will the planet be tomorrow? How fast does an epidemic spread? That's unit 5.
