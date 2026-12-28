---
title: "ST38: Chances as areas"
group: "Unit 3: Distributions"
summary: If every value between two numbers is possible, the area under a curve is the chance.
---
## What you'll learn

- why an exact value has the chance 0
- how an area can be a chance
- what a density is

## Exactly 7 minutes?

A bus comes every 10 minutes. You go to the stop without looking at the clock. How likely do you wait **exactly** 7 minutes?

Not 7.1 minutes. Not 7.0001 minutes. Exactly 7. There are infinitely many times between 0 and 10, and all of them are alike. If each one had a chance above 0, all of them together would be more than 1. So the chance of each single one is **0**.

But "between 6 and 8 minutes" makes sense. That's 2 of the 10 minutes, so the chance is $`\frac{2}{10} = 0.2`$.

> **For things you measure, ask for a range, and not for one exact value.**

## Draw it

Draw a flat line above all times from 0 to 10. What you want is the area under it, and the whole area has to be 1. The width is 10, so the height is $`\frac{1}{10}`$.

```graph
alt: A flat line at the height one tenth, from 0 to 10 minutes. Two points on the axis can be dragged, and the area between them is the chance.
title: Waiting for the bus
x: -1..12
y: -0.02..0.16
xstep: 2
drag A = (6, 0) step 0.5
drag B = (8, 0) step 0.5
y = 0.1 for 0..10
area 0.1 for A_x..B_x
show "width" = B_x - A_x
show "area" = 0.1(B_x - A_x)
```

The area from 6 to 8 is $`2 \cdot \frac{1}{10} = 0.2`$. The same as before. This is the **uniform distribution** for something you measure.

> **A density is a curve that's never below 0, with the area 1 under it. The chance of a range is the area above that range.**

A histogram with shares works just like that. Take more data and thinner bars, and the tops of the bars turn into a smooth curve.

## A triangle

Densities don't have to be flat. Two people meet at a corner. They both come at some time between 0 and 10 minutes, without a plan. The time that one of them waits for the other is more often short than long. The density is a line that falls from the height $`\frac{1}{5}`$ at 0 to 0 at 10.

Check the area first: $`\frac{1}{2} \cdot 10 \cdot \frac{1}{5} = 1`$. Good.

*How likely is it that one of them waits for more than 5 minutes?* That's the small triangle on the right. It's half as wide and half as high: $`\frac{1}{2} \cdot 5 \cdot \frac{1}{10} = \frac{1}{4}`$.

```graph
alt: A triangle that falls from the height one fifth at 0 to nothing at 10. The part from 5 to 10 is filled. It holds a quarter of the whole area.
title: How long does one wait for the other?
x: -1..12
y: -0.03..0.24
xstep: 5
y = 1/5 - x/50 for 0..10
area 1/5 - x/50 for 5..10
text (6.5, 0.02) "1/4"
```

> [!PITFALL]
> The height of a density isn't a chance. It can even be larger than 1: if a value is somewhere between 0 and $`\frac{1}{4}`$, the height is 4. Only areas are chances.

## Small words don't matter here

With whole numbers, "at most 7" and "less than 7" were different. For something you measure, they aren't. The single value 7 has the chance 0, so it makes no difference whether you count it.

If you know calculus, you've noticed it: the area under a curve is an integral, [CA30](/tracks/calculus/ca30-the-way-back). In this track you don't need to work out integrals. For the curves that matter, a tool or a table does it.

## Practice

A train comes every 20 minutes, and you go to the station without looking at the clock.

1. How likely do you wait less than 6 minutes?
2. How likely do you wait more than 12 minutes?
3. How likely do you wait exactly 5 minutes?

A random number is anywhere between 2 and 10, and all places are alike.

4. What's the height of the density?
5. How likely is a number above 7?

A density falls in a straight line from the height $`\frac{1}{2}`$ at 0 to 0 at 4.

6. What's the height at 2?
7. How likely is a value below 2? (Take the rest: above 2, it's a small triangle.)

8. The two people from the lesson: how likely does one of them wait more than 4 minutes?
9. Can the height of a density be a chance?

:::solution Answers
1. 0.3
2. 0.4
3. 0
4. $`\frac{1}{8}`$
5. $`\frac{3}{8}`$
6. $`\frac{1}{4}`$
7. $`\frac{3}{4}`$
8. $`\frac{9}{25}`$
9. No
:::

## Self-check

> [!CHECK]
> - Why does a single exact value have the chance 0?
> - What are the two rules for a density?
> - Why can a density be higher than 1?

## Checkpoint

Buses come by a timetable. Many things don't. [ST39](/tracks/statistics/st39-how-long-until-the-next).
