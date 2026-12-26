---
title: "GE8: Your first proof"
group: "Unit 1: Points, lines and angles"
summary: A proof is a list of steps, and every step has a reason. You know enough reasons already.
---
## What you'll learn

- what a proof is, and what counts as a reason
- how to write one in two columns
- how to find the steps when you're stuck

## What a proof does

You could draw a hundred crossing lines, measure their angles, and find vertical angles equal every time. That makes the rule likely. But there are endlessly many drawings you haven't measured, and every protractor is a little off.

A **proof** settles it once for all. It starts from what you know, takes small steps, and gives a **reason** for each step. If every reason is good, the last line must be true.

## What counts as a reason

Only these four:

1. **Given**: the question says so.
2. **A definition**: what a word means. "A midpoint cuts a segment into two equal parts."
3. **A rule we start from**, such as "through two points goes one line". Such a rule is called a **postulate**.
4. **A theorem**: something that has been proved before, such as "vertical angles are equal".

Rules of algebra count as well: you can add the same number to both sides, or replace a thing with something equal to it.

"It looks that way in the drawing" is **not** on the list.

## A proof in two columns

*Given: $`B`$ is the midpoint of $`AC`$, and $`C`$ is the midpoint of $`BD`$. Prove: $`AB = CD`$.*

```graph
alt: Four points A, B, C and D on a line. B is the midpoint of A and C, and C is the midpoint of B and D.
grid: none
x: -1..10
y: -1.5..1.5
point A = (0, 0)
point B = (3, 0)
point C = (6, 0)
point D = (9, 0)
segment A D
```

| Step | Reason |
|---|---|
| 1. $`B`$ is the midpoint of $`AC`$ | given |
| 2. $`AB = BC`$ | a midpoint makes two equal parts |
| 3. $`C`$ is the midpoint of $`BD`$ | given |
| 4. $`BC = CD`$ | a midpoint makes two equal parts |
| 5. $`AB = CD`$ | both are equal to $`BC`$ (steps 2 and 4) |

On the left is what you claim, on the right is why. The last line on the left is exactly what you had to prove.

You can also write it as a short text: "Since $`B`$ is the midpoint of $`AC`$, $`AB = BC`$. Since $`C`$ is the midpoint of $`BD`$, $`BC = CD`$. So both $`AB`$ and $`CD`$ are equal to $`BC`$, and therefore $`AB = CD`$." It's the same proof. The two columns only make sure that you don't forget a reason.

## How to find the steps

Proofs look as if someone wrote them from top to bottom without a thought. Nobody does. Work from **both ends**:

- **Forward.** Go through what's given and write next to each thing what follows from it.
- **Backward.** Look at the goal and ask: *what would be enough to know this?*

Then you connect the two in the middle.

*Given: the lines $`a`$ and $`b`$ are parallel, and so are $`c`$ and $`d`$. Prove: $`\angle 1 = \angle 3`$.*

```graph
alt: Two parallel level lines a and b, and two parallel slanted lines c and d that cross them. Angle 1 is where a and c cross, angle 2 where a and d cross, and angle 3 where b and d cross. Each is at the top right of its crossing.
grid: none
x: -4..9
y: -1.6..5
line (-3, 3) (8, 3)
line (-3, 0) (8, 0)
line (0, 0) (tan(30°)*3, 3)
line (4, 0) (4 + tan(30°)*3, 3)
parallel (-3, 3) (-1, 3)
parallel (-3, 0) (-1, 0)
parallel 2 (0, 0) (tan(30°)*3, 3)
parallel 2 (4, 0) (4 + tan(30°)*3, 3)
text (2.8, 3.5) "1"
text (6.8, 3.5) "2"
text (5.1, 0.5) "3"
text (8.3, 3.4) "a"
text (8.3, 0.4) "b"
text (2.4, 4.8) "c"
text (6.4, 4.8) "d"
```

*Backward:* angles 1 and 3 have no line in common, so no rule connects them directly. It would be enough to find an angle that's equal to both. *Forward:* $`c`$ and $`d`$ are parallel, and $`a`$ crosses both. That connects angles 1 and 2. And $`a`$ and $`b`$ are parallel, and $`d`$ crosses both. That connects 2 and 3. Angle 2 is the bridge.

| Step | Reason |
|---|---|
| 1. $`c`$ and $`d`$ are parallel | given |
| 2. $`\angle 1 = \angle 2`$ | corresponding angles at the transversal $`a`$ |
| 3. $`a`$ and $`b`$ are parallel | given |
| 4. $`\angle 2 = \angle 3`$ | corresponding angles at the transversal $`d`$ |
| 5. $`\angle 1 = \angle 3`$ | both are equal to $`\angle 2`$ |

> [!PITFALL]
> Never use what you want to prove as a reason. "The angles are equal because they're the same size" says the same thing twice and proves nothing. This mistake is called a **circular** proof.

> [!TIP]
> Stuck? Look for the thing in the middle: a segment, an angle or a line that has something to do with both. In both proofs of this lesson, it was the key.

## Practice

Which reason belongs to the step?

1. $`M`$ is the midpoint of $`AB`$, so $`AM = MB`$.
2. Angles 1 and 2 are vertical angles, so $`\angle 1 = \angle 2`$.
3. $`\angle 1`$ and $`\angle 2`$ make a straight line, so together they're 180°.
4. $`\angle 1 = \angle 2`$ and $`\angle 2 = \angle 3`$, so $`\angle 1 = \angle 3`$.
5. $`B`$ lies on the segment $`AC`$, so $`AB + BC = AC`$.

What's wrong?

6. "The lines are parallel, because they look parallel in the drawing."
7. "Angles 1 and 2 are right angles, because they're equal."

Write a proof.

8. Given: $`\angle 1`$ and $`\angle 2`$ are complementary, and so are $`\angle 3`$ and $`\angle 2`$. Prove: $`\angle 1 = \angle 3`$.
9. Given: two parallel lines and a transversal, numbered as in [GE6](/tracks/geometry/ge06-parallel-lines). Prove: $`\angle 1 = \angle 8`$.

:::solution Answers
1. The definition of a midpoint.
2. The theorem that vertical angles are equal.
3. They're a linear pair, and half a turn is 180°.
4. Both are equal to $`\angle 2`$. You replace a thing with something equal to it.
5. The parts of a segment add up to the whole.
6. A drawing is never a reason. It takes a pair of angles, or the word "given".
7. Equal angles can have any size. Two angles of 50° are equal, too. They'd have to be equal **and** make a straight line.
8. $`\angle 1`$ and $`\angle 2`$ are 90° together (definition of complementary), and so are $`\angle 3`$ and $`\angle 2`$. So $`\angle 1`$ and $`\angle 3`$ are both what's left of 90° after $`\angle 2`$, and therefore $`\angle 1 = \angle 3`$.
9. $`\angle 1 = \angle 5`$, because they're corresponding angles and the lines are parallel. $`\angle 5 = \angle 8`$, because they're vertical angles. So $`\angle 1 = \angle 8`$. (Over angle 4 it works too.)
:::

## Self-check

> [!CHECK]
> - Which four kinds of reasons are there?
> - What does it mean to work backward from the goal?
> - What is a circular proof?

## Checkpoint

You have parallel lines, and you have proofs. Together they give the most famous sum in geometry: [GE9](/tracks/geometry/ge09-the-angles-of-a-triangle).
