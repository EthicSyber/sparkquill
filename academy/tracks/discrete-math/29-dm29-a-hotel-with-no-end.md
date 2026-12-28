---
title: "DM29: A hotel with no end"
group: "Unit 2: Sets, functions and relations"
summary: Endless sets can have the same size as a part of themselves, and pairing up shows it.
---
## What you'll learn

- how to compare the sizes of sets that never end
- what "countable" means
- why there are as many fractions as natural numbers

## All rooms are taken

Hilbert's hotel has endlessly many rooms: 0, 1, 2, 3 and so on. Tonight, each one is taken. You arrive and ask for a room.

"No problem", says the clerk, and asks each guest to move one room up. The guest from room $`n`$ goes to room $`n + 1`$. Everybody has a room, and room 0 is free.

In a finite hotel, this fails, because the guest in the last room has nowhere to go. Here, there's no last room.

An hour later, a bus arrives with endlessly many people. Now each guest from room $`n`$ moves to room $`2n`$. All the odd rooms are free, and that's room enough for the whole bus.

## The same size

What does it mean that two endless sets have the same size? You can't count to the end. But you remember the dance hall from [DM23](/tracks/discrete-math/dm23-no-arrow-twice): if everybody has a partner and nobody is left over, then there are as many on both sides.

> [!NOTE]
> Two sets have the **same size** if there's a bijective function between them.

The clerk has shown that $`\mathbb{N}`$ has the same size as the even numbers, with $`f(n) = 2n`$. It looks wrong, because the even numbers are only a part of $`\mathbb{N}`$. For finite sets, a part is always smaller. For endless sets, it isn't. You could even take this as the definition of endless.

## Lists

A set is **countable** if you can put it in a list: a first member, a second, a third, and each member comes up at some point. Such a list is a function from $`\mathbb{N}`$.

**The whole numbers** seem to have twice as many members, and no beginning. But you can jump from side to side:

| $`n`$ | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|---|
| Number | 0 | 1 | −1 | 2 | −2 | 3 | −3 |

Each whole number comes up exactly once. So $`\mathbb{Z}`$ is countable.

What doesn't work is "first all the positive ones, then the negative ones". You'd never get to the negative ones. In a list, each member must have a **finite** place.

## Pairs in a zigzag

Now $`\mathbb{N} \times \mathbb{N}`$, a whole quarter of the plane. Row by row doesn't work, because the first row never ends. So go along the diagonals:

```graph
alt: Dots at the pairs of natural numbers, joined by a path along the diagonals: (0, 0), then (1, 0) and (0, 1), then (2, 0), (1, 1) and (0, 2), then the four pairs from (3, 0) to (0, 3).
title: One diagonal after the other
x: -0.6..4.2
y: -0.6..4.2
xstep: 1
ystep: 1
scatter (0, 0) (1, 0) (0, 1) (2, 0) (1, 1) (0, 2) (3, 0) (2, 1) (1, 2) (0, 3)
segment (0, 0) (1, 0)
segment (1, 0) (0, 1)
segment (0, 1) (2, 0)
segment (2, 0) (0, 2)
segment (0, 2) (3, 0)
segment (3, 0) (0, 3)
```

On each diagonal, the two numbers have the same sum. There are only finitely many pairs with the sum 0, with the sum 1, with the sum 2 and so on. So each pair gets its turn.

**Fractions** are pairs: $`\frac{3}{7}`$ belongs to $`(3, 7)`$. Walk along the diagonals, leave out what makes no sense or came up before, such as $`\frac{2}{4}`$, and you've got a list of all the positive fractions.

This is hard to believe. Between any two fractions there are endlessly many others, and the natural numbers have big gaps. And still there are just as many of them. "Dense" and "many" are different things.

> [!PITFALL]
> To show that two sets have **different** sizes, it isn't enough that one function fails. $`f(n) = n + 1`$ from $`\mathbb{N}`$ to $`\mathbb{N}`$ misses the 0, but another one hits everything. You'd have to show that **every** function fails.

## More that's countable

- Two countable sets together: take one from each in turn.
- All the words over an alphabet, sorted by length: there are finitely many of each length.
- So all the books and all the computer programs, even the ones that nobody has written yet.

> [!TIP]
> The start of a list can be checked: `pairs({0, 1, 2}, {0, 1, 2})` ([try it](/math#pairs%28%7B0%2C%201%2C%202%7D%2C%20%7B0%2C%201%2C%202%7D%29)) has all the pairs with small numbers, but row by row.

## Practice

The hotel is full. Say where the guest from room $`n`$ goes.

1. 5 new guests arrive.
2. Endlessly many arrive, and you want all the **even** rooms to be free.

Find a bijective function from $`\mathbb{N}`$ to the set.

3. The multiples of 7, starting with 0
4. The natural numbers from 10 on
5. The square numbers

Look at the list for $`\mathbb{Z}`$:

6. Which number is at $`n = 20`$?
7. At which $`n`$ is the number 50?

Is it countable?

8. The set of all points $`(a, b, c)`$ with whole numbers
9. The set of all texts with at most 1000 letters

:::solution Answers
1. $`n + 5`$
2. $`2n + 1`$
3. $`7n`$
4. $`n + 10`$
5. $`n^2`$
6. $`-10`$. Even places have the negative numbers, and $`20 : 2 = 10`$.
7. $`99`$. Positive numbers $`k`$ are at $`2k - 1`$.
8. Yes. The pairs are in a list, so a triple is a pair of a pair and a number.
9. Yes. It's even finite, only very large.
:::

## Self-check

> [!CHECK]
> - When do two endless sets have the same size?
> - Why does "row by row" fail for pairs?
> - What does it mean that each member has a finite place?

## Checkpoint

By now, you may think that every endless set is countable. [DM30](/tracks/discrete-math/dm30-more-than-endless) shows you one that isn't, with one of the most beautiful proofs there is.
