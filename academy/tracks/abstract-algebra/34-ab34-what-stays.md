---
title: "AB34: What stays?"
group: "Unit 3: Groups at work"
summary: Some moves leave a thing where it is. Count those, count the places it can reach, and multiply. You get the whole group.
---
## What you'll learn

- what a stabilizer is
- the most useful formula for counting symmetries
- where the size of a class comes from

## Moves that keep one thing

Look at corner 1 of a square. Which of the eight moves leave it in place? Only $`e`$ and the flip over its own diagonal.

> [!NOTE]
> The **stabilizer** of $`x`$ is the set of all $`g`$ with $`g \cdot x = x`$. It's a subgroup.

It's a subgroup because two moves that keep $`x`$ keep it together, too.

Corner 1 has 4 places to go, and 2 moves keep it. And $`4 \cdot 2 = 8`$ is the size of the group. That's no accident:

> [!NOTE]
> **Orbit and stabilizer:** the size of the group is the size of the orbit times the size of the stabilizer.
>
> $`|G| = |\text{orbit of } x| \cdot |\text{stabilizer of } x|`$

> **Why?** Which moves bring $`x`$ to a place $`y`$? Take one of them, $`g`$. If you first do something that keeps $`x`$, and then $`g`$, you land in $`y`$, too. And that's all of them: if $`h`$ also brings $`x`$ to $`y`$, then $`g^{-1}h`$ keeps $`x`$. So the moves from $`x`$ to $`y`$ are the coset $`gH`$ of the stabilizer $`H`$. Each place has its own coset, and all cosets have the same size. ∎

It's Lagrange's theorem from [AB21](/tracks/abstract-algebra/ab21-the-size-must-fit) with a picture: the places in the orbit **are** the cosets.

## Use it

**A cube.** How many ways are there to turn a cube so that it fills the same space again? Look at the top face. It can go to 6 places, and 4 turns keep it on top. So there are $`6 \cdot 4 = 24`$ turns. You can check it with a corner: 8 places, and 3 turns around it: $`8 \cdot 3 = 24`$. Or with an edge: $`12 \cdot 2 = 24`$.

**Cards.** In a deck of 52 cards, how many shuffles leave the ace of spades on top? The top card has 52 places, so it's $`\frac{52!}{52} = 51!`$.

**Classes.** Let a group act on itself with $`gxg^{-1}`$. The orbit of $`x`$ is its class, and the stabilizer is everything that commutes with $`x`$. So you get the formula from [AB25](/tracks/abstract-algebra/ab25-sort-them-into-classes) for free.

> [!PITFALL]
> Things in the same orbit don't have the same stabilizer, only one of the same size. The flip that keeps corner 1 of the square moves corner 2. The two stabilizers are conjugates of each other.

> [!TIP]
> `stabilizer(D_6, 1)` ([try it](/math#stabilizer%28D_6%2C%201%29)) counts for a corner of a hexagon. `stabilizer(A_5, 2)` ([try it](/math#stabilizer%28A_5%2C%202%29)) does it for the even permutations.

## Practice

1. A group with 60 members has an orbit with 12 things. How many moves keep one of them?
2. A thing has 5 places to go, and 6 moves keep it. How many members does the group have?
3. How many moves of $`D_9`$ keep corner 1?
4. How many permutations in $`S_5`$ keep 1 and 2 where they are?
5. A solid has 20 corners. 3 turns keep a corner, and any corner can go to any other. How many turns does the solid have?
6. The same solid has 12 faces. How many turns keep a face?
7. A group has 21 members. Can an orbit have 6 things?
8. How many of the 24 turns of a cube keep a diagonal through two opposite corners? There are 4 of them, and turning it around counts as keeping it.
9. A group with 7 members acts on 5 things. How many of them move?

:::solution Answers
1. $`5`$. $`\frac{60}{12} = 5`$.
2. $`30`$. $`5 \cdot 6 = 30`$.
3. $`2`$. $`\frac{18}{9} = 2`$: nothing, and one flip.
4. $`6`$. The other three can do what they want, and $`3! = 6`$.
5. $`60`$. $`20 \cdot 3 = 60`$.
6. $`5`$. $`\frac{60}{12} = 5`$.
7. No. 6 doesn't divide 21.
8. $`6`$. $`\frac{24}{4} = 6`$.
9. $`0`$. The size of an orbit divides 7, and 7 is too large. So every orbit has one thing.
:::

## Self-check

> [!CHECK]
> - What's the stabilizer of a thing?
> - How do you find the size of a group with one orbit?
> - Why do the moves from $`x`$ to $`y`$ form a coset?
