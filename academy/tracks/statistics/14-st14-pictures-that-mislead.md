---
title: "ST14: Pictures that mislead"
group: "Unit 1: Data"
summary: Every number is right, and the picture is still wrong. Here's what to look for.
---
## What you'll learn

- how graphs exaggerate, and how to see it
- which questions to ask about any statistic
- why the data you don't see matters

## The cut axis

Two brands of batteries last 62 and 65 hours. An ad shows this:

```graph
alt: Two bars on an axis that starts at 60. The bar for 65 looks two and a half times as high as the bar for 62.
title: The ad: the axis starts at 60
grid: none
x: 0..3
y: 58.6..66.4
polygon (0.65, 60) (0.65, 62) (1.35, 62) (1.35, 60)
text (1, 62.35) "62"
text (1, 59.5) "them"
polygon (1.65, 60) (1.65, 65) (2.35, 65) (2.35, 60)
text (2, 65.35) "65"
text (2, 59.5) "us"
```

Our battery seems to last more than twice as long. The axis starts at 60, so all you see is the 2 and the 5 above it. Here are the same numbers with an axis that starts at 0:

```graph
alt: The same two bars on an axis that starts at 0. They're nearly the same height.
title: The same batteries, from 0
x: 0..3
y: -9..75
ystep: 20
bars 62, 65 "them, us"
```

The real difference is $`\frac{3}{62} \approx 0.05`$, about 5%.

**Bars have to start at 0**, because people compare their lengths. A line graph may start somewhere else, since people look at how it moves. But the axis must say so.

## Twice as wide, twice as high

A company earns twice as much as last year. It draws a money bag that's twice as high. Then the bag is twice as wide as well, and its area is 4 times as large, as you know from [GE32](/tracks/geometry/ge32-twice-as-large). Drawn as a solid, it even looks 8 times as heavy. Pictures that grow in two directions at once exaggerate.

## A lucky piece of time

A value goes up and down. If you choose the first and the last day yourself, you can show nearly anything.

```graph
alt: A curve that swings up and down around the same height, with two sliders for the first and the last day. For some choices it rises a lot, and for others it falls.
title: Find a rise, and find a fall
x: 0..12
y: 0..10
slider a = 3 (0..6 step 0.5)
slider b = 7 (6.5..12 step 0.5)
y = 5 + 2sin(x) + sin(2.3x)
point (a, 5 + 2sin(a) + sin(2.3a)) "first day"
point (b, 5 + 2sin(b) + sin(2.3b)) "last day"
dashed segment (a, 5 + 2sin(a) + sin(2.3a)) (b, 5 + 2sin(b) + sin(2.3b))
show "change" = 2sin(b) + sin(2.3b) - 2sin(a) - sin(2.3a)
```

Ask to see what happened before and after.

## The ones you don't see

In the Second World War, engineers looked at the bullet holes in planes that came back. Most of the holes were in the wings and the body, and very few were in the engines. Should they protect the wings?

The statistician Abraham Wald said: protect the engines. The planes that were hit there weren't in the data, because they hadn't come back.

This is called **survivorship bias**. You meet it every day. "All these successful people left school early" says nothing until you know how many people left school early and weren't successful.

## Six questions

1. **Who** was asked, how many, and how were they chosen?
2. **Which middle** is it, the mean or the median?
3. **Percent of what?**
4. Where does the **axis** start, and are its steps even?
5. What's **missing**: earlier years, other groups, the ones who didn't answer?
6. **Who** says it, and what do they want you to do?

> [!PITFALL]
> "The risk doubles" can mean from 1 in 100000 to 2 in 100000. That's twice as much, and still very little. Always ask for the numbers behind a factor.

> [!TIP]
> Try to tell the same numbers the other way round. "90% survive" and "10% die" are the same fact. If your feeling changes, it came from the words, and not from the numbers.

## Practice

1. A bar for 50 and a bar for 60 are drawn on an axis that starts at 40. How many times as high does the second bar look?
2. How many times as large is 60 as 50, really?
3. A picture of a house is drawn 3 times as high and 3 times as wide. How many times as large is its area?
4. "4 out of 5 dentists we asked recommend it." How many percent is that?
5. The number of accidents rises from 2 to 3. By how many percent?
6. The risk of a side effect rises from 2 in 10000 to 3 in 10000. How many more cases are there among 10000 people?
7. A gym asks its members in the gym how often they work out. Who is missing from the data?
8. "Our prices are only up 1% a month." By how many percent is that in 12 months? Round to one place.
9. A shop raises a price by 25%, and then takes 20% off. By how many percent has the price changed?

:::solution Answers
1. 2
2. 1.2
3. 9
4. 80%
5. 50%
6. 1
7. The members who don't come.
8. 12.7%, because $`1.01^{12} \approx 1.127`$.
9. 0%, because $`1.25 \cdot 0.8 = 1`$.
:::

## Self-check

> [!CHECK]
> - Why do bars have to start at 0?
> - What did Abraham Wald see that the engineers didn't?
> - Which of the six questions would you ask first?

## Checkpoint

Everything is on the table now. Time to use it on two bus lines, from the first dot to the last sentence: [ST15](/tracks/statistics/st15-the-whole-story).
