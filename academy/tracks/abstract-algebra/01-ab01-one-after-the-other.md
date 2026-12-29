---
title: "AB1: One after the other"
group: "Unit 1: Symmetry and groups"
summary: Two symmetries in a row make a third one. And the order matters.
---
## What you'll learn

- how to write down where the corners go
- how to do two moves one after the other
- why the order matters

## Write down a move

The outline of the triangle has three places. Call them 1, 2 and 3: at the top, on the left, on the right. A move takes whatever is at a place to another one. So a short list says everything:

> `[2, 3, 1]` means: what's at place 1 goes to place 2, what's at 2 goes to 3, and what's at 3 goes to 1.

That's the turn to the left by 120°. And here are all six moves:

| Move | List |
|---|---|
| nothing | `[1, 2, 3]` |
| turn by 120° | `[2, 3, 1]` |
| turn by 240° | `[3, 1, 2]` |
| flip through place 1 | `[1, 3, 2]` |
| flip through place 2 | `[3, 2, 1]` |
| flip through place 3 | `[2, 1, 3]` |

## Two moves in a row

First do the turn by 120°, then the flip through place 1. Follow each corner:

- From 1, the turn leads to 2. From there, the flip leads to 3.
- From 2, the turn leads to 3. From there, the flip leads to 2.
- From 3, the turn leads to 1. There, the flip changes nothing.

Together, that's `[3, 2, 1]`: the flip through place 2! Two moves in a row are **one of the six moves** again. It can't be otherwise: after both, the triangle is back in its outline.

## The other way round

Now first the flip, then the turn:

- From 1, the flip changes nothing. The turn leads to 2.
- From 2, the flip leads to 3. The turn leads to 1.
- From 3, the flip leads to 2. The turn leads to 3.

That's `[2, 1, 3]`, the flip through place 3. It's a **different** move.

```graph
alt: Two triangles. After the turn first and the flip second, 3 is at the top, 2 on the left and 1 on the right. After the flip first and the turn second, 2 is at the top, 1 on the left and 3 on the right.
title: The same two moves, in a different order
grid: none
x: -2..6
y: -2.5..2
segment (0, 1.2) (-1.0392, -0.6)
segment (-1.0392, -0.6) (1.0392, -0.6)
segment (1.0392, -0.6) (0, 1.2)
text (0, 1.584) "3"
text (-1.3718, -0.792) "2"
text (1.3718, -0.792) "1"
text (0, -2.1) "turn, then flip"
segment (4, 1.2) (2.9608, -0.6)
segment (2.9608, -0.6) (5.0392, -0.6)
segment (5.0392, -0.6) (4, 1.2)
text (4, 1.584) "2"
text (2.6282, -0.792) "1"
text (5.3718, -0.792) "3"
text (4, -2.1) "flip, then turn"
```

> [!PITFALL]
> With numbers, $`3 \cdot 5`$ and $`5 \cdot 3`$ are the same. With moves, the order can matter. That's no surprise: first socks and then shoes isn't the same as first shoes and then socks.

## How people write it

Mathematicians write moves next to each other, like a product. As with functions in [AT9](/tracks/algebra-2/at09-one-after-another), the one on the **right** is done first. If $`t`$ is the turn and $`f`$ is the flip, then:

- $`ft`$ means: first the turn, then the flip.
- $`tf`$ means: first the flip, then the turn.

Doing the turn twice is $`t^2`$, a turn by 240°. And $`t^3`$ is a full turn, so nothing has changed. Doing nothing is written as $`e`$. So:

```math
t^3 = e \qquad f^2 = e \qquad ft \ne tf
```

You can calculate with moves now. For turns alone, the order doesn't matter: a turn by 120° and one by 240° make a full turn, in any order.

> [!TIP]
> `compose([1, 3, 2], [2, 3, 1])` ([try it](/math#compose%28%5B1%2C%203%2C%202%5D%2C%20%5B2%2C%203%2C%201%5D%29)) does the second one first, so it's the turn and then the flip.

## Practice

For the triangle, with the moves from the table:

1. What's the turn by 120° after another turn by 120°? Write the list.
2. First the flip `[2, 1, 3]`, then the flip `[1, 3, 2]`. Write the list.
3. First the flip `[1, 3, 2]`, then the flip `[2, 1, 3]`. Write the list.
4. First the flip `[3, 2, 1]`, then the turn `[2, 3, 1]`. Write the list.
5. What do you get when you do the flip `[3, 2, 1]` twice? Write the list.

In general:

6. A flip and then another flip: is the result a turn or a flip?
7. A turn and then a flip: is the result a turn or a flip?
8. $`f`$ is a flip. What's $`f^{10}`$: $`e`$ or $`f`$?
9. $`t`$ is the turn by 120°. Which power of $`t`$ is the same as $`t^{100}`$: $`e`$, $`t`$ or $`t^2`$?

:::solution Answers
1. `[3, 1, 2]`, the turn by 240°.
2. `[3, 1, 2]`. From 1 to 2 and on to 3, from 2 to 1, from 3 to 2.
3. `[2, 3, 1]`. The other order leads to the other turn.
4. `[1, 3, 2]`. From 1 to 3 and on to 1, from 2 to 2 and on to 3, from 3 to 1 and on to 2.
5. `[1, 2, 3]`. The second flip undoes the first one.
6. A turn. The triangle lies on its front side again.
7. A flip. The triangle lies on its back.
8. $`e`$. Every two flips cancel, and 10 is even.
9. $`t`$. $`100 = 3 \cdot 33 + 1`$, so one turn is left after 33 full turns.
:::

## Self-check

> [!CHECK]
> - What does `[2, 3, 1]` say?
> - Why are two symmetries in a row a symmetry again?
> - What's done first in $`ab`$?
