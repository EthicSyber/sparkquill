---
title: "ST81: A line through the cloud"
group: "Unit 6: Connections"
summary: Lay a ruler through the dots, and it starts to talk.
---
## What you'll learn

- how to draw a line through a cloud, and find its equation
- what its slope says in words
- how to predict with it

## By eye

Nobody can stop you from laying a ruler through the dots. A good line has a balance: about as many dots above it as below, all along the way. Try it.

```graph
alt: The eight dots of the ice cream stand, and a line through two points that you can drag. At first, the line is far too flat.
title: Put the line where it belongs
x: 13..32
y: -8..95
drag A = (15, 45) step 0.5
drag B = (31, 60) step 0.5
line A B
scatter (16, 34) (18, 38) (20, 50) (22, 49) (24, 61) (26, 65) (28, 77) (30, 82)
show "slope" = (B_y - A_y)/(B_x - A_x)
```

Did you get a slope of about 3.5? Then you've got a good eye.

## The equation

Say your line goes through (17, 36) and (29, 78). You know how to find its slope from [AL14](/tracks/algebra/al14-find-the-line):

```math
m = \frac{78 - 36}{29 - 17} = \frac{42}{12} = 3.5
```

Put one of the points in, and you get the height at 0: $`36 - 3.5 \cdot 17 = -23.5`$. So the line is

```math
\hat{y} = 3.5x - 23.5
```

The little hat on the $`y`$ means: that's what the **line** says, and not what was really sold. You read it as "y hat".

## What the slope says

> **The slope tells you how much y changes on average if x is 1 larger.**

Here: with every degree, the stand sells about 3.5 ice creams more. That's a sentence that the owner can use. Always say it with both units: ice creams **per degree**.

And the -23.5? That's what the line says for 0 degrees. Nobody sells -23.5 ice creams. The line was made for days between 16 and 30 degrees, and out there it doesn't mean anything. Often, the height at 0 is only there to put the line in the right place.

## Predict

Tomorrow will have 25 degrees. How much ice cream should they make?

```math
\hat{y} = 3.5 \cdot 25 - 23.5 = 64
```

About 64. There was never a day with 25 degrees in the list, and still you've got a good answer. That's what the line is for.

> [!PITFALL]
> A line is not a promise. On the day with 22 degrees, it says 53.5, and the stand sold 49. The line gives you the middle of what usually happens.

> [!TIP]
> [`line((17, 36), (29, 78))`](/math#line%28%2817%2C%2036%29%2C%20%2829%2C%2078%29%29) finds the line through two points, with all the steps.

## Practice

A line goes through (2, 11) and (6, 23).

1. What's its slope?
2. What's its height at 0?
3. What does it say for $`x = 4`$?
4. What does it say for $`x = 7`$?

A taxi ride of $`x`$ kilometers takes about $`\hat{y} = 2x + 10`$ minutes.

5. How long does a ride of 20 km take?
6. How many minutes more do 4 km more take?

The height of a child between 2 and 10 is about $`\hat{y} = 6x + 80`$ centimeters, if $`x`$ is the age in years.

7. What does the line say for a person who is 15?
8. Is that further than the line was made for?

Think it through.

9. A line through a cloud is flat. If $`x`$ is 1 larger, how much does $`\hat{y}`$ change?

:::solution Answers
1. 3
2. 5
3. 17
4. 26
5. 50
6. 8
7. 170
8. Yes
9. 0
:::

## Self-check

> [!CHECK]
> - What makes a line through a cloud a good one?
> - What does the slope say, in words?
> - What does the hat on the y mean?

## Checkpoint

Your ruler and my ruler don't give the same line. Before you can say which one is better, you need a number for how well two lists go together. [ST82](/tracks/statistics/st82-moving-together).
