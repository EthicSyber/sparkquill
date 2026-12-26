---
title: "GE0: Points, lines, segments and rays"
group: "Unit 1: Points, lines and angles"
summary: The few things that every shape is made of, and how to name them so that nobody can mix them up.
---
## What you'll learn

- what a point, a line, a segment and a ray are
- how to name them with letters
- how many lines go through two points

## Four things to build with

Everything in geometry is put together from very little.

- A **point** is a place. It has no size at all. The dot you draw is only there so that you can see where it is. Points get capital letters: $`A`$, $`B`$, $`C`$.
- A **line** is perfectly straight, has no thickness, and goes on without end in both directions.
- A **segment** is the part of a line between two points, with both ends.
- A **ray** has one end. It starts at a point and goes on without end in one direction, like the light of a laser.

```graph
alt: Three drawings, one above the other. A line through A and B goes on past both points. A segment from C to D stops at both points. A ray starts at E, goes through F and on to the edge.
title: A line, a segment and a ray
grid: none
x: 0..10
y: 0..5
point A = (3, 4.2)
point B = (7, 4.2)
line A B
point C = (3, 2.5)
point D = (7, 2.5)
segment C D
point E = (3, 0.8)
point F = (7, 0.8)
ray E F
```

Nobody can draw a whole line, so you draw a piece of it and know that it goes on.

## Names

Two points are enough to name any of them:

| In words | In signs | What it is |
|---|---|---|
| the line $`AB`$ | $`\overleftrightarrow{AB}`$ | goes on past $`A`$ and past $`B`$ |
| the segment $`AB`$ | $`\overline{AB}`$ | starts at $`A`$ and stops at $`B`$ |
| the ray $`AB`$ | $`\overrightarrow{AB}`$ | starts at $`A`$, and goes through $`B`$ and on |

These lessons use the words. You'll meet the signs in schoolbooks, and each one is a small picture of what it names. Over the two letters stands an arrow with two heads for a line, a plain bar for a segment, and an arrow with one head for a ray.

For a line and a segment, the order of the letters makes no difference. The segment $`AB`$ and the segment $`BA`$ are the same one. For a ray it does: the first letter is where it starts.

> [!PITFALL]
> The ray $`AB`$ and the ray $`BA`$ aren't the same. The first starts at $`A`$, the second at $`B`$, and they run in opposite directions. All they share is the segment between the two points.

## Two points, one line

Put a dot on a sheet of paper. How many straight lines can you draw through it? As many as you like, one in every direction.

Now put a second dot next to it. How many straight lines go through **both**? Exactly one. You can't bend it, and there's no other way through.

That's the first rule of geometry:

> **Through two different points goes exactly one line.**

Carpenters use it when they stretch a string between two nails. And it's the reason that two letters are enough to name a line.

Drag the points. Wherever you put them, there is always one line, and never a second one.

```graph
alt: Two points A and B that you can drag, and the one line through both.
grid: none
x: -5..5
y: -3..3
drag A = (-2, -1) step 0.5
drag B = (2, 1) step 0.5
line A B
```

Points on the same line are called **collinear**. Two points always are. Three points usually aren't, and then they're the corners of a triangle.

## Two lines, one point at most

Can two different lines cross in two places? If they did, there would be two lines through the same two points, and that's what the rule forbids. So two different lines have **at most one** point in common.

Look at what happened there. Nobody measured anything or looked at a drawing. One rule was enough to know something new, and it's true for all lines, the ones nobody has drawn included. That is how geometry works, and this whole track is built that way.

## How many segments?

*Three points $`A`$, $`B`$ and $`C`$ lie on a line, in this order. How many segments can you name?*

Go through them in order, so that you don't miss one: $`AB`$, $`AC`$, and then $`BC`$. $`BA`$ would be $`AB`$ again. So there are 3.

With four points it's $`AB, AC, AD`$, then $`BC, BD`$, then $`CD`$:

```math
3 + 2 + 1 = 6
```

## Practice

1. How many ends does a line have? And a segment, and a ray?
2. Which of these are the same: the segment $`PQ`$, the segment $`QP`$, the line $`PQ`$?
3. Where does the ray $`KM`$ start?
4. How many lines go through one point? How many through two different points?
5. Four points lie on one line. How many segments do they make?
6. Five points lie on one line. How many segments do they make?
7. Three points don't lie on one line. How many lines can you draw that go through two of them?
8. The points $`A`$, $`B`$ and $`C`$ lie on a line, in this order. Is the ray $`AB`$ the same as the ray $`AC`$?

:::solution Answers
1. A line has none, a segment has 2, and a ray has 1.
2. The segments $`PQ`$ and $`QP`$ are the same. The line is something else, because it goes on past both points.
3. At $`K`$, the first letter.
4. Through one point go endlessly many, and through two points exactly 1.
5. 6, because $`3 + 2 + 1 = 6`$.
6. 10, because $`4 + 3 + 2 + 1 = 10`$.
7. 3: one through $`A`$ and $`B`$, one through $`A`$ and $`C`$, and one through $`B`$ and $`C`$.
8. Yes. Both start at $`A`$ and run in the same direction without end, so they're made of the same points.
:::

## Self-check

> [!CHECK]
> - What's the difference between a segment and a line?
> - Why does the order of the letters matter for a ray?
> - Why can't two different lines cross twice?

## Checkpoint

Of the four, only the segment has a length. How do you work with lengths, and what does the middle of a segment look like? Go on with [GE1](/tracks/geometry/ge01-lengths-and-midpoints).
