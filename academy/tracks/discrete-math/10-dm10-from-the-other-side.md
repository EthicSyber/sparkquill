---
title: "DM10: From the other side"
group: "Unit 1: Logic and proofs"
summary: If a proof won't start from the front, prove the contrapositive. It says the same thing.
---
## What you'll learn

- how to prove a statement by its contrapositive
- how to tell that you should try it
- how to prove "if and only if"

## Stuck

**If $`n^2`$ is even, then $`n`$ is even.**

Try it directly. $`n^2 = 2k`$, so $`n = \sqrt{2k}`$, and now? A root of something tells you nothing about even and odd. You're stuck.

But you know from [DM2](/tracks/discrete-math/dm02-if-then) that $`p \to q`$ and $`\neg q \to \neg p`$ say the same. So prove this one instead:

**If $`n`$ is odd, then $`n^2`$ is odd.**

> Let $`n`$ be odd, so $`n = 2k + 1`$. Then $`n^2 = 4k^2 + 4k + 1 = 2(2k^2 + 2k) + 1`$, and that's odd. ∎

Done, and the first statement is proved with it. This is a **proof by contraposition**.

## When to try it

Ask yourself which end is easier to calculate with. $`n = 2k + 1`$ gives you something to put in. $`n^2 = 2k`$ doesn't.

A "not" is another hint. "If $`n`$ isn't a multiple of 3, then …" is hard to use, because "isn't" gives you no formula. Turned around, it becomes "is".

**If $`x + y > 10`$, then $`x > 5`$ or $`y > 5`$.** Where would you start? Turn it around, and don't forget De Morgan:

> Let $`x \le 5`$ and $`y \le 5`$. Add both: $`x + y \le 10`$. ∎

One line!

```graph
alt: The plane with the slanted line x + y = 10. The square corner up to 5 in both directions lies completely below the line, and a point P can be moved.
title: The corner never gets above the line
size: equal
x: 0..11
y: 0..11
xstep: 1
ystep: 1
y > 10 - x
polygon (0, 0) (5, 0) (5, 5) (0, 5)
drag P = (3, 4) step 1
show "x + y" = P_x + P_y
```

If a point is in the square, then it isn't above the line. So if it's above the line, it isn't in the square.

## Pigeons

Here's a famous sentence with a tiny proof. **If you put more than $`n`$ pigeons into $`n`$ boxes, then some box has at least two pigeons.**

> Suppose no box has two pigeons. Then each of the $`n`$ boxes has at most one, so there are at most $`n`$ pigeons. ∎

That's the contrapositive again. It's called the **pigeonhole principle**, and it does surprising things:

- Among 13 people, two have their birthday in the same month.
- In a city with a million people, two have exactly the same number of hairs on their head, because nobody has more than about 200,000.
- Take any 6 different numbers from 1 to 10. Two of them have the sum 11. The boxes are the pairs $`(1, 10)`$, $`(2, 9)`$, $`(3, 8)`$, $`(4, 7)`$ and $`(5, 6)`$.

## Both directions

"$`n`$ is even **if and only if** $`n^2`$ is even" has two parts, so it needs two proofs:

- $`\to`$: Let $`n = 2k`$. Then $`n^2 = 4k^2 = 2 \cdot 2k^2`$ is even.
- $`\leftarrow`$: That's the statement from the beginning of this lesson.

Mark them in this way, so that the reader knows where you are.

> [!PITFALL]
> The contrapositive isn't the converse. If you prove "if $`n`$ is even, then $`n^2`$ is even", you've proved the other direction, and not the one you wanted.

> [!TIP]
> `equiv(p -> (q or r), not q and not r -> not p)` ([try it](/math#equiv%28p%20-%3E%20%28q%20or%20r%29%2C%20not%20q%20and%20not%20r%20-%3E%20not%20p%29)) tests whether you turned a statement around correctly.

## Practice

What's the contrapositive?

1. If $`n^2`$ is odd, then $`n`$ is odd.
2. If $`xy = 0`$, then $`x = 0`$ or $`y = 0`$.
3. If $`x^3 > 8`$, then $`x > 2`$.

Pigeons and boxes:

4. How many people do you need to be sure that two have their birthday on the same day of the week?
5. A drawer has black, white and red socks. How many do you have to take out in the dark to be sure of a pair?
6. And to be sure of three socks with the same color?
7. How many different numbers from 1 to 20 do you have to take until two have the sum 21 for sure?

And one more:

8. Which end would you start from: "If $`3n + 2`$ is odd, then $`n`$ is odd"?
9. How many proofs does "$`p`$ if and only if $`q`$" need?

:::solution Answers
1. If $`n`$ is even, then $`n^2`$ is even.
2. If $`x \ne 0`$ and $`y \ne 0`$, then $`xy \ne 0`$.
3. If $`x \le 2`$, then $`x^3 \le 8`$.
4. $`8`$
5. $`4`$
6. $`7`$, because with 6 you could have two of each color.
7. $`11`$. There are 10 pairs.
8. From the back. If $`n = 2k`$, then $`3n + 2 = 2(3k + 1)`$ is even.
9. Two, one for each direction.
:::

## Self-check

> [!CHECK]
> - Why does a proof of $`\neg q \to \neg p`$ prove $`p \to q`$?
> - What are two signs that you should turn a statement around?
> - What are the pigeons and the boxes in the birthday example?

## Checkpoint

There's an even bolder trick. Claim the opposite of what you want, and watch it blow up. That's [DM11](/tracks/discrete-math/dm11-suppose-its-false).
