---
title: "AB46: There and back"
group: "Unit 3: Groups at work"
summary: Do a, do b, undo a, undo b. If the two hardly touch each other, almost nothing moves. That's how you move only three pieces.
---
## What you'll learn

- what a commutator is
- how to build a loop of three
- how conjugates bring it where you need it

## The problem

Every turn of the cube moves 8 pieces. At the end, you only want to move three and leave the other 17 alone. How can large moves add up to a small one?

## Undo almost everything

> [!NOTE]
> The **commutator** of $`a`$ and $`b`$ is $`aba^{-1}b^{-1}`$. It's $`e`$ exactly when $`ab = ba`$.

So it measures how much $`a`$ and $`b`$ disturb each other. If they move different things, nothing is left. And if they have only a little in common, only a little is left:

> [!NOTE]
> If $`a`$ and $`b`$ have exactly **one** thing in common that both of them move, then their commutator is a loop of 3.

**An example.** $`a = (1\;2\;3)`$ and $`b = (3\;4\;5)`$ share only the 3. With the right one first:

```math
aba^{-1}b^{-1} = (1\;4\;3)
```

> **Why three?** Let $`x`$ be the shared thing. Look at a thing that only $`a`$ moves, and that $`a^{-1}`$ doesn't send to $`x`$. Then $`b`$ never sees it, and $`a`$ and $`a^{-1}`$ cancel. The same is true for things that only $`b`$ moves. What's left are $`x`$ and the two things that come to $`x`$ or go away from it at the wrong moment. ∎

## On the cube

Take a small detour as $`a`$: R U R'. It takes one corner out of the bottom layer and puts another one in. The rest of the bottom layer is untouched. And $`b`$ is D, which only turns the bottom layer. In the bottom layer, they share only one corner. So do the four parts one after the other:

```math
(R\,U\,R')\;D\;(R\,U'\,R')\;D'
```

The result: **three corners** go round, and the other 17 pieces are where they were. That's 8 turns, and it's enough to put corners in order.

Many series that people learn by heart are commutators. Now you know how to find your own: look for two moves that share only one piece.

## Bring it where you need it

Your three corners are somewhere else? You know what to do from [AB24](/tracks/abstract-algebra/ab24-seen-from-elsewhere): take a conjugate. Find some turns $`x`$ that bring them to the right places, no matter what else they mess up. Then do your series, and undo $`x`$:

```math
x\;(\text{series})\;x^{-1}
```

The mess is undone, and the three corners have moved. With one loop of three and conjugates, you can reach every loop of three corners. These make all even permutations of the corners.

## The commutators as a group

In a group where the order doesn't matter, every commutator is $`e`$. In $`S_n`$, every commutator is even: whatever $`a`$ and $`b`$ are, both come twice. So with commutators alone, you never leave $`A_n`$. That's why a single swap needs something else, such as one quarter turn of a face.

> [!PITFALL]
> $`aba^{-1}b^{-1}`$ isn't the same as $`ab(ab)^{-1}`$. The undoing of $`ab`$ is $`b^{-1}a^{-1}`$, and that would always give $`e`$.

> [!TIP]
> `commutator((1, 2, 3), (3, 4, 5))` ([try it](/math#commutator%28%281%2C%202%2C%203%29%2C%20%283%2C%204%2C%205%29%29)) works with permutations, and `rubik(R U R' D R U' R' D')` ([try it](/math#rubik%28R%20U%20R%27%20D%20R%20U%27%20R%27%20D%27%29)) shows the three corners.

## Practice

Work out $`aba^{-1}b^{-1}`$, with the right one first. Write a loop, and start with the smallest number.

1. $`a = (1\;2)`$ and $`b = (2\;3)`$
2. $`a = (1\;2)`$ and $`b = (1\;3)`$
3. $`a = (1\;2\;3)`$ and $`b = (3\;4)`$

And now:

4. $`a = (1\;2\;3)`$ and $`b = (4\;5)`$. How many things does the commutator move?
5. $`a`$ and $`b`$ are on a clock that adds. What's the order of their commutator?
6. $`a`$ and $`b`$ move 8 things each, and only one of them is the same. How many things does the commutator move?
7. Is the commutator of two odd permutations odd?
8. A series of turns is a loop of 3 corners. What's the order of its conjugate $`x\,(\text{series})\,x^{-1}`$?
9. Do R and L commute?

:::solution Answers
1. $`(1\;3\;2)`$. They share only the 2.
2. $`(1\;2\;3)`$. They share only the 1.
3. $`(1\;4\;3)`$. They share only the 3.
4. $`0`$. They share nothing, so they commute.
5. $`1`$. It's always the member that does nothing.
6. $`3`$. One shared thing, so it's a loop of 3.
7. No. Four odd ones together are even.
8. $`3`$. Conjugates have the same order.
9. Yes. They move different pieces.
:::

## Self-check

> [!CHECK]
> - What does it mean if a commutator is $`e`$?
> - When is a commutator a loop of 3?
> - How do you move three other pieces with the same series?
