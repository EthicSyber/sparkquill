---
title: "ST9: Boxes and strangers"
group: "Unit 1: Data"
summary: A box plot draws the five numbers, and a simple rule says which values are strangers.
---
## What you'll learn

- how to draw and read a box plot
- how to find outliers with the rule of 1.5 box lengths
- how to compare groups at one glance

## Draw the five numbers

A **box plot** is the five-number summary as a picture. The box goes from the first quartile to the third, and a line inside it marks the median. Two lines, the **whiskers**, reach out to the lowest and the highest value.

For 1, 3, 5, 7, 9, 11 the five numbers are 1, 3, 6, 9, 11:

```graph
alt: Six dots and above them a box plot. The box goes from 3 to 9 with the median line at 6, and the whiskers reach 1 and 11.
title: A quarter in each part
number line: 0..12
y: -0.8..2.2
dots 1, 3, 5, 7, 9, 11
boxplot 1, 3, 5, 7, 9, 11 at 1.4
```

Each of the four parts holds a quarter of the values. A **long** part doesn't mean that there are more values in it. It means that they're further apart.

## Strangers

When is a value so far away that it needs a second look? A common rule uses the length of the box, the IQR:

> **An outlier is more than 1.5 box lengths away from the box.**

Take 12, 14, 15, 15, 17, 18, 21, 40. The quartiles are 14.5 and 19.5, so the box is 5 long. 1.5 box lengths are 7.5.

```math
\begin{aligned}
14.5 - 7.5 &= 7 \\
19.5 + 7.5 &= 27
\end{aligned}
```

These two places are called the **fences**. Everything from 7 to 27 is inside. 40 is outside, so it's an outlier. In a box plot, it gets a dot of its own, and the whisker ends at 21, the last value that's still inside.

```graph
alt: Seven fixed dots and one you can move, with their box plot above. As long as the moving value is near the others, the whisker reaches it. Far away, it becomes a separate dot.
title: When does the last value become a stranger?
number line: 0..45
y: -0.8..2.2
drag A = (40, 0) step 1
dots 12, 14, 15, 15, 17, 18, 21, A_x
boxplot 12, 14, 15, 15, 17, 18, 21, A_x at 1.4
```

The number 1.5 isn't a law of nature. It's an agreement that has worked well.

## What to do with an outlier

Don't just delete it. First find out what it is.

- **A mistake**, such as a comma in the wrong place: correct it, or leave it out and say so.
- **Something that doesn't belong**, such as an adult in a list of children: leave it out and say so.
- **A real value**: keep it. It may be the most important one. The hole in the ozone layer, a stolen credit card and an attack on a network all start as an outlier.

## Side by side

Box plots are at their best when you compare groups. Here are the minutes two classes needed for a puzzle.

```graph
alt: Two box plots over one number line. Class A is around 16 with a short box and one outlier at 40. Class B is around 34 with a much longer box.
title: Who is faster?
number line: 5..55
y: -0.8..3.2
boxplot 12, 14, 15, 15, 17, 18, 21, 40 at 1 "class A"
boxplot 22, 24, 25, 31, 37, 38, 41, 50 at 2.4 "class B"
```

Look at three things: the **middle** (class A is much faster), the **spread** (the times in class B differ more) and the **strangers** (one in class A needed as long as the slow ones in class B).

> [!PITFALL]
> A box plot hides the shape inside. A list with two peaks and a list with one can have the same box. If you have the values, look at a dot plot or a histogram, too.

> [!TIP]
> [`outliers(12, 14, 15, 15, 17, 18, 21, 40)`](/math#outliers%2812%2C%2014%2C%2015%2C%2015%2C%2017%2C%2018%2C%2021%2C%2040%29) shows both fences, and [`summary(12, 14, 15, 15, 17, 18, 21, 40)`](/math#summary%2812%2C%2014%2C%2015%2C%2015%2C%2017%2C%2018%2C%2021%2C%2040%29) has everything on one page. "Draw the graph" adds the box plot.

## Practice

A box plot has the five numbers 10, 20, 26, 30, 38.

1. What's the length of the box?
2. Between which two numbers does the middle half lie?
3. What share of the values is above 30, in percent?
4. Where is the upper fence?
5. Where is the lower fence?

Look for outliers.

6. $`Q_1 = 40`$ and $`Q_3 = 60`$. Is 95 an outlier?
7. $`Q_1 = 40`$ and $`Q_3 = 60`$. Is 12 an outlier?
8. Which values of 1, 10, 11, 12, 13, 14, 15, 30 are outliers?

And read this one.

9. The right part of a box is much longer than the left one. To which side are the values skewed?

:::solution Answers
1. 10
2. Between 20 and 30
3. 25%
4. 45
5. 5
6. Yes. The upper fence is at 90.
7. No. The lower fence is at 10.
8. 1 and 30
9. To the right
:::

## Self-check

> [!CHECK]
> - What do the ends of the box stand for?
> - Why does a long whisker not mean many values?
> - What do you do when you find an outlier?

## Checkpoint

The IQR uses two places in the list. There's a measure of spread that asks every single value: [ST10](/tracks/statistics/st10-the-usual-distance).
