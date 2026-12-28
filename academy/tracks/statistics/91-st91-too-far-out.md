---
title: "ST91: Too far out"
group: "Unit 6: Connections"
summary: At 30, you'll be 2.67 meters tall. The line says so.
---
## What you'll learn

- what goes wrong if you leave the data
- why some dots pull harder than others
- three questions to ask before you predict

## Growing up

How tall are children, on average?

| Age | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|
| cm | 87 | 95 | 102 | 109 | 116 | 121 | 128 | 133 | 138 |

That's nearly a perfect line, with $`r = 0.998`$. The best one is about $`\hat{y} = 6.37x + 76.1`$. For a child of six and a half, it says 117.5 cm. Great.

And for somebody who is 30?

```math
6.37 \cdot 30 + 76.1 \approx 267 \text{ cm}
```

2.67 meters. The line doesn't know that people stop growing. Nobody told it. There's no dot for that.

```graph
alt: Nine dots climb along a line from age 2 to 10. The line goes on up to age 30 and 267 cm. A dashed line at 175 cm shows how tall grown-ups are.
title: Out of the data
x: -1.5..33
y: -20..290
fit (2, 87) (3, 95) (4, 102) (5, 109) (6, 116) (7, 121) (8, 128) (9, 133) (10, 138)
scatter (2, 87) (3, 95) (4, 102) (5, 109) (6, 116) (7, 121) (8, 128) (9, 133) (10, 138)
dashed line (0, 175) (1, 175)
hollow point (30, 267.1)
text (25.5, 280) "267 cm?"
text (27, 158) "grown-ups"
```

Predicting **between** the dots is called interpolation. Predicting **outside** of them is **extrapolation**, and there you're on your own.

> **A line only knows the region where it has seen data. Outside of it, you're not calculating, you're hoping.**

It has happened to experts, too. In 2004, a famous journal printed a paper with two lines, for the best times of men and women over 100 meters at the Olympic Games. The lines cross in 2156, so then the women would be faster. A reader wrote back: with the same lines, the 100 meters will be over in less than no time around the year 2636.

## The long lever

Not every dot has the same say. Think of a seesaw that rests on the point of both means. Somebody who sits near the middle can jump as much as they like. But far out, a child can lift an elephant. This is **leverage**.

```graph
alt: Six dots near a line that climbs. One in the middle and one far on the right can be dragged. The one on the right turns the line, the one in the middle hardly moves it.
title: Drag M up and down, and then R
x: -0.5..14
y: -1..11
drag M = (3.5, 4) step 0.5
drag R = (12, 9) step 0.5
fit (1, 2) (2, 2.5) (3, 3.5) (4, 4) (5, 5) M R "r"
scatter (1, 2) (2, 2.5) (3, 3.5) (4, 4) (5, 5)
```

A dot that's far out in $`x`$ has a **chance** to turn the line. If it lies where the others point to, it doesn't. If not, it's called **influential**, and you should tell everybody about it. The test is simple: leave the dot out, and work out the line again. If it changes a lot, the whole result hangs on one dot.

Careful: such a dot often has a tiny residual! It has pulled the line right to itself. So you don't find it by looking for large gaps.

## Before you predict

1. Is my $`x`$ inside the data?
2. Do the gaps look like luck, or is there a pattern?
3. Does the line stay about the same if I leave out any single dot?

> [!PITFALL]
> "The number of users doubles every month, so in two years..." In two years, there are more users than people. Every growth ends somewhere.

> [!TIP]
> `predict([2, 3, 4, 5, 6, 7, 8, 9, 10], [87, 95, 102, 109, 116, 121, 128, 133, 138], 30)` ([try it](/math#predict%28%5B2%2C%203%2C%204%2C%205%2C%206%2C%207%2C%208%2C%209%2C%2010%5D%2C%20%5B87%2C%2095%2C%20102%2C%20109%2C%20116%2C%20121%2C%20128%2C%20133%2C%20138%5D%2C%2030%29)) warns you when you leave your data.

## Practice

A line was made from cars that are between 1 and 10 years old. $`\hat{y} = 20 - 2x`$ is the price in thousands, if $`x`$ is the age.

1. May you use it for a car that's 4 years old?
2. May you use it for a car that's 15 years old?

A plant is 5 cm tall and grows by 2 cm each day in its first two weeks.

3. What does the line say for day 15?
4. For a car of 17.5 years, what does the line from above say, in thousands?
5. On which day does the plant's line say 55 cm?

Think it through.

6. A dot has $`x`$ right at the mean. Can it turn the line?
7. The data have $`x`$ = 1, 2, 3, 4, 5 and one more. Which one has more leverage, a sixth dot at $`x = 6`$ or at $`x = 10`$? Answer with the $`x`$.
8. Can a dot with a lot of leverage have a small residual?
9. How many questions should you ask before you predict?

:::solution Answers
1. Yes
2. No
3. 35
4. -15
5. 25
6. No
7. 10
8. Yes
9. 3
:::

## Self-check

> [!CHECK]
> - What's the difference between interpolation and extrapolation?
> - Which dots have a lot of leverage?
> - Why doesn't an influential dot always have a large residual?

## Checkpoint

Children, bacteria, planets: a lot of things don't grow along a line. Must you give up the line, then? Not at all. [ST92](/tracks/statistics/st92-when-the-line-is-a-curve).
