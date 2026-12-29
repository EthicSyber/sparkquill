---
title: "AB44: Turn a face"
group: "Unit 3: Groups at work"
summary: Rubik's cube has six moves. Give them names, follow the pieces, and you can calculate what a series of turns does.
---
## What you'll learn

- the names of the pieces and the moves
- how to read a series of turns
- how often you have to repeat it until the cube is solved again

## Pieces

From outside, you see 26 small cubes:

- 6 in the **middles** of the faces. They only turn in place, so they tell you which color a face gets.
- 8 **corners** with three stickers each
- 12 **edges** with two stickers each

A corner always stays a corner, and an edge stays an edge. That's what the orbits in [AB33](/tracks/abstract-algebra/ab33-where-can-it-go) said. So there are 20 pieces to put in order.

You name a piece by its faces: Up, Down, Front, Back, Right and Left. UFR is the corner at the top, in front, on the right. UF is the edge between the top and the front.

## Moves

| Move | What you do |
|---|---|
| R | Turn the right face by 90°, like a clock when you look at it |
| R' | The same the other way: the undoing of R |
| R² | Turn it by 180° |

U, D, L, F and B work the same way.

> [!PITFALL]
> A series of turns is read **from left to right**, like a text: R U means first R, then U. For products of permutations, the right one comes first. Both are only habits, but you shouldn't mix them.

## What does R do?

It moves 4 corners in a loop, and 4 edges in a loop. Everything else stays. So the order of R is 4, of course.

Now do R and then U, again and again. The cube gets wild. But the group is finite, so it has to come home. When? Follow the pieces for one round:

| Pieces | After one round | Home after |
|---|---|---|
| 7 edges in a loop | straight | 7 rounds |
| 5 corners in a loop | twisted | 15 rounds |
| 1 corner | twisted in its place | 3 rounds |

A corner that comes back to its place can be twisted by a third. Then it needs three times as long. An edge can come back flipped, and then it needs twice as long.

Everything is home after the least common multiple, as in [AB5](/tracks/abstract-algebra/ab05-home-again):

```math
\operatorname{lcm}(7, 15, 3) = 105
```

So R U, 105 times, and the cube is solved again.

## How long can it take?

Over all series of turns, the largest order is **1260**. One that has it is R U² D' B D'. There, the edges make loops of 7 and 2 that come back flipped, and the corners make loops of 5 and 3 that come back twisted: $`\operatorname{lcm}(14, 4, 15, 9) = 1260`$.

> [!TIP]
> `rubik(R U R' U')` ([try it](/math#rubik%28R%20U%20R%27%20U%27%29)) follows every piece. Type a half turn as `R^2`. The most famous four turns in the world have the order 6: try them on a real cube.

## Practice

1. How many stickers does a cube have in all?
2. How many of the 20 pieces does the move R touch?
3. What's the order of R²?
4. What's the order of R L?
5. What's the undoing of R U? Write it as a series of turns.
6. A series of turns moves 3 corners in a loop and nothing else, and they come back straight. What's its order?
7. The same, but they come back twisted. What's the order?
8. A series moves 5 edges in a loop, and they come back flipped, and 2 corners in a loop that come back straight. What's its order?
9. What's the order of a series that flips two edges in their places and does nothing else?

:::solution Answers
1. $`54`$. $`6 \cdot 9 = 54`$.
2. $`8`$. 4 corners and 4 edges.
3. $`2`$. Two half turns are a full one.
4. $`4`$. The two faces don't get into each other's way.
5. U' R'. Undo the last one first.
6. $`3`$. One loop of 3.
7. $`9`$. After 3 rounds, they're in their places, but twisted.
8. $`10`$. The edges take $`5 \cdot 2 = 10`$ rounds, and 2 divides that.
9. $`2`$. Flipped twice is straight.
:::

## Self-check

> [!CHECK]
> - What does R' mean?
> - In which order do you read a series of turns?
> - Why can a loop of 5 corners take 15 rounds?
