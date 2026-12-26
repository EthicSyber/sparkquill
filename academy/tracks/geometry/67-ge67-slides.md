---
title: "GE67: Slides"
group: "Unit 8: Coordinates and moving shapes"
summary: Every point goes the same way by the same distance. Nothing else changes.
---
## What you'll learn

- what a translation is
- how to write it with coordinates
- why lengths and angles stay the same

## Everything moves along

Push a book across the table without turning it. Every corner moves in the same direction, and equally far. That's a **translation**, or simply a slide. An arrow, the **vector**, says how far and which way.

```graph
alt: A triangle A B C and its image, moved 5 to the right and 2 up. Three arrows of the same length lead from the corners to their images. Two sliders change the move.
size: equal
x: -6..7
y: -4..6
xstep: 1
ystep: 1
slider a = 5 (-3..5 step 1)
slider b = 2 (-2..3 step 1)
point A = (-5, -2)
point B = (-2, -3)
point C = (-3, 1)
polygon A B C
polygon (-5 + a, -2 + b) (-2 + a, -3 + b) (-3 + a, 1 + b)
vector A (-5 + a, -2 + b)
vector B (-2 + a, -3 + b)
vector C (-3 + a, 1 + b)
```

The new point is called the **image**, and it gets a small stroke: $`A`$ goes to $`A'`$ (say "A prime").

> **To move by $`a`$ to the right and $`b`$ up, add:** $`(x, y) \to (x + a, y + b)`$.

To the left and down, $`a`$ and $`b`$ are negative. *Move $`(3, -2)`$ by 4 to the left and 7 up:* $`3 - 4 = -1`$ and $`-2 + 7 = 5`$, so it's $`(-1, 5)`$.

## What stays the same

*Why is the image congruent to the original?* The arrows from $`A`$ to $`A'`$ and from $`B`$ to $`B'`$ are parallel and equally long. So $`ABB'A'`$ is a parallelogram ([GE21](/tracks/geometry/ge21-is-it-a-parallelogram)), and $`A'B'`$ is as long as $`AB`$, and parallel to it.

That goes for every segment. So by SSS, every triangle lands on a congruent one, and all angles stay, too.

> **A translation keeps lengths, angles and directions.** A line goes to a parallel line, or to itself.

## Read the move

One point and its image give away the whole translation. *It takes $`(2, 1)`$ to $`(7, -3)`$. Where does it take $`(0, 6)`$?* It moves by $`7 - 2 = 5`$ to the right and $`-3 - 1 = -4`$ up, so 4 down. The answer is $`(5, 2)`$.

How far is that? Pythagoras: $`\sqrt{5^2 + 4^2} = \sqrt{41}`$, about 6.4.

> [!PITFALL]
> Subtract **image minus original**. The other way around, you get the move that takes everything back.

## Two slides are one

First 5 right and 2 up, then 3 left and 6 up. Together that's 2 right and 8 up. You can add moves, and the order doesn't matter.

> [!TIP]
> Wallpaper is made of translations. Find the smallest piece that repeats, and the two arrows that move it along, and you've understood the whole wall.

## Practice

1. The point $`(3, -2)`$ is moved 4 to the right and 5 up. Where does it land?
2. The point $`(-1, 6)`$ is moved 3 to the left and 8 down. Where does it land?
3. A translation takes $`(2, 1)`$ to $`(5, 9)`$. Where does it take $`(4, 0)`$?
4. How far does a point go when it's moved 6 to the right and 8 up?
5. A corner lands on $`(1, 1)`$ after it was moved 3 to the left and 4 up. Where was it before?
6. The point $`(0, 0)`$ is moved 5 to the right and 2 up, and then moved 3 to the left and 6 up. Where does it land?
7. A triangle has a perimeter of 24 and is moved by 9. How long is its perimeter now?
8. The line $`y = 2x + 1`$ is moved up by 3. What's its new equation?
9. A translation leaves one point where it is. What do you know about the others?

:::solution Answers
1. $`(7, 3)`$, because $`3 + 4 = 7`$ and $`-2 + 5 = 3`$.
2. $`(-4, -2)`$, because $`-1 - 3 = -4`$ and $`6 - 8 = -2`$.
3. $`(7, 8)`$. It moves by 3 to the right and 8 up.
4. 10, because $`\sqrt{6^2 + 8^2} = 10`$.
5. $`(4, -3)`$. Go back: 3 to the right and 4 down.
6. $`(2, 8)`$. Together it's 2 to the right and 8 up.
7. 24. Lengths don't change.
8. $`y = 2x + 4`$. The slope stays, because the image is parallel.
9. They don't move either. All points go equally far, and here that's 0.
:::

## Self-check

> [!CHECK]
> - What do you need to know to describe a translation?
> - Which shape proves that a segment keeps its length?
> - How do you undo a translation?

## Checkpoint

A slide keeps the direction. A mirror turns things around: [GE68](/tracks/geometry/ge68-reflections).
