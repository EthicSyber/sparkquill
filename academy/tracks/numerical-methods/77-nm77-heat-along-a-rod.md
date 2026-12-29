---
title: "NM77: Heat along a rod"
group: "Unit 5: Simulating motion"
summary: Each place looks at its two neighbors. That's enough to simulate heat.
---
## What you'll learn

- how to simulate something that spreads in space
- the simple rule with the numbers 1, −2 and 1
- why the step in time depends on the step in space

## Many places

Hold one end of an iron rod in a fire. The heat creeps along the rod. Now the state isn't one number or two. It's a whole curve: the temperature at **every** place.

A computer can't do every place. So cut the rod into pieces, and keep one temperature for each. That's a state with many numbers, and the rule only needs the neighbors.

## The rule

Heat flows from warm to cold, and the larger the difference, the faster. So a place gets heat from both neighbors:

```math
b_{\text{new}} = b + r \cdot (a - b) + r \cdot (c - b) = b + r \cdot (a - 2b + c)
```

$`a`$ and $`c`$ are the neighbors, and $`r`$ is the share that flows in one step. You know the bracket from [NM49](/tracks/numerical-methods/nm49-the-bend-from-three-points). It's the bend of the curve, with the numbers 1, −2 and 1. So:

- **in a dip**, it gets warmer
- **on a bump**, it gets colder
- **on a straight line**, nothing changes

That's the **heat equation**. The same rule works for a smell in a room, for ink in water, and for blurring a photo.

*A place has 40 degrees, its neighbors have 0 and 100, and $`r = 0.25`$.* It changes by $`0.25 \cdot (0 - 80 + 100) = 5`$, so it now has 45 degrees.

## Watch it creep

A rod has 5 places. The left end is held at 100 degrees, and everything else starts at 0. With $`r = \frac{1}{4}`$:

| Step | | | | | |
|---|---|---|---|---|---|
| 0 | 100 | 0 | 0 | 0 | 0 |
| 1 | 100 | 25 | 0 | 0 | 0 |
| 2 | 100 | 37.5 | 6.25 | 0 | 0 |
| many | 100 | 75 | 50 | 25 | 0 |

In the end, it's a straight line between the two ends. A line has no bend, so nothing changes any more. Here's a longer rod whose right end is held at 20 degrees:

```graph
alt: The temperature along a rod with nine places, at four times. At first, only the left end is hot. Then the heat creeps to the right, and in the end, there's a straight line from 100 to 20.
title: After 3, 20 and 60 steps, and in the end
x: -0.3..8.5
y: -6..110
xstep: 1
ystep: 20
segment (0, 100) (1, 45.3125)
segment (1, 45.3125) (2, 12.5)
segment (2, 12.5) (3, 1.5625)
segment (3, 1.5625) (4, 0)
segment (4, 0) (5, 0.3125)
segment (5, 0.3125) (6, 2.5)
segment (6, 2.5) (7, 9.0625)
segment (7, 9.0625) (8, 20)
segment (0, 100) (1, 75.987)
segment (1, 75.987) (2, 54.4331)
segment (2, 54.4331) (3, 37.2232)
segment (3, 37.2232) (4, 25.3094)
segment (4, 25.3094) (5, 18.6617)
segment (5, 18.6617) (6, 16.4674)
segment (6, 16.4674) (7, 17.4255)
segment (7, 17.4255) (8, 20)
segment (0, 100) (1, 87.1859)
segment (1, 87.1859) (2, 74.8008)
segment (2, 74.8008) (3, 63.208)
segment (3, 63.208) (4, 52.6497)
segment (4, 52.6497) (5, 43.2105)
segment (5, 43.2105) (6, 34.8044)
segment (6, 34.8044) (7, 27.1885)
segment (7, 27.1885) (8, 20)
dashed line (0, 100) (8, 20)
text (1.05, 20) "3"
text (2.5, 27) "20"
text (3.1, 47) "60"
```

## The limit

Write the rule a bit differently:

```math
b_{\text{new}} = (1 - 2r) \cdot b + r \cdot a + r \cdot c
```

For $`r \le \frac{1}{2}`$, that's a **mix** of three old temperatures. A mix can never be hotter than the hottest one. All is well.

For $`r > \frac{1}{2}`$, the number in front of $`b`$ is negative. A hot place then makes itself ice cold in the next step. With $`r = 1`$, the temperatures 0, 100, 0 give −100 in the middle, and soon there are thousands of degrees. This is the same trouble as in [NM74](/tracks/numerical-methods/nm74-too-stiff).

What's $`r`$? It's $`\frac{k h}{d^2}`$, with the step in time $`h`$, the distance of the places $`d`$ and a number $`k`$ for the material. So if you want the places **twice as close**, you need steps that are **four times shorter**. Twice as many places and four times as many steps: eight times the work. That's why people use backward steps for heat. They're safe for every $`r`$.

> [!PITFALL]
> Use only **old** temperatures for all places of a step. If you overwrite them from left to right, the heat runs faster to the right than to the left.

> [!TIP]
> `heatrod([100, 0, 0, 0, 0], 1/4, 4)` ([try it](/math#heatrod%28%5B100%2C%200%2C%200%2C%200%2C%200%5D%2C%201%2F4%2C%204%29)) shows the first steps. Try the share 1 to see it explode.

## Practice

1. A place has 40 degrees, its neighbors have 20 and 80, and $`r = 0.25`$. What's its new temperature?
2. What is it with $`r = 0.5`$?
3. The places have 100, 0, 0 and 0 degrees, and $`r = 0.1`$. The ends stay. What's the second place after one step?
4. What's the third place after two steps?
5. The ends have 100 and 20 degrees, and there are three places in between. Which temperatures do they have in the end?
6. The temperatures are 10, 20, 30. How does the middle change?
7. Is $`r = 0.6`$ safe?
8. The places are 3 times as close. How many times shorter must the steps be?
9. How many times as much work is that, with 3 times as many places?

:::solution Answers
1. $`45`$. $`40 + 0.25 \cdot (20 - 80 + 80) = 45`$
2. $`50`$. $`40 + 0.5 \cdot 20 = 50`$. That's the mean of the neighbors.
3. $`10`$. $`0 + 0.1 \cdot 100 = 10`$
4. $`1`$. It gets $`0.1 \cdot 10`$ from its left neighbor.
5. $`80`$, $`60`$ and $`40`$. They're on a line.
6. It doesn't. There's no bend.
7. No. It must be at most 0.5.
8. $`9`$. The distance is squared.
9. $`27`$. $`3 \cdot 9 = 27`$
:::

## Self-check

> [!CHECK]
> - What does a place need to know for its next temperature?
> - Why does nothing change on a straight line?
> - What happens if the share is larger than one half?
