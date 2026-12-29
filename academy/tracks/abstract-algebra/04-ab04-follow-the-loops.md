---
title: "AB4: Follow the loops"
group: "Unit 1: Symmetry and groups"
summary: Every permutation falls apart into loops. Then you can see what it does.
---
## What you'll learn

- how to find the loops of a permutation
- how to write it with loops
- how to do two permutations after each other in this way

## Where does it lead?

What does `[3, 5, 1, 2, 4]` do? The list doesn't tell you much. So follow a single thing, again and again:

- 1 goes to 3, and 3 goes to 1. That's a loop: 1, 3, and around again.
- 2 goes to 5, 5 goes to 4, and 4 goes to 2. Another loop: 2, 5, 4.

```graph
alt: Five dots with arrows between them. 2 leads to 5, 5 leads to 4, and 4 leads back to 2: a loop of three. 1 leads to 3, and 3 leads back to 1: a loop of two.
title: Follow the arrows
grid: none
x: -2..5
y: -1.9..1.9
vector (-0.1247, 0.984) (-0.9145, -0.384)
vector (-0.7898, -0.6) (0.7898, -0.6)
vector (0.9145, -0.384) (0.1247, 0.984)
text (0, 1.48) "2"
text (-1.2817, -0.74) "5"
text (1.2817, -0.74) "4"
point (0, 1.2)
point (-1.0392, -0.6)
point (1.0392, -0.6)
vector (3.49, 0.88) (3.49, -0.88)
vector (3.31, -0.88) (3.31, 0.88)
text (3.4, 1.38) "1"
text (3.4, -1.38) "3"
point (3.4, 1.1)
point (3.4, -1.1)
```

Now you see everything at once. We write the loops in brackets, one after the other:

> **(1 3)(2 5 4)**

In (2 5 4), each number goes to the next one, and the last one goes back to the first.

## Does that always work?

Why can't the way end in a dead end, or run into the middle of a loop? Start at 1 and go on. There are only so many places, so some place comes up twice. The first one that does is the start itself: any other place would be reached from two different places, and a permutation never does that. So the way closes. Then take a number that's left, and start again.

> [!NOTE]
> Every permutation is made of loops that have no member in common. There's only one way to do it, apart from the order of the loops and the place where you start each one.

The loops are called **cycles** in most books.

- (2 5 4), (5 4 2) and (4 2 5) are the same loop. It only matters who comes after whom.
- (2 5 4) and (2 4 5) are different. They run in opposite directions.
- Something that stays in its place is a loop of its own, such as (4). You can leave it out.

The permutation that moves nothing has no loops to write. It's $`e`$.

## Back to the square

Look at the moves of the square again:

| Move | List | Loops |
|---|---|---|
| quarter turn | `[2, 3, 4, 1]` | (1 2 3 4) |
| half turn | `[3, 4, 1, 2]` | (1 3)(2 4) |
| flip from side to side | `[2, 1, 4, 3]` | (1 2)(3 4) |
| flip through 1 and 3 | `[1, 4, 3, 2]` | (2 4) |

A flip through two corners leaves them alone. You can see it at once.

## One after the other, with loops

What's first (1 2 3), and then (3 4)? The right one is first, so people write (3 4)(1 2 3). Start with 1 and go through both:

- 1 goes to 2, and then nothing happens to it: 1 goes to 2.
- 2 goes to 3, and then on to 4: 2 goes to 4.
- 4 stays at first, and then goes to 3: 4 goes to 3.
- 3 goes to 1. The loop is closed.

The result is (1 2 4 3).

When two loops have **no** common member, the order doesn't matter. (1 3) and (2 5 4) never touch the same thing.

> [!PITFALL]
> Always follow a number through **all** the brackets before you write it down. If you stop after the first one, you get half of the way.

> [!TIP]
> `cycles([3, 5, 1, 2, 4])` ([try it](/math#cycles%28%5B3%2C%205%2C%201%2C%202%2C%204%5D%29)) finds the loops, and `mixup([1, 3], [2, 5, 4])` ([try it](/math#mixup%28%5B1%2C%203%5D%2C%20%5B2%2C%205%2C%204%5D%29)) turns them into a list again.

## Practice

Write it with loops. Start with the smallest number.

1. `[2, 3, 1]`
2. `[2, 1, 4, 3]`
3. `[4, 2, 1, 3]`
4. `[5, 4, 3, 2, 1]`

Write it as a list:

5. (1 3)(2 4)
6. (1 4 2), for four things

And now:

7. Is (3 1 2) the same as (1 2 3)?
8. First (1 2), then (2 3). Write the result as one loop.
9. First (2 3), then (1 2). Write the result as one loop.

:::solution Answers
1. (1 2 3)
2. (1 2)(3 4)
3. (1 4 3). The 2 stays.
4. (1 5)(2 4). The 3 stays.
5. `[3, 4, 1, 2]`
6. `[4, 1, 3, 2]`. From 1 to 4, from 4 to 2, from 2 to 1.
7. Yes. In both, 1 goes to 2, 2 to 3, and 3 to 1.
8. (1 3 2). From 1 to 2 and on to 3, from 3 to 2, from 2 to 1.
9. (1 2 3). From 1 to 2, from 2 to 3, from 3 to 2 and on to 1.
:::

## Self-check

> [!CHECK]
> - How do you find the loops of a list?
> - Why does every way lead back to its start?
> - When does the order of two loops not matter?
