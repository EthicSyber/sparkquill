---
title: "DM44: One step back"
group: "Unit 3: Counting"
summary: Look at the last step, and a large problem turns into the same problem, only smaller.
---
## What you'll learn

- how to find a rule from the last step
- how to count stairs, towers and rows without neighbors
- why a program should remember what it has worked out

## Stairs

You go up a flight of 10 stairs. With each step, you take one stair or two. In how many ways can you do that?

Don't look at all of it. Look at the **last** step. It was either one stair, and before that you stood on stair 9, or two, and you stood on stair 8. So let $`a_n`$ be the number of ways to stair $`n`$:

```math
a_n = a_{n-1} + a_{n-2}
```

And how does it start? To stair 1, there's 1 way. To stair 2, there are 2: 1 + 1 or 2. Now walk up: 1, 2, 3, 5, 8, 13, 21, 34, 55, 89. So there are 89 ways to stair 10.

Those are the Fibonacci numbers.

> [!NOTE]
> A **recurrence** has two parts: a rule that gives each number from the ones before, and enough numbers to start with. If the rule looks back two steps, you need two.

It's the recursive cousin of induction from [DM13](/tracks/discrete-math/dm13-dominoes): the start is the first domino, and the rule is how one knocks over the next.

## Find your own rule

*How many rows of $`n`$ digits 0 and 1 have no two 1s side by side?*

Look at the last digit:

- It's 0: the $`n - 1`$ digits before it can be any good row, so $`a_{n-1}`$ ways.
- It's 1: then there's a 0 before it, and before that any good row, so $`a_{n-2}`$ ways.

The same rule again, but another start: $`a_1 = 2`$ and $`a_2 = 3`$. So the numbers are 2, 3, 5, 8, 13.

## The towers of Hanoi

$`n`$ disks lie on a peg, the largest one at the bottom. You want to move them all to another peg. You move one disk at a time, there's a third peg to help, and a larger disk may never lie on a smaller one. How many moves do you need?

Look at the **largest** disk. Before you can move it, all the others have to be out of the way, on the third peg. That's the same problem with $`n - 1`$ disks. Then move the large one, and then bring the others back on top:

```math
h_n = 2h_{n-1} + 1
```

With $`h_1 = 1`$, you get 1, 3, 7, 15, 31. That looks like $`2^n - 1`$, and induction proves it: if $`h_{n-1} = 2^{n-1} - 1`$, then $`h_n = 2 \cdot (2^{n-1} - 1) + 1 = 2^n - 1`$.

There's a legend about monks who move 64 disks of gold, one per second. When they're done, the world ends. $`2^{64} - 1`$ seconds are about 585 billion years, so don't worry.

## Cut the plane

Into how many parts can $`n`$ straight lines cut the plane at most? The new line crosses each of the $`n - 1`$ old ones, so it runs through $`n`$ parts, and cuts each of them in two:

```math
L_n = L_{n-1} + n
```

From $`L_0 = 1`$, you get 1, 2, 4, 7, 11, 16. If you add up all the steps, it's $`1 + (1 + 2 + \dots + n) = 1 + \frac{n(n + 1)}{2}`$.

## Remember it

A program can follow a rule word for word:

```python
def ways(n):
    if n <= 2:
        return n
    return ways(n - 1) + ways(n - 2)
```

It's right, and terribly slow. For `ways(40)`, it calls itself about 200 million times, because it works out the same small numbers again and again. Walk up from the bottom instead, and remember the last two:

```python
def ways(n):
    before, now = 1, 1
    for _ in range(n - 1):
        before, now = now, before + now
    return now
```

That's 39 additions. The idea is called **dynamic programming**: solve each small problem once, and keep the answer.

> [!PITFALL]
> Check that your cases cover everything, and never overlap. For the rows without 11, "it ends in 1" must become "it ends in 01", or you allow a 1 before it.

> [!TIP]
> `unroll([1, 1], [1, 2], 9)` ([try it](/math#unroll%28%5B1%2C%201%5D%2C%20%5B1%2C%202%5D%2C%209%29)) follows the rule for the stairs: first the numbers in front of $`a_{n-1}`$ and $`a_{n-2}`$, then the start. For the towers, there's a 1 to add each time: `unroll([2], [0], 6, 1)` ([try it](/math#unroll%28%5B2%5D%2C%20%5B0%5D%2C%206%2C%201%29)).

## Practice

1. $`a_n = 3a_{n-1} - 1`$ and $`a_1 = 2`$. What's $`a_4`$?
2. $`a_n = a_{n-1} + 2a_{n-2}`$, $`a_0 = 1`$ and $`a_1 = 1`$. What's $`a_5`$?
3. In how many ways can you go up 7 stairs, one or two at a time?
4. You can take 1, 2 or 3 stairs at a time. In how many ways can you go up 5 stairs?
5. How many rows of 6 digits 0 and 1 have no two 1s side by side?
6. How many moves do you need for a tower of 8 disks?
7. Into how many parts can 7 lines cut the plane at most?
8. A floor is 2 wide and 6 long. In how many ways can you cover it with tiles of 1 by 2?
9. How many words of 4 letters from a, b and c have no two a side by side? Hint: if the word ends in b or c, anything good can come before it.

:::solution Answers
1. $`41`$, because it goes 2, 5, 14, 41.
2. $`21`$, because it goes 1, 1, 3, 5, 11, 21.
3. $`21`$, because it goes 1, 2, 3, 5, 8, 13, 21.
4. $`13`$. The rule adds the last three: 1, 2, 4, 7, 13.
5. $`21`$, because it goes 2, 3, 5, 8, 13, 21.
6. $`255`$, because $`2^8 - 1 = 255`$.
7. $`29`$, because $`1 + 28 = 29`$.
8. $`13`$. At the end, there's one tile upright or two lying, so it's the rule for the stairs: 1, 2, 3, 5, 8, 13.
9. $`60`$. The rule is $`a_n = 2a_{n-1} + 2a_{n-2}`$, and it goes 3, 8, 22, 60.
:::

## Self-check

> [!CHECK]
> - Which two things does a recurrence need?
> - Why do you look at the last step?
> - Why is the short program so slow?

## Checkpoint

For stair 1000, you'd have to walk through all the others. Is there a formula that jumps there directly? [DM45](/tracks/discrete-math/dm45-jump-to-step-n) finds it.
