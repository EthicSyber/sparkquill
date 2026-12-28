---
title: "ST2: The shape of a list"
group: "Unit 1: Data"
summary: Dots and bars show at one glance what a row of numbers hides.
---
## What you'll learn

- how to draw a dot plot and a histogram
- how to describe the shape of data
- why the width of the bars matters

## A dot for each value

15 people say how many hours they slept: 5, 6, 6, 7, 7, 7, 7, 8, 8, 8, 8, 8, 9, 9, 10. Put a dot over each number, and stack the dots when a number comes again:

```graph
alt: A dot plot of 15 nights. The dots pile up to a hill with its top at 8 hours, and thin out toward 5 and 10.
title: Hours of sleep
number line: 4..11
y: -0.8..1.6
dots 5, 6, 6, 7, 7, 7, 7, 8, 8, 8, 8, 8, 9, 9, 10
```

That's a **dot plot**. You see at once what's typical, 7 to 8 hours, and what's rare. No number got lost: you could write the list down again from the picture.

## Groups for many values

With more values, or with measured ones that hardly ever repeat, dots don't stack. Then you collect the values in groups of the same width, and count how many are in each group. 20 people waited for a bus, in minutes:

> 1, 2, 2, 3, 3, 4, 4, 4, 6, 7, 7, 8, 9, 11, 12, 13, 16, 18, 22, 27

| Group | How many |
|---|---|
| 0 to under 5 | 8 |
| 5 to under 10 | 5 |
| 10 to under 15 | 3 |
| 15 to under 20 | 2 |
| 20 to under 25 | 1 |
| 25 to under 30 | 1 |

Draw a bar over each group, as high as its count. That's a **histogram**.

```graph
alt: A histogram of 20 waiting times in groups of 5 minutes. The bars get lower from left to right: 8, 5, 3, 2, 1, 1.
title: Minutes at the bus stop
x: 0..32
y: -1..9
xstep: 5
ystep: 1
histogram 1, 2, 2, 3, 3, 4, 4, 4, 6, 7, 7, 8, 9, 11, 12, 13, 16, 18, 22, 27 by 5
```

The bars touch, because the groups follow each other without a gap. The order isn't up to you, as it is in a bar chart: 5 comes before 10. A value on a border, such as 5, belongs to the group on its right.

## Words for shapes

| Shape | What you see | Example |
|---|---|---|
| **symmetric** | the left side is like a mirror of the right side | hours of sleep |
| **skewed to the right** | a long tail to the right, where the large values are | waiting times, incomes |
| **skewed to the left** | a long tail to the left, where the small values are | points in an easy test |
| **two peaks** | two hills with a valley between them | heights of children and parents, all in one list |

The name follows the **tail**, not the hill. Two peaks are a hint: maybe you've mixed two groups that belong apart.

## The width changes the picture

Here are the waiting times again. This time, you choose the width of the groups.

```graph
alt: The same 20 waiting times as a histogram, with a slider for the width of the groups. Narrow groups give a jagged picture, and wide ones a single block.
title: How wide should the groups be?
x: 0..32
y: -1.5..18
xstep: 5
ystep: 3
slider w = 5 (1..15 step 1)
histogram 1, 2, 2, 3, 3, 4, 4, 4, 6, 7, 7, 8, 9, 11, 12, 13, 16, 18, 22, 27 by w
show "width of a group" = w
```

Very narrow groups give a jagged picture with a bar for every accident. Very wide ones put everything into one block. Try a few widths. A shape you can trust doesn't depend on one lucky choice.

> [!PITFALL]
> A bar chart and a histogram look alike, but the axis at the bottom is different. In a histogram it's a number line. In a bar chart it's a list of names.

> [!TIP]
> `bins([1, 2, 2, 3, 3, 4, 4, 4, 6, 7, 7, 8, 9, 11, 12, 13, 16, 18, 22, 27], 5)` ([try it](/math#bins%28%5B1%2C%202%2C%202%2C%203%2C%203%2C%204%2C%204%2C%204%2C%206%2C%207%2C%207%2C%208%2C%209%2C%2011%2C%2012%2C%2013%2C%2016%2C%2018%2C%2022%2C%2027%5D%2C%205%29)) makes the groups for you, and "Draw the graph" makes the histogram.

## Practice

These are the ages at a birthday party: 3, 4, 4, 5, 5, 5, 6, 31, 34, 36, 38.

1. How many dots are stacked over 5?
2. You make groups of the width 10: 0 to under 10, 10 to under 20, and so on. How many people are in the first group?
3. How many are in the group from 10 to under 20?
4. How many are in the group from 30 to under 40?
5. What's the shape of these ages?

Now some others.

6. In a histogram with groups of the width 5, to which group does the value 15 belong?
7. Most houses in a town cost about the same, and a few villas cost ten times as much. To which side are the prices skewed?
8. In a very easy test, nearly everybody has 18 to 20 points out of 20, and a few have far less. To which side are the points skewed?
9. A histogram has bars with the heights 2, 6, 9 and 3. How many values are there?

:::solution Answers
1. 3
2. 7
3. 0
4. 4
5. Two peaks: the children and the parents.
6. To the group from 15 to under 20.
7. To the right
8. To the left
9. 20
:::

## Self-check

> [!CHECK]
> - What does a dot plot show that a histogram doesn't?
> - Why do the bars of a histogram touch?
> - Which side gives a skewed shape its name?

## Checkpoint

You can see where the middle of a picture is. Now it gets a number: [ST3](/tracks/statistics/st03-equal-shares).
