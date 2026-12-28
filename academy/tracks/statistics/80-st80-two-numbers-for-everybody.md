---
title: "ST80: Two numbers for everybody"
group: "Unit 6: Connections"
summary: One dot for each day, and suddenly you see it.
---
## What you'll learn

- how to draw two lists as one picture
- the four things to look for in it
- which number goes on which axis

## Ice cream

A small ice cream stand writes down two numbers every day: how warm it is at noon, and how many ice creams it sells.

| Degrees (°C) | 16 | 18 | 20 | 22 | 24 | 26 | 28 | 30 |
|---|---|---|---|---|---|---|---|---|
| Sold | 34 | 38 | 50 | 49 | 61 | 65 | 77 | 82 |

Up to now, you've looked at one list at a time. The mean of the first list is 23 degrees, and the mean of the second one is 57 ice creams. Both are right, and both miss the point. The interesting thing is what happens **between** the lists.

So draw every day as **one** dot. The temperature says how far to the right it is, and the sales say how high.

```graph
alt: Eight dots, one for each day. They climb from 34 ice creams at 16 degrees to 82 at 30 degrees, almost in a line.
title: Ice creams and temperature
x: 13..32
y: -8..95
scatter (16, 34) (18, 38) (20, 50) (22, 49) (24, 61) (26, 65) (28, 77) (30, 82)
text (15.5, 90) "sold"
text (30, 5) "degrees"
```

This is a **scatter plot**. Now you can see it: the warmer the day, the more ice cream.

> **In a scatter plot, every person, day or thing is one dot. Its two numbers are its place.**

## Four things to look for

1. **Which way?** If the dots climb to the right, the connection is **positive**: more of one goes with more of the other. If they fall, it's **negative**. Warm days and hot chocolate, for example.
2. **What shape?** A line, a curve, or just a cloud?
3. **How close?** Do the dots lie almost on the line, or widely around it?
4. **Any strangers?** One dot far away from all the others is worth a question. Was it a holiday? A typo?

Compare these three clouds.

```graph
alt: A cloud of 24 dots. At first it leans up to the right. With the slider at 1, the dots lie on one line, at 0 there's no direction, and at -1 they fall on one line.
title: Move the slider: how closely does y follow x?
x: -3..3
y: -3..3
slider c = 0.6 (-1..1 step 0.1)
scatter (0.64, 0.64c + 1.40sqrt(1 - c^2)) (-1.67, -1.67c + 0.77sqrt(1 - c^2)) (-0.64, -0.64c + 0.26sqrt(1 - c^2)) (0.21, 0.21c - 0.98sqrt(1 - c^2)) (1.63, 1.63c + 0.58sqrt(1 - c^2)) (0.14, 0.14c + 0.31sqrt(1 - c^2)) (-1.54, -1.54c - 0.66sqrt(1 - c^2)) (0.46, 0.46c - 0.59sqrt(1 - c^2)) (-1.07, -1.07c + 1.07sqrt(1 - c^2)) (1.38, 1.38c - 0.32sqrt(1 - c^2)) (-0.12, -0.12c + 0.36sqrt(1 - c^2)) (1.94, 1.94c + 1.39sqrt(1 - c^2)) (0.01, 0.01c - 1.43sqrt(1 - c^2)) (-0.90, -0.90c + 1.56sqrt(1 - c^2)) (-1.35, -1.35c + 0.81sqrt(1 - c^2)) (-0.23, -0.23c - 0.66sqrt(1 - c^2)) (0.59, 0.59c - 0.89sqrt(1 - c^2)) (1.34, 1.34c - 1.09sqrt(1 - c^2)) (0.41, 0.41c + 0.86sqrt(1 - c^2)) (-0.61, -0.61c - 2.48sqrt(1 - c^2)) (0.64, 0.64c + 0.87sqrt(1 - c^2)) (-1.31, -1.31c + 0.03sqrt(1 - c^2)) (0.65, 0.65c - 0.63sqrt(1 - c^2)) (-0.62, -0.62c - 0.56sqrt(1 - c^2))
```

At 1, all the dots lie on a line that climbs. At 0, one number tells you nothing about the other. And at -1, they're on a line again, but it falls.

## Which one goes where?

The number that you know first, or that you can set, goes to the right: that's $`x`$. The one that you wonder about goes up: that's $`y`$. You know the forecast, and you want to know how much ice cream to make. So the degrees are $`x`$.

Sometimes there's no first one. The height of a brother and his sister, for example. Then choose freely.

> [!PITFALL]
> The two lists belong together, pair by pair. If you sort one of them on its own, every pair is torn apart, and the picture is worth nothing.

> [!TIP]
> Type `linreg([16, 18, 20, 22, 24, 26, 28, 30], [34, 38, 50, 49, 61, 65, 77, 82])` ([try it](/math#linreg%28%5B16%2C%2018%2C%2020%2C%2022%2C%2024%2C%2026%2C%2028%2C%2030%5D%2C%20%5B34%2C%2038%2C%2050%2C%2049%2C%2061%2C%2065%2C%2077%2C%2082%5D%29)), and click on "Draw the graph". You'll get the dots, and a line through them that you'll soon work out by yourself.

## Practice

Look at the ice cream stand.

1. Did it sell more on the day with 22 degrees than on the day with 20?
2. Did it sell the most on the warmest day?
3. How many dots does the picture have?
4. A dot has $`x = 28`$. What's its $`y`$?
5. What's the smallest number of ice creams that it sold on a day with more than 20 degrees?

Is the connection positive or negative?

6. The age of a car, and its price
7. The size of a flat, and its rent
8. The speed on a trip of 100 km, and how long it takes

Think it through.

9. You sort the degrees from small to large, and then the sales, each list on its own. Does the picture still tell the truth?

:::solution Answers
1. No
2. Yes
3. 8
4. 77
5. 49
6. Negative
7. Positive
8. Negative
9. No
:::

## Self-check

> [!CHECK]
> - What does one dot in a scatter plot stand for?
> - What four things do you look for?
> - Which of the two numbers goes on the x-axis?

## Checkpoint

The dots of the ice cream stand nearly make a line. So draw one! [ST81](/tracks/statistics/st81-a-line-through-the-cloud).
