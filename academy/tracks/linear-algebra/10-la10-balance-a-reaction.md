---
title: "LA10: Balance a reaction"
group: "Unit 1: Vectors and their combinations"
summary: Atoms don't disappear. So a chemical equation is a mix that gives zero.
---
## What you'll learn

- how to balance a chemical reaction with vectors
- how to turn fractions into the smallest whole numbers
- why a free letter is exactly right here

## Gas burns

Propane is the gas in a camping stove. When it burns, it takes oxygen, and carbon dioxide and water come out:

```math
\text{C}_3\text{H}_8 + \text{O}_2 \to \text{CO}_2 + \text{H}_2\text{O}
```

That isn't finished yet. On the left there are 3 carbon atoms (C), and on the right there's only 1. But in a reaction, atoms only find new partners. None appears, and none disappears. So **how many** of each molecule are needed?

You can guess, and with small reactions it works. Or you can use what you know.

## Molecules are vectors

Count the atoms in the order (carbon, hydrogen, oxygen):

| Molecule | Vector |
|---|---|
| propane | $`(3, 8, 0)`$ |
| oxygen | $`(0, 0, 2)`$ |
| carbon dioxide | $`(1, 0, 2)`$ |
| water | $`(0, 2, 1)`$ |

Say you need $`a`$ propane and $`b`$ oxygen, and get $`c`$ carbon dioxide and $`d`$ water. Then what goes in equals what comes out:

```math
a \cdot (3, 8, 0) + b \cdot (0, 0, 2) = c \cdot (1, 0, 2) + d \cdot (0, 2, 1)
```

Bring everything to one side, and it's a **relation** between four vectors. With 4 vectors and only 3 places, there has to be one. You know that from [LA9](/tracks/linear-algebra/la09-only-zeros).

## Solve it

One equation for each kind of atom:

```math
\begin{aligned}
3a &= c \\
8a &= 2d \\
2b &= 2c + d
\end{aligned}
```

There are 3 equations and 4 letters, so one letter is free. Try $`a = 1`$. Then $`c = 3`$ and $`d = 4`$. The last equation says $`2b = 10`$, so $`b = 5`$:

```math
\text{C}_3\text{H}_8 + 5\,\text{O}_2 \to 3\,\text{CO}_2 + 4\,\text{H}_2\text{O}
```

Check it: 3 carbon, 8 hydrogen and 10 oxygen atoms, on both sides.

> **Each molecule is a vector of its atoms. A balanced reaction is a relation between these vectors, in the smallest whole numbers.**

## Why a letter is free

$`(1, 5, 3, 4)`$ works, but so do $`(2, 10, 6, 8)`$ and all the other multiples. That makes sense, because a larger flame burns twice as much of everything. If you ever got only the zeros as a solution, it would mean that this reaction can't happen, no matter how you try.

*Ethane burns:* $`\text{C}_2\text{H}_6 + \text{O}_2 \to \text{CO}_2 + \text{H}_2\text{O}`$. With $`a = 1`$, you get $`c = 2`$, $`d = 3`$ and $`2b = 7`$, so $`b = 3.5`$. Half a molecule doesn't exist, so multiply everything by 2: $`(2, 7, 4, 6)`$.

> [!TIP]
> `relation([2, 6, 0], [0, 0, 2], [1, 0, 2], [0, 2, 1])` ([try it](/math#relation%28%5B2%2C%206%2C%200%5D%2C%20%5B0%2C%200%2C%202%5D%2C%20%5B1%2C%200%2C%202%5D%2C%20%5B0%2C%202%2C%201%5D%29)) gives $`(2, 7, -4, -6)`$. Everything with a plus goes in, and everything with a minus comes out.

> [!PITFALL]
> Never change the small numbers inside a molecule to make it fit. $`\text{H}_2\text{O}_2`$ isn't "a bit more water". It's a different stuff, and it bleaches hair.

## Practice

Balance the reaction. Write the numbers in the order of the molecules, in the smallest whole numbers.

1. $`\text{H}_2 + \text{O}_2 \to \text{H}_2\text{O}`$
2. $`\text{N}_2 + \text{H}_2 \to \text{NH}_3`$
3. $`\text{CH}_4 + \text{O}_2 \to \text{CO}_2 + \text{H}_2\text{O}`$
4. $`\text{Fe} + \text{O}_2 \to \text{Fe}_2\text{O}_3`$
5. $`\text{Al} + \text{Cl}_2 \to \text{AlCl}_3`$
6. $`\text{C}_6\text{H}_{12}\text{O}_6 + \text{O}_2 \to \text{CO}_2 + \text{H}_2\text{O}`$, that's how your body burns sugar.

Think it through.

7. Which vector does ammonia, $`\text{NH}_3`$, have in the order (nitrogen, hydrogen)?
8. How many oxygen molecules do 10 molecules of propane need?
9. A reaction has 5 molecules and 3 kinds of atoms. At least how many letters are free?

:::solution Answers
1. $`(2, 1, 2)`$
2. $`(1, 3, 2)`$
3. $`(1, 2, 1, 2)`$
4. $`(4, 3, 2)`$
5. $`(2, 3, 2)`$
6. $`(1, 6, 6, 6)`$
7. $`(1, 3)`$
8. $`50`$
9. $`2`$, because $`5 - 3 = 2`$.
:::

## Self-check

> [!CHECK]
> - What are the places of the vector that belongs to a molecule?
> - Why must there be a free letter in a reaction that works?
> - What does a negative number in a relation mean for the reaction?

## Checkpoint

So far you've stretched and added. Now measure: how long is a vector with a hundred places, and how far apart are two of them? [LA11](/tracks/linear-algebra/la11-how-far-apart).
