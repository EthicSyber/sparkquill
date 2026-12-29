---
title: "AB8: The puzzle that can't be solved"
group: "Unit 1: Symmetry and groups"
summary: In 1880, half the world tried to swap two tiles. Even and odd show why nobody did it.
---
## What you'll learn

- how the 15 puzzle works
- why two swapped tiles make it impossible
- how to test any position before you start

## Fifteen tiles and a gap

A frame with 4 times 4 places holds the tiles 1 to 15 and one gap. You can slide a tile into the gap when it's next to it. The goal: all numbers in order, with the gap at the end.

In 1880, it was a craze in America and in Europe. The puzzle maker Sam Loyd later offered 1,000 dollars to anybody who could solve it from this position:

```graph
alt: A square with 4 times 4 places. The tiles 1 to 13 are in order. In the last row, 15 comes before 14, and the last place is empty.
title: A thousand dollars for the solution
grid: none
x: -0.5..4.5
y: -4.5..0.5
segment (0, 0) (4, 0)
segment (0, 0) (0, -4)
segment (0, -1) (4, -1)
segment (1, 0) (1, -4)
segment (0, -2) (4, -2)
segment (2, 0) (2, -4)
segment (0, -3) (4, -3)
segment (3, 0) (3, -4)
segment (0, -4) (4, -4)
segment (4, 0) (4, -4)
text (0.5, -0.5) "1"
text (1.5, -0.5) "2"
text (2.5, -0.5) "3"
text (3.5, -0.5) "4"
text (0.5, -1.5) "5"
text (1.5, -1.5) "6"
text (2.5, -1.5) "7"
text (3.5, -1.5) "8"
text (0.5, -2.5) "9"
text (1.5, -2.5) "10"
text (2.5, -2.5) "11"
text (3.5, -2.5) "12"
text (0.5, -3.5) "13"
text (1.5, -3.5) "15"
text (2.5, -3.5) "14"
```

Only 14 and 15 are swapped. Loyd never had to pay. He knew that it's impossible. After the last lesson, you can prove it.

## A gap that gives it away

Think of the gap as a tile, number 16. Then every move is **one swap**: the gap changes places with its neighbor.

Now look at the gap alone. It starts at the bottom right, and in the end it has to be there again. So it went left as often as right, and up as often as down. The number of moves is **even**.

And the tiles? In the end, 14 and 15 are swapped, and everything else is in its place. That's one swap, so it's an **odd** permutation. But an even number of swaps never makes an odd permutation. ∎

You didn't try a single move. No matter how long somebody slides the tiles, it will never work.

## Test any position

If the gap is somewhere else at the start, compare two numbers:

1. How many swaps does it take to put everything in its place? The gap counts as the last tile.
2. How many steps is the gap away from its corner?

> [!NOTE]
> A position can be solved exactly if both numbers are even or both are odd.

Why does it always work when they fit? That takes longer to show. You'd find moves that send three tiles around in a circle, and loops of three make every even permutation.

Take the small puzzle with 3 times 3 places, and the rows 1 2 3, 4 5 6 and 7 gap 8. Tile 8 is at place 9, and the gap is at place 8. One swap puts them right, and the gap is one step away from its corner. Both are odd, so it can be solved. Of course: slide the 8 to the left.

## Half of everything

There are $`16!`$ ways to put the tiles and the gap into the frame. From the solved position, you can reach exactly half of them. If you throw the tiles into the frame without looking, your chance is one half.

> [!PITFALL]
> If you can't solve a sliding puzzle after hours, maybe somebody took it apart and put it back together the wrong way. Test it first.

> [!TIP]
> `fifteen([1, 2, 3, 4, 5, 6, 8, 7, 0])` ([try it](/math#fifteen%28%5B1%2C%202%2C%203%2C%204%2C%205%2C%206%2C%208%2C%207%2C%200%5D%29)) tests a position. Write the rows after each other, with 0 for the gap.

## Practice

Can it be solved? Each one has 3 times 3 places, and 0 is the gap.

1. 1 2 3, 4 5 6, 8 7 0
2. 1 2 3, 4 5 6, 0 7 8
3. 2 1 3, 4 5 6, 7 8 0
4. 2 1 3, 5 4 6, 7 8 0
5. 1 2 3, 4 0 6, 7 5 8
6. 0 1 2, 3 4 5, 6 7 8

And now:

7. The gap starts in its corner and comes back to it after a while. Can that take 21 moves?
8. In the puzzle with 2 times 2 places, there are $`4! = 24`$ ways to put in 3 tiles and a gap. How many of them can be solved?
9. How many positions with the gap in the last corner can be solved in the puzzle with 3 times 3 places?

:::solution Answers
1. No. One swap is odd, and the gap is 0 steps away from its corner.
2. Yes. 2 swaps, and the gap is 2 steps away. Slide the 7 and the 8 to the left.
3. No. One swap, and the gap is in its corner.
4. Yes. 2 swaps, and the gap is in its corner.
5. Yes. 2 swaps, and the gap is 2 steps away.
6. Yes. It's a loop of 9, so 8 swaps, and the gap is 4 steps away.
7. No. It goes left as often as right and up as often as down, so the number is even.
8. $`12`$, half of them.
9. $`20160`$, half of $`8! = 40320`$.
:::

## Self-check

> [!CHECK]
> - Why is every move a swap?
> - Why is the number of moves even when the gap comes back?
> - What do you compare to test a position?
