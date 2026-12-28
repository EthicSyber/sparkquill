---
title: "DM15: What never changes"
group: "Unit 1: Logic and proofs"
summary: Find something that no move can change, and you know what can never happen.
---
## What you'll learn

- what an invariant is
- how to prove that something is impossible
- why some puzzles have no solution

## A chessboard with two holes

Cut two opposite corners off a chessboard. 62 squares are left. Can you cover them with 31 dominoes? Each domino covers two neighbors.

```graph
alt: A board of 8 by 8 squares in two colors. The squares in the lower left and upper right corner are missing, and both would have the same color.
title: Two corners are missing
size: equal
x: 0..8
y: 0..8
xstep: 1
ystep: 1
polygon (0, 0) (1, 0) (1, 1) (0, 1) "gone"
polygon (7, 7) (8, 7) (8, 8) (7, 8) "gone"
drag P = (4, 3) step 1
polygon P (P_x + 2, P_y) (P_x + 2, P_y + 1) (P_x, P_y + 1) "domino"
show "color of its left square" = P_x + P_y - 2*floor((P_x + P_y)/2)
show "color of its right square" = P_x + P_y + 1 - 2*floor((P_x + P_y + 1)/2)
```

You can try for a week. But think of the colors, 0 for black and 1 for white. A domino always covers one square of each color. The two missing corners have **the same** color, so there are 32 squares of one color and 30 of the other. 31 dominoes would cover 31 of each. It's impossible.

You didn't look at a single way to lay them, and you know something about all of them at once.

## Invariants

Something that no move can change is an **invariant**. Here it's "black covered less white covered": it's 0 at the beginning, and every domino keeps it at 0.

A proof with an invariant goes like this:

1. Find something that every move keeps.
2. Look at its value at the start.
3. Look at its value at the goal.
4. If they differ, you can never get there.

The proof behind it is an induction: it's right at the start, and each step passes it on.

## Seven cups

Seven cups stand upside down. In each move, you turn over exactly two of them. Can you get all seven to stand upright?

Count the cups that stand upright. A move changes this number by $`+2`$, $`0`$ or $`-2`$. So it never changes between even and odd. At the start it's 0, and at the goal it would be 7. Impossible.

Even or odd is called the **parity**. It's the first thing to try.

## Chameleons

On an island live 13 red, 15 green and 17 blue chameleons. Whenever two of different colors meet, both change to the third color. Can all of them have the same color one day?

Look at red less green. If a red one and a green one meet, both numbers lose 1, so the difference stays the same. If red meets blue, red loses 1 and green gains 2, so the difference changes by $`-3`$. If green meets blue, it changes by $`+3`$.

So **the rest after dividing by 3** never changes. The numbers 13, 15 and 17 leave the rests 1, 0 and 2. For a single color, two of the numbers would have to be 0, with the same rest. But the three rests are always different. It never happens.

## Something that only goes down

Sometimes a value isn't constant, but it can go in only one direction. Then you know that a process **ends**.

Take two positive whole numbers. As long as they're different, take the smaller one away from the larger one:

```math
(48, 18) \to (30, 18) \to (12, 18) \to (12, 6) \to (6, 6)
```

The sum gets smaller with every step and stays positive, so it has to stop. And there's an invariant, too: the common divisors of both numbers never change. So at the end, you see the largest one, 6. This is Euclid's algorithm, and it'll be back in Unit 5.

Programmers use both ideas to be sure that a loop is right. The invariant says that the result is correct, and the value that goes down says that the loop ends.

> [!PITFALL]
> An invariant can only prove that something is **im**possible. If the values at the start and at the goal are the same, that's no proof that there's a way.

> [!TIP]
> `gcd(48, 18)` ([try it](/math#gcd%2848%2C%2018%29)) gives the end of Euclid's game at once.

## Practice

1. Can you cover a chessboard with dominoes if two **neighboring** corners are missing? How many squares of each color are left?
2. Can you cover a board of 5 × 5 with dominoes?
3. Nine cups stand upside down, and you turn over exactly four in each move. Can all of them stand upright?
4. The numbers 1 to 10 are on a board. In each move, you wipe out two of them and write down their sum. What's left at the end?
5. The same game, but you write the difference of the two numbers. Is the last number even or odd?

Euclid's game:

6. Where does it stop if you start with $`(20, 8)`$?
7. Where does it stop if you start with $`(9, 7)`$?

And in general:

8. You start at 5, and each move adds 6 or takes 6 away. Can you reach 100?
9. A knight on a chessboard makes 7 moves. Can it be back on its first square?

:::solution Answers
1. Yes. 31 of each color are left, and you can lay them in rows and at the edge.
2. No. 25 is odd.
3. No. The number of upright cups stays even, and 9 is odd.
4. $`55`$. The sum of all the numbers never changes.
5. Odd. A sum and a difference have the same parity, and 55 is odd.
6. $`(4, 4)`$
7. $`(1, 1)`$
8. No. The rest after dividing by 6 is always 5, and 100 leaves the rest 4.
9. No. Every move changes the color of the square, so after 7 moves it's on the other color.
:::

## Self-check

> [!CHECK]
> - What's an invariant?
> - Why do the two missing corners make the task impossible?
> - What do you need to show that a process ends?

## Checkpoint

That's the end of Unit 1. You can read statements, take them apart, and prove them in five ways: directly, from the other side, by contradiction, by cases and by induction. Practice with [Endless logic](/decks/generate:logic), and type your answers in the deck [Logic and proofs](/decks/logic-and-proofs). Next come the things that all of math is built from: sets, functions and relations.
